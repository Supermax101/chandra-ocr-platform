"""Celery tasks for OCR processing."""
import json
from datetime import datetime
from uuid import UUID
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import structlog

from app.core.config import settings
from app.workers.celery_app import celery_app
from app.models.job import Job, JobStatus
from app.models.usage import UsageRecord
from app.services.ocr_service import ChandraOCRService
from app.services.storage_service import StorageService
from app.services.webhook_service import WebhookService

logger = structlog.get_logger()

# Create synchronous database session for Celery tasks
sync_engine = create_engine(settings.database_url_sync)
SyncSessionLocal = sessionmaker(bind=sync_engine)


@celery_app.task(bind=True, max_retries=3)
def process_ocr_job(self, job_id: str, api_key_id: str):
    """
    Process an OCR job.
    
    Args:
        job_id: UUID of the job to process
        api_key_id: UUID of the API key that created the job
    """
    logger.info("Starting OCR job processing", job_id=job_id)
    
    # Initialize services
    storage = StorageService()
    ocr = ChandraOCRService()
    webhook = WebhookService()
    
    # Get database session
    db = SyncSessionLocal()
    
    try:
        # Get job
        job = db.query(Job).filter(Job.id == UUID(job_id)).first()
        
        if not job:
            logger.error("Job not found", job_id=job_id)
            return {"status": "error", "message": "Job not found"}
        
        if job.status == JobStatus.CANCELLED:
            logger.info("Job was cancelled", job_id=job_id)
            return {"status": "cancelled"}
        
        # Update job status to processing
        job.status = JobStatus.PROCESSING
        job.started_at = datetime.utcnow()
        db.commit()
        
        logger.info("Processing job", job_id=job_id, filename=job.original_filename)
        
        # Get input file
        input_path = storage.get_input_file(UUID(job_id))
        if not input_path:
            raise FileNotFoundError(f"Input file not found for job {job_id}")
        
        # Get output directory
        output_dir = storage.get_output_dir(UUID(job_id))
        
        # Process with Chandra OCR
        result = ocr.process_pdf(
            input_path=input_path,
            output_dir=output_dir,
            page_range=job.page_range,
            include_images=job.include_images,
        )
        
        # Save outputs based on requested format
        if job.output_format in ["md", "all"]:
            storage.save_output_sync(UUID(job_id), result.markdown, "md")
        
        if job.output_format in ["html", "all"] and result.html:
            storage.save_output_sync(UUID(job_id), result.html, "html")
        
        if job.output_format in ["json", "all"] and result.json_data:
            storage.save_output_sync(UUID(job_id), json.dumps(result.json_data, indent=2), "json")
        
        # Update job as completed
        job.status = JobStatus.COMPLETED
        job.completed_at = datetime.utcnow()
        job.page_count = result.page_count
        job.pages_processed = result.page_count
        job.output_file_path = output_dir
        
        # Calculate processing time
        processing_time_ms = 0
        if job.started_at and job.completed_at:
            delta = job.completed_at - job.started_at
            processing_time_ms = int(delta.total_seconds() * 1000)
        
        # Create usage record
        usage = UsageRecord(
            organization_id=job.organization_id,
            api_key_id=UUID(api_key_id),
            job_id=UUID(job_id),
            pages_processed=result.page_count or 1,
            processing_time_ms=processing_time_ms,
        )
        db.add(usage)
        db.commit()
        
        logger.info(
            "Job completed successfully",
            job_id=job_id,
            page_count=result.page_count,
            processing_time_ms=processing_time_ms,
        )
        
        # Send webhook if configured
        if job.webhook_url:
            try:
                webhook.send_webhook_sync(
                    job.webhook_url,
                    {
                        "event": "job.completed",
                        "job_id": job_id,
                        "status": "completed",
                        "page_count": result.page_count,
                        "processing_time_ms": processing_time_ms,
                    }
                )
                job.webhook_sent = True
                db.commit()
            except Exception as e:
                logger.error("Failed to send webhook", job_id=job_id, error=str(e))
        
        return {
            "status": "completed",
            "job_id": job_id,
            "page_count": result.page_count,
            "processing_time_ms": processing_time_ms,
        }
        
    except Exception as e:
        logger.error("Job processing failed", job_id=job_id, error=str(e))
        
        # Update job as failed
        if job:
            job.status = JobStatus.FAILED
            job.completed_at = datetime.utcnow()
            job.error_message = str(e)
            db.commit()
            
            # Send failure webhook if configured
            if job.webhook_url:
                try:
                    webhook.send_webhook_sync(
                        job.webhook_url,
                        {
                            "event": "job.failed",
                            "job_id": job_id,
                            "status": "failed",
                            "error": str(e),
                        }
                    )
                except Exception:
                    pass
        
        # Retry if appropriate
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (self.request.retries + 1))
        
        return {"status": "failed", "error": str(e)}
        
    finally:
        db.close()
