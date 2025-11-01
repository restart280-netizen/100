"""S3 storage backend for analytics events."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional

from analytics.storage.base import StorageBackend

logger = logging.getLogger(__name__)


class S3StorageBackend(StorageBackend):
    """
    Persist events to AWS S3 (or S3-compatible object storage).

    Events are batched and written as JSON Lines files partitioned by date.
    """

    def __init__(
        self,
        bucket: str,
        prefix: str = "analytics/events/",
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        endpoint_url: Optional[str] = None,
        region: str = "us-east-1",
    ):
        try:
            import boto3

            self.s3_client = boto3.client(
                "s3",
                aws_access_key_id=aws_access_key_id,
                aws_secret_access_key=aws_secret_access_key,
                endpoint_url=endpoint_url,
                region_name=region,
            )
        except ImportError:
            logger.error(
                "boto3 is required for S3StorageBackend. Install with: pip install boto3"
            )
            raise

        self.bucket = bucket
        self.prefix = prefix
        self._buffer: List[Dict[str, object]] = []
        self._batch_size = 100

    def store(self, event: Dict[str, object]) -> bool:
        self._buffer.append(event)

        if len(self._buffer) >= self._batch_size:
            return self.flush()

        return True

    def flush(self) -> bool:
        if not self._buffer:
            return True

        try:
            timestamp = datetime.utcnow()
            date_partition = timestamp.strftime("%Y/%m/%d")
            key = (
                f"{self.prefix}{date_partition}/"
                f"events_{timestamp.strftime('%Y%m%d_%H%M%S')}.jsonl"
            )

            content = "\n".join(json.dumps(event) for event in self._buffer)

            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=content.encode("utf-8"),
                ContentType="application/x-ndjson",
            )

            logger.info(f"Flushed {len(self._buffer)} events to s3://{self.bucket}/{key}")
            self._buffer.clear()
            return True

        except Exception as e:
            logger.error(f"Failed to flush events to S3: {e}")
            return False

    def retrieve_all(self) -> List[Dict[str, object]]:
        try:
            objects = self.s3_client.list_objects_v2(
                Bucket=self.bucket, Prefix=self.prefix
            )

            events = []
            for obj in objects.get("Contents", []):
                response = self.s3_client.get_object(Bucket=self.bucket, Key=obj["Key"])
                content = response["Body"].read().decode("utf-8")

                for line in content.split("\n"):
                    if line.strip():
                        events.append(json.loads(line))

            return events

        except Exception as e:
            logger.error(f"Failed to retrieve events from S3: {e}")
            return []
