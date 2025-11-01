"""Worker service with observability features."""

import os
import time
import asyncio
from typing import Dict, Any

from shared.logging import configure_logging, get_logger
from shared.metrics import get_metrics_collector, initialize_metrics, MetricsContext
from shared.health import get_health_manager, initialize_health, RedisHealthCheck


# Configure logging and metrics
configure_logging()
logger = get_logger(__name__)

# Initialize observability
metrics_enabled = os.getenv("METRICS_ENABLED", "true").lower() == "true"
initialize_metrics("worker", start_server=metrics_enabled, use_global_registry=metrics_enabled)
initialize_health("worker", enable_heartbeat=True)

# Get global instances
metrics = get_metrics_collector()
health_manager = get_health_manager()

# Add Redis health check if available
health_manager.add_checker(RedisHealthCheck())


class WorkerService:
    """Example worker service with observability."""
    
    def __init__(self):
        self.running = False
        self.task_count = 0
        self.queue = asyncio.Queue()
        self.start_time = None
        
    async def start(self):
        """Start the worker service."""
        logger.info("Starting worker service")
        self.running = True
        self.start_time = time.time()
        
        # Start background tasks
        tasks = [
            asyncio.create_task(self.task_processor()),
            asyncio.create_task(self.queue_monitor()),
            asyncio.create_task(self.heartbeat_loop()),
        ]
        
        # Simulate adding tasks to queue
        asyncio.create_task(self.task_generator())
        
        try:
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            logger.info("Worker service shutting down")
            self.running = False
            for task in tasks:
                task.cancel()
    
    async def stop(self):
        """Stop the worker service."""
        self.running = False
        logger.info("Worker service stopped")
    
    async def task_generator(self):
        """Generate tasks for the worker."""
        while self.running:
            # Simulate task generation
            task = {
                "id": self.task_count,
                "type": "background_task",
                "created_at": time.time()
            }
            
            await self.queue.put(task)
            self.task_count += 1
            
            # Generate tasks at varying intervals
            await asyncio.sleep(2)
    
    async def task_processor(self):
        """Process tasks from the queue."""
        while self.running:
            try:
                # Wait for task with timeout
                task = await asyncio.wait_for(self.queue.get(), timeout=5.0)
                
                with MetricsContext(metrics, "processing"):
                    await self.process_task(task)
                    
            except asyncio.TimeoutError:
                # No tasks available, continue
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                metrics.increment_error_counter(type(e).__name__)
                logger.error("Task processing failed", error=str(e))
                await asyncio.sleep(5)  # Back off on error
    
    async def process_task(self, task: Dict[str, Any]):
        """Process a single task."""
        task_id = task.get("id", "unknown")
        task_type = task.get("type", "unknown")
        
        logger.info("Processing task", task_id=task_id, task_type=task_type)
        
        # Simulate processing time based on task type
        if task_type == "background_task":
            await asyncio.sleep(0.5)
        else:
            await asyncio.sleep(0.2)
        
        # Simulate occasional failures
        if task_id % 15 == 0:
            raise ValueError(f"Task {task_id} processing failed")
        
        metrics.increment_message_counter("success")
        logger.info("Task processed successfully", task_id=task_id, task_type=task_type)
    
    async def queue_monitor(self):
        """Monitor queue size and update metrics."""
        while self.running:
            try:
                queue_size = self.queue.qsize()
                metrics.set_queue_size("tasks", queue_size)
                await asyncio.sleep(10)  # Update every 10 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Queue monitor failed", error=str(e))
                await asyncio.sleep(10)
    
    async def heartbeat_loop(self):
        """Background task to update heartbeats."""
        while self.running:
            try:
                metrics.update_heartbeat()
                await asyncio.sleep(30)  # Update every 30 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Heartbeat update failed", error=str(e))
                await asyncio.sleep(30)
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check for the worker service."""
        return await health_manager.check_health()
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get worker statistics."""
        uptime = time.time() - self.start_time if self.start_time else 0
        
        return {
            "service": "worker",
            "running": self.running,
            "tasks_processed": self.task_count,
            "queue_size": self.queue.qsize(),
            "uptime_seconds": uptime,
            "tasks_per_second": self.task_count / uptime if uptime > 0 else 0,
            "timestamp": time.time()
        }


# HTTP server for health endpoints
from fastapi import FastAPI
from fastapi.responses import JSONResponse

# Create minimal FastAPI app for health endpoints
app = FastAPI(title="Worker Service Health", description="Health endpoints for worker service")

@app.get("/health")
async def worker_health():
    """Health check endpoint."""
    if not hasattr(worker_service, 'instance'):
        return JSONResponse(
            content={"status": "unhealthy", "message": "Worker service not initialized"},
            status_code=503
        )
    
    health_status = await worker_service.instance.health_check()
    status_code = 200 if health_status["status"] == "healthy" else 503
    
    return JSONResponse(content=health_status, status_code=status_code)

@app.get("/health/services")
async def worker_services_health():
    """Get health status of all services."""
    services_status = await health_manager.get_service_health()
    return services_status

@app.get("/stats")
async def worker_stats():
    """Get worker statistics."""
    if not hasattr(worker_service, 'instance'):
        return JSONResponse(
            content={"error": "Worker service not initialized"},
            status_code=503
        )
    
    stats = await worker_service.instance.get_stats()
    return stats


# Worker service instance
class WorkerServiceManager:
    """Manager for worker service instance."""
    def __init__(self):
        self.instance = None
    
    def create_instance(self):
        """Create worker service instance."""
        self.instance = WorkerService()
        return self.instance

worker_service = WorkerServiceManager()


async def main():
    """Main entry point for worker service."""
    # Create worker instance
    worker = worker_service.create_instance()
    
    logger.info("Worker service starting up")
    
    try:
        # Start the worker
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
    except Exception as e:
        logger.error("Worker service failed", error=str(e))
    finally:
        await worker.stop()


if __name__ == "__main__":
    # Run worker service
    asyncio.run(main())
