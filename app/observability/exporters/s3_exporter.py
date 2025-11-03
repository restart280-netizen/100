import json
import gzip
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import boto3
from botocore.exceptions import ClientError
from threading import Thread, Lock
from collections import deque
import io

from app.observability.logging import get_logger

logger = get_logger(__name__)


@dataclass
class LogEntry:
    timestamp: str
    level: str
    message: str
    metadata: Dict[str, Any]


@dataclass
class MetricEntry:
    timestamp: str
    name: str
    value: float
    labels: Dict[str, str]
    type: str


class S3Exporter:
    def __init__(
        self,
        bucket_name: str,
        prefix: str = "observability",
        batch_size: int = 100,
        flush_interval: int = 60,
        compress: bool = True,
        aws_region: str = "us-east-1",
        endpoint_url: Optional[str] = None
    ):
        self.bucket_name = bucket_name
        self.prefix = prefix
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.compress = compress
        
        self.s3_client = boto3.client(
            's3',
            region_name=aws_region,
            endpoint_url=endpoint_url
        )
        
        self.log_buffer = deque()
        self.metric_buffer = deque()
        self.lock = Lock()
        
        self.last_flush_time = time.time()
        self.flushing = False
        
        self._ensure_bucket_exists()
    
    def _ensure_bucket_exists(self):
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"S3 bucket {self.bucket_name} exists")
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code')
            if error_code == '404':
                try:
                    self.s3_client.create_bucket(Bucket=self.bucket_name)
                    logger.info(f"Created S3 bucket {self.bucket_name}")
                except ClientError as create_error:
                    logger.error(f"Failed to create bucket: {create_error}")
            else:
                logger.error(f"Error checking bucket: {e}")
    
    def add_log(self, entry: LogEntry):
        with self.lock:
            self.log_buffer.append(entry)
        
        if len(self.log_buffer) >= self.batch_size:
            self.flush_logs()
    
    def add_metric(self, entry: MetricEntry):
        with self.lock:
            self.metric_buffer.append(entry)
        
        if len(self.metric_buffer) >= self.batch_size:
            self.flush_metrics()
    
    def flush_logs(self):
        with self.lock:
            if not self.log_buffer:
                return
            
            logs_to_export = list(self.log_buffer)
            self.log_buffer.clear()
        
        self._export_to_s3(logs_to_export, "logs")
    
    def flush_metrics(self):
        with self.lock:
            if not self.metric_buffer:
                return
            
            metrics_to_export = list(self.metric_buffer)
            self.metric_buffer.clear()
        
        self._export_to_s3(metrics_to_export, "metrics")
    
    def _export_to_s3(self, data: List[Any], data_type: str):
        try:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
            key = f"{self.prefix}/{data_type}/{datetime.utcnow().strftime('%Y/%m/%d')}/{data_type}_{timestamp}.json"
            
            if self.compress:
                key += ".gz"
            
            json_data = json.dumps([asdict(item) if hasattr(item, '__dataclass_fields__') else item for item in data], indent=2)
            
            if self.compress:
                buffer = io.BytesIO()
                with gzip.GzipFile(fileobj=buffer, mode='wb') as gz:
                    gz.write(json_data.encode('utf-8'))
                body = buffer.getvalue()
            else:
                body = json_data.encode('utf-8')
            
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=body,
                ContentType='application/json' if not self.compress else 'application/gzip'
            )
            
            logger.info(
                f"Exported {len(data)} {data_type} to S3",
                extra={
                    "data_type": data_type,
                    "count": len(data),
                    "s3_key": key,
                    "compressed": self.compress
                }
            )
        
        except Exception as e:
            logger.error(
                f"Failed to export {data_type} to S3: {e}",
                extra={"data_type": data_type, "error": str(e)}
            )
    
    def should_flush(self) -> bool:
        return time.time() - self.last_flush_time >= self.flush_interval
    
    def periodic_flush(self):
        if self.should_flush():
            self.flush_logs()
            self.flush_metrics()
            self.last_flush_time = time.time()
    
    def shutdown(self):
        self.flush_logs()
        self.flush_metrics()
        logger.info("S3 exporter shutdown complete")
