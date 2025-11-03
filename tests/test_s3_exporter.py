import pytest
import json
import gzip
from datetime import datetime
from moto import mock_s3
import boto3

from app.observability.exporters import S3Exporter, LogEntry, MetricEntry


@mock_s3
def test_s3_exporter_creates_bucket():
    exporter = S3Exporter(
        bucket_name="test-bucket",
        endpoint_url=None
    )
    
    s3_client = boto3.client('s3')
    response = s3_client.list_buckets()
    bucket_names = [bucket['Name'] for bucket in response['Buckets']]
    
    assert "test-bucket" in bucket_names


@mock_s3
def test_s3_exporter_log_export():
    exporter = S3Exporter(
        bucket_name="test-logs",
        batch_size=2,
        compress=False,
        endpoint_url=None
    )
    
    log1 = LogEntry(
        timestamp="2024-01-01T00:00:00Z",
        level="INFO",
        message="Test log 1",
        metadata={"key": "value1"}
    )
    
    log2 = LogEntry(
        timestamp="2024-01-01T00:00:01Z",
        level="ERROR",
        message="Test log 2",
        metadata={"key": "value2"}
    )
    
    exporter.add_log(log1)
    exporter.add_log(log2)
    
    s3_client = boto3.client('s3')
    response = s3_client.list_objects_v2(Bucket="test-logs")
    
    assert 'Contents' in response
    assert len(response['Contents']) > 0
    
    obj = s3_client.get_object(Bucket="test-logs", Key=response['Contents'][0]['Key'])
    content = obj['Body'].read().decode('utf-8')
    logs = json.loads(content)
    
    assert len(logs) == 2
    assert logs[0]['message'] == "Test log 1"
    assert logs[1]['message'] == "Test log 2"


@mock_s3
def test_s3_exporter_metric_export():
    exporter = S3Exporter(
        bucket_name="test-metrics",
        batch_size=2,
        compress=False,
        endpoint_url=None
    )
    
    metric1 = MetricEntry(
        timestamp="2024-01-01T00:00:00Z",
        name="http_requests",
        value=10.0,
        labels={"method": "GET"},
        type="counter"
    )
    
    metric2 = MetricEntry(
        timestamp="2024-01-01T00:00:01Z",
        name="http_duration",
        value=0.123,
        labels={"method": "POST"},
        type="histogram"
    )
    
    exporter.add_metric(metric1)
    exporter.add_metric(metric2)
    
    s3_client = boto3.client('s3')
    response = s3_client.list_objects_v2(Bucket="test-metrics")
    
    assert 'Contents' in response
    assert len(response['Contents']) > 0


@mock_s3
def test_s3_exporter_compressed_export():
    exporter = S3Exporter(
        bucket_name="test-compressed",
        batch_size=1,
        compress=True,
        endpoint_url=None
    )
    
    log = LogEntry(
        timestamp="2024-01-01T00:00:00Z",
        level="INFO",
        message="Test compressed log",
        metadata={}
    )
    
    exporter.add_log(log)
    
    s3_client = boto3.client('s3')
    response = s3_client.list_objects_v2(Bucket="test-compressed")
    
    assert 'Contents' in response
    key = response['Contents'][0]['Key']
    assert key.endswith('.json.gz')
    
    obj = s3_client.get_object(Bucket="test-compressed", Key=key)
    compressed_data = obj['Body'].read()
    
    decompressed_data = gzip.decompress(compressed_data).decode('utf-8')
    logs = json.loads(decompressed_data)
    
    assert len(logs) == 1
    assert logs[0]['message'] == "Test compressed log"


@mock_s3
def test_s3_exporter_manual_flush():
    exporter = S3Exporter(
        bucket_name="test-flush",
        batch_size=100,
        compress=False,
        endpoint_url=None
    )
    
    log = LogEntry(
        timestamp="2024-01-01T00:00:00Z",
        level="INFO",
        message="Test manual flush",
        metadata={}
    )
    
    exporter.add_log(log)
    
    exporter.flush_logs()
    
    s3_client = boto3.client('s3')
    response = s3_client.list_objects_v2(Bucket="test-flush")
    
    assert 'Contents' in response
    assert len(response['Contents']) > 0
