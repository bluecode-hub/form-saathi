"""Document photos: check them, shrink them, and forget them quickly.

A photo waits here only until it is read. take() removes it, and anything
not read within 5 minutes is dropped. On AWS photos wait in S3 (aws.py).
"""

import re
import threading
import time
import uuid
from io import BytesIO

from PIL import Image, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError

MAX_UPLOAD_BYTES = 4 * 1024 * 1024
UPLOAD_TTL_SECONDS = 5 * 60
MAX_PIXELS = 50_000_000     # a small file can unpack into a huge picture
MAX_SIDE = 1600             # enough to read a certificate, and cheaper to send
MIN_SHARPNESS = 4.0         # sharp text scores about 45, readable soft text 9, unreadable 1
FORMATS = ("JPEG", "PNG", "WEBP")


class BadPhoto(Exception):
    """The file is not a photo we can open."""


def is_upload_id(text: str) -> bool:
    return bool(re.fullmatch(r"[0-9a-f]{32}", text))


class MemoryUploadStore:
    MAX_UPLOADS = 20
    direct = True   # the photo is sent to our own API

    def __init__(self, ttl: int = UPLOAD_TTL_SECONDS, clock=time.time):
        self._items: dict[str, tuple[float, bytes]] = {}
        self._ttl, self._clock, self._lock = ttl, clock, threading.Lock()

    def _purge(self) -> None:
        cutoff = self._clock() - self._ttl
        for k in [k for k, (at, _) in self._items.items() if at < cutoff]:
            del self._items[k]
        while len(self._items) > self.MAX_UPLOADS:
            del self._items[next(iter(self._items))]   # oldest first

    def link(self) -> dict:
        """Where the browser should send the photo."""
        upload_id = uuid.uuid4().hex
        return {"upload_id": upload_id, "url": f"/api/uploads/{upload_id}", "fields": None}

    def put(self, upload_id: str, data: bytes) -> None:
        with self._lock:
            self._items[upload_id] = (self._clock(), data)
            self._purge()

    def take(self, upload_id: str) -> bytes | None:
        """Return the photo and delete it. It can be read only once."""
        with self._lock:
            self._purge()
            item = self._items.pop(upload_id, None)
            return item[1] if item else None


def make_upload_store(settings):
    if settings.app_mode == "local":
        return MemoryUploadStore()
    from .aws import S3UploadStore

    return S3UploadStore(settings.uploads_bucket, settings.aws_region)


def open_photo(data: bytes) -> Image.Image:
    """Open, turn upright and shrink. Location and other hidden details are dropped."""
    try:
        img = Image.open(BytesIO(data), formats=FORMATS)
        if img.width * img.height > MAX_PIXELS:
            raise BadPhoto("too many pixels")
        img = ImageOps.exif_transpose(img)
        img.thumbnail((MAX_SIDE, MAX_SIDE))
        return img.convert("RGB")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError, SyntaxError) as e:
        raise BadPhoto(type(e).__name__) from None


def to_jpeg(img: Image.Image) -> bytes:
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def sharpness(img: Image.Image) -> float:
    """How strong the edges are. Text gives strong edges; blur removes them."""
    grey = img.convert("L")
    grey.thumbnail((1000, 1000))
    edges = grey.filter(ImageFilter.FIND_EDGES)
    inner = edges.crop((2, 2, max(3, edges.width - 2), max(3, edges.height - 2)))
    return ImageStat.Stat(inner).stddev[0]
