"""The same three stores as local mode, kept in AWS instead of memory.

  schemes  DynamoDB   filled by scripts/seed_schemes.py
  forms    DynamoDB   deleted after 24 hours
  photos   S3         uploaded straight from the browser, deleted when read

It also has the voice (Polly), which keeps its question audio in S3.

Used only when APP_MODE is "aws". Permissions come from the Lambda role.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
import uuid

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from .browse import BrowseScheme
from .forms import FORM_TTL_SECONDS
from .schemes import Scheme
from .uploads import MAX_UPLOAD_BYTES, UPLOAD_TTL_SECONDS, is_upload_id

log = logging.getLogger("form_saathi.aws")
CONFIG = Config(connect_timeout=3, read_timeout=8, retries={"max_attempts": 3, "mode": "standard"})


def _table(name: str, region: str):
    return boto3.resource("dynamodb", region_name=region, config=CONFIG).Table(name)


class DynamoSchemeStore:
    """Schemes change rarely, so they are remembered for 5 minutes to save reads."""

    CACHE_SECONDS = 300

    def __init__(self, table_name: str, region: str, clock=time.time):
        self._table, self._clock = _table(table_name, region), clock
        self._schemes: dict[str, Scheme] = {}
        self._browse: dict[str, BrowseScheme] = {}
        self._loaded_at = None
        self.browse = _DynamoBrowse(self)

    def _load(self) -> dict[str, Scheme]:
        if not self._schemes or self._clock() - self._loaded_at > self.CACHE_SECONDS:
            page = self._table.scan()
            items = page["Items"]
            while "LastEvaluatedKey" in page:
                page = self._table.scan(ExclusiveStartKey=page["LastEvaluatedKey"])
                items += page["Items"]
            items.sort(key=lambda i: int(i["position"]))
            browse = [i for i in items if i.get("kind") == "browse"]
            self._schemes = {i["id"]: Scheme.model_validate_json(i["data"]) for i in items if i.get("kind") != "browse"}
            self._browse = {i["id"]: BrowseScheme.model_validate_json(i["data"]) for i in browse}
            self._loaded_at = self._clock()
        return self._schemes

    def list(self) -> list[Scheme]:
        return list(self._load().values())

    def get(self, scheme_id: str) -> Scheme | None:
        return self._load().get(scheme_id)

    def seed(self, schemes: list[Scheme], browse: list[BrowseScheme] = ()) -> None:
        with self._table.batch_writer() as batch:
            for position, s in enumerate(schemes):
                batch.put_item(Item={"id": s.id, "position": position, "data": s.model_dump_json()})
            for position, s in enumerate(browse):
                batch.put_item(Item={"id": s.id, "position": position, "kind": "browse", "data": s.model_dump_json()})
        # Remove schemes that are no longer in our files.
        wanted = {s.id for s in [*schemes, *browse]}
        self._schemes = {}
        self._load()
        with self._table.batch_writer() as batch:
            for old in (self._schemes.keys() | self._browse.keys()) - wanted:
                batch.delete_item(Key={"id": old})
        self._schemes = {}


class _DynamoBrowse:
    """The schemes that are only for reading, from the same table and the same 5-minute memory."""

    def __init__(self, store: DynamoSchemeStore):
        self._store = store

    def list(self) -> list[BrowseScheme]:
        self._store._load()
        return list(self._store._browse.values())

    def get(self, scheme_id: str) -> BrowseScheme | None:
        self._store._load()
        return self._store._browse.get(scheme_id)


class DynamoFormStore:
    def __init__(self, table_name: str, region: str, ttl: int = FORM_TTL_SECONDS, clock=time.time):
        self._table, self._ttl, self._clock = _table(table_name, region), ttl, clock

    def save(self, form: dict) -> None:
        form.setdefault("created_at", self._clock())
        self._table.put_item(Item={
            "id": form["id"],
            "data": json.dumps(form, ensure_ascii=False),
            "expires_at": int(form["created_at"] + self._ttl),   # DynamoDB deletes it after this
        })

    def get(self, form_id: str) -> dict | None:
        item = self._table.get_item(Key={"id": form_id}, ConsistentRead=True).get("Item")
        # DynamoDB can take a day or two to delete, so check the time here too.
        if item is None or int(item["expires_at"]) < self._clock():
            return None
        return json.loads(item["data"])


class S3UploadStore:
    direct = False   # photos go straight to S3, never through our API

    def __init__(self, bucket: str, region: str):
        self._bucket = bucket
        self._s3 = boto3.client(
            "s3", region_name=region, endpoint_url=f"https://s3.{region}.amazonaws.com",
            config=CONFIG.merge(Config(signature_version="s3v4", s3={"addressing_style": "virtual"})),
        )

    @staticmethod
    def _key(upload_id: str) -> str:
        return f"uploads/{upload_id}"

    def link(self) -> dict:
        """A link that takes one photo of up to 4 MB, for 5 minutes."""
        upload_id = uuid.uuid4().hex
        post = self._s3.generate_presigned_post(
            self._bucket, self._key(upload_id),
            Conditions=[["content-length-range", 1, MAX_UPLOAD_BYTES]],
            ExpiresIn=UPLOAD_TTL_SECONDS,
        )
        return {"upload_id": upload_id, "url": post["url"], "fields": post["fields"]}

    def take(self, upload_id: str) -> bytes | None:
        """Return the photo and delete it. It can be read only once."""
        if not is_upload_id(upload_id):
            return None
        where = {"Bucket": self._bucket, "Key": self._key(upload_id)}
        try:
            data = self._s3.get_object(**where)["Body"].read(MAX_UPLOAD_BYTES + 1)
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code in ("NoSuchKey", "AccessDenied"):   # S3 says AccessDenied when we may not list
                log.info("photo not found: %s", code)
                return None
            raise
        self._s3.delete_object(**where)
        return data if len(data) <= MAX_UPLOAD_BYTES else None


class PollySpeaker:
    """Kajal's voice. Sentences that are the same for everyone are kept in S3, so we pay once."""

    VOICE, ENGINE = "Kajal", "neural"
    LANGUAGE = {"hi": "hi-IN", "en": "en-IN"}

    def __init__(self, bucket: str, region: str, polly=None):
        self._bucket = bucket
        self._s3 = boto3.client("s3", region_name=region, config=CONFIG)
        self._polly = polly or boto3.client("polly", region_name=region, config=CONFIG)

    def say(self, text: str, lang: str, keep: bool) -> bytes | None:
        """The audio, or None if it could not be made (the browser's voice is the backup)."""
        name = hashlib.sha256(f"{self.VOICE}|{self.ENGINE}|{lang}|{text}".encode()).hexdigest()
        where = {"Bucket": self._bucket, "Key": f"audio/{name}.mp3"}
        try:
            if keep:
                try:
                    return self._s3.get_object(**where)["Body"].read()
                except ClientError as e:
                    if e.response["Error"]["Code"] not in ("NoSuchKey", "AccessDenied"):
                        raise
            audio = self._polly.synthesize_speech(
                Text=text, OutputFormat="mp3", VoiceId=self.VOICE, Engine=self.ENGINE,
                LanguageCode=self.LANGUAGE[lang],
            )["AudioStream"].read()
            if keep:
                self._s3.put_object(**where, Body=audio, ContentType="audio/mpeg")
            return audio
        except (ClientError, BotoCoreError) as e:
            log.warning("speech failed: %s", type(e).__name__)   # never the text
            return None
