import time
import asyncio
from typing import Dict, Any
from app.observability import get_logger, get_tracer, metrics_collector

logger = get_logger(__name__)
tracer = get_tracer(__name__)


class IngestionService:
    async def process_job(self, job_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        with tracer.start_as_current_span("ingestion.process_job") as span:
            span.set_attribute("job_id", job_id)
            span.set_attribute("data_size", len(str(data)))
            
            start_time = time.time()
            
            try:
                logger.info(
                    "Starting ingestion job",
                    extra={"job_id": job_id, "data_keys": list(data.keys())}
                )
                
                await asyncio.sleep(0.1)
                
                result = {
                    "job_id": job_id,
                    "status": "completed",
                    "records_processed": len(data.get("records", [])),
                    "duration": time.time() - start_time
                }
                
                duration = time.time() - start_time
                metrics_collector.record_ingestion_job("success", duration)
                
                logger.info(
                    "Ingestion job completed",
                    extra={
                        "job_id": job_id,
                        "records_processed": result["records_processed"],
                        "duration": duration
                    }
                )
                
                span.set_attribute("status", "success")
                span.set_attribute("records_processed", result["records_processed"])
                
                return result
            
            except Exception as e:
                duration = time.time() - start_time
                metrics_collector.record_ingestion_job("error", duration)
                
                logger.error(
                    "Ingestion job failed",
                    extra={"job_id": job_id, "error": str(e)}
                )
                
                span.set_attribute("status", "error")
                span.set_attribute("error", str(e))
                
                raise


ingestion_service = IngestionService()
