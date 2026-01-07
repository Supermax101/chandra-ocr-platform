"""Celery workers module."""
from app.workers.celery_app import celery_app
from app.workers.tasks import process_ocr_job

__all__ = ["celery_app", "process_ocr_job"]
