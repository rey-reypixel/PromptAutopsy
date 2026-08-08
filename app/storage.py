"""Raw log storage via an S3-compatible endpoint (MinIO locally, real S3 in AWS).

Structured, queryable scores live in PostgreSQL (see db_models.py); this
module just archives the full raw request/response payload per run, the
same way the original design used S3 for raw logs.
"""
from __future__ import annotations

import json
import os
import threading

S3_ENDPOINT_URL = os.environ.get("S3_ENDPOINT_URL", "http://localhost:9000")
S3_ACCESS_KEY = os.environ.get("S3_ACCESS_KEY", "promptautopsy")
S3_SECRET_KEY = os.environ.get("S3_SECRET_KEY", "promptautopsy123")
S3_BUCKET = os.environ.get("S3_BUCKET", "promptautopsy-logs")

_client = None
_lock = threading.Lock()


def get_s3_client():
    global _client
    if _client is not None:
        return _client
    with _lock:
        if _client is None:
            import boto3
            from botocore.client import Config

            client = boto3.client(
                "s3",
                endpoint_url=S3_ENDPOINT_URL,
                aws_access_key_id=S3_ACCESS_KEY,
                aws_secret_access_key=S3_SECRET_KEY,
                config=Config(signature_version="s3v4"),
                region_name="us-east-1",
            )
            existing = client.list_buckets().get("Buckets", [])
            if not any(b["Name"] == S3_BUCKET for b in existing):
                client.create_bucket(Bucket=S3_BUCKET)
            _client = client
    return _client


def put_raw_log(run_id: str, payload: dict) -> str:
    """Write the raw run payload to object storage. Returns the object key."""
    client = get_s3_client()
    key = f"runs/{run_id}.json"
    client.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=json.dumps(payload, default=str).encode("utf-8"),
        ContentType="application/json",
    )
    return key
