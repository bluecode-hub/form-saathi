"""aws mode, with moto standing in for DynamoDB and S3. Nothing reaches AWS."""

import base64
import json
from pathlib import Path

import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

from app import main
from app.browse import read_file
from app.aws import DynamoFormStore, DynamoSchemeStore, S3UploadStore
from app.config import get_settings
from app.documents import SamplePhotoReader
from app.schemes import JsonSchemeStore
from app.uploads import MAX_UPLOAD_BYTES

REGION = "ap-south-1"
SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "sample-income-certificate.png"


@pytest.fixture
def aws(monkeypatch):
    for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(key, "testing")
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    with mock_aws():
        db = boto3.client("dynamodb", region_name=REGION)
        for table in ("schemes", "forms"):
            db.create_table(TableName=table, BillingMode="PAY_PER_REQUEST",
                            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
                            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}])
        s3 = boto3.client("s3", region_name=REGION)
        s3.create_bucket(Bucket="photos", CreateBucketConfiguration={"LocationConstraint": REGION})
        schemes = DynamoSchemeStore("schemes", REGION)
        schemes.seed(JsonSchemeStore(get_settings().schemes_file).list(), read_file())
        monkeypatch.setattr(main, "store", schemes)
        monkeypatch.setattr(main, "browse_store", schemes.browse)
        monkeypatch.setattr(main, "form_store", DynamoFormStore("forms", REGION))
        monkeypatch.setattr(main, "upload_store", S3UploadStore("photos", REGION))
        monkeypatch.setattr(main, "photo_reader", SamplePhotoReader())
        yield s3


def keys(s3):
    return [o["Key"] for o in s3.list_objects_v2(Bucket="photos").get("Contents", [])]


def test_schemes_are_the_same_as_in_local_mode(aws):
    local = JsonSchemeStore(get_settings().schemes_file)
    assert main.store.list() == local.list()
    assert main.store.get("nope") is None


def test_schemes_to_read_are_kept_apart_from_the_main_ones(aws):
    assert main.browse_store.list() == read_file()
    assert len(main.store.list()) == 8          # never in the eligibility check
    client = TestClient(main.app)
    one = read_file()[0].id
    assert client.get(f"/api/browse/{one}").json()["id"] == one
    assert client.get(f"/api/schemes/{one}").status_code == 404


def test_loading_again_removes_schemes_we_no_longer_have(aws):
    everything = main.store.list()
    main.store.seed(everything, read_file()[1:])
    assert main.browse_store.list() == read_file()[1:] and main.store.list() == everything


def test_a_form_works_from_start_to_pdf(aws):
    client = TestClient(main.app)
    form = client.post("/api/forms", json={"scheme_id": "csss", "profile": {"name": {"value": "Sunita Kumari"}}}).json()
    r = client.put(f"/api/forms/{form['id']}/answers", json={"field_id": "income", "value": 180000}).json()
    assert r["ok"]
    again = client.get(f"/api/forms/{form['id']}").json()
    assert {f["id"]: f.get("value") for f in again["fields"]}["income"] == 180000
    assert client.get(f"/api/forms/{form['id']}/pdf").content.startswith(b"%PDF")


def test_forms_expire_after_24_hours_even_if_dynamodb_is_late(aws):
    now = [1_000_000.0]
    store = DynamoFormStore("forms", REGION, clock=lambda: now[0])
    store.save({"id": "a", "values": {}})
    now[0] += 23 * 3600
    store.save(store.get("a"))          # changing a form does not give it more time
    now[0] += 2 * 3600
    assert store.get("a") is None


def test_photo_is_read_from_s3_once_and_deleted(aws):
    client = TestClient(main.app)
    link = client.post("/api/uploads").json()
    aws.put_object(Bucket="photos", Key=link["fields"]["key"], Body=SAMPLE.read_bytes())
    body = {"upload_id": link["upload_id"], "profile": {"income": 250000}}
    r = client.post("/api/documents/check", json=body)
    assert {f["field"]: f["status"] for f in r.json()["fields"]}["income"] == "different"
    assert keys(aws) == []
    assert client.post("/api/documents/check", json=body).status_code == 404


def test_upload_link_is_limited(aws):
    link = main.upload_store.link()
    assert link["url"].startswith("https://photos.s3.ap-south-1.amazonaws.com")
    policy = json.loads(base64.b64decode(link["fields"]["policy"]))
    assert ["content-length-range", 1, MAX_UPLOAD_BYTES] in policy["conditions"]
    assert {"key": f"uploads/{link['upload_id']}"} in policy["conditions"]


def test_only_uploaded_photos_can_be_opened(aws):
    aws.put_object(Bucket="photos", Key="private", Body=b"x")
    assert main.upload_store.take("../private") is None
    # Photos never go through the API on AWS.
    assert TestClient(main.app).post(f"/api/uploads/{'a' * 32}", content=b"x").status_code == 404


def test_pdf_survives_lambda_and_api_gateway(aws):
    from app.lambda_handler import handler

    def call(method, path, body=None):
        event = {"version": "2.0", "routeKey": "$default", "rawPath": path, "rawQueryString": "",
                 "headers": {"content-type": "application/json", "host": "x"}, "isBase64Encoded": False,
                 "requestContext": {"http": {"method": method, "path": path, "sourceIp": "1.1.1.1"}, "stage": "$default"}}
        if body is not None:
            event["body"] = json.dumps(body)
        return handler(event, None)

    form = json.loads(call("POST", "/api/forms", {"scheme_id": "ignoaps"})["body"])
    r = call("GET", f"/api/forms/{form['id']}/pdf")
    assert r["statusCode"] == 200 and r["isBase64Encoded"]
    assert base64.b64decode(r["body"]).startswith(b"%PDF")


def test_aws_mode_says_what_is_missing(monkeypatch):
    monkeypatch.setenv("APP_MODE", "aws")
    monkeypatch.delenv("FORMS_TABLE", raising=False)
    with pytest.raises(ValueError, match="FORMS_TABLE"):
        get_settings()
