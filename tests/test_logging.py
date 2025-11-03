import json
import logging
from io import StringIO
from app.observability.logging import setup_logging, get_logger, CustomJsonFormatter


def test_json_log_structure():
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    formatter = CustomJsonFormatter(
        '%(asctime)s %(level)s %(logger)s %(module)s %(function)s %(line)d %(message)s'
    )
    handler.setFormatter(formatter)
    
    logger = logging.getLogger("test_logger")
    logger.handlers.clear()
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    
    logger.info("Test message", extra={"key": "value"})
    
    log_output = stream.getvalue()
    log_record = json.loads(log_output.strip())
    
    assert log_record["level"] == "INFO"
    assert log_record["message"] == "Test message"
    assert log_record["logger"] == "test_logger"
    assert log_record["key"] == "value"
    assert "asctime" in log_record
    assert "module" in log_record
    assert "function" in log_record
    assert "line" in log_record


def test_json_log_with_trace_context():
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    formatter = CustomJsonFormatter()
    handler.setFormatter(formatter)
    
    logger = logging.getLogger("test_trace_logger")
    logger.handlers.clear()
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    
    logger.info(
        "Test with trace",
        extra={"trace_id": "abc123", "span_id": "def456"}
    )
    
    log_output = stream.getvalue()
    log_record = json.loads(log_output.strip())
    
    assert log_record["trace_id"] == "abc123"
    assert log_record["span_id"] == "def456"


def test_setup_logging():
    logger = setup_logging(level="DEBUG")
    
    assert logger.level == logging.DEBUG
    assert len(logger.handlers) > 0
    
    handler = logger.handlers[0]
    assert isinstance(handler.formatter, CustomJsonFormatter)
