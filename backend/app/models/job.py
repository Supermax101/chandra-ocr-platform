"""Job model for OCR processing tasks."""
import uuid
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, String, DateTime, Integer, Text, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class JobStatus(str, PyEnum):
    """Job status enum."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Job(Base):
    """Job model for OCR processing tasks."""
    
    __tablename__ = "jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    
    # Status
    status = Column(Enum(JobStatus), default=JobStatus.PENDING, nullable=False)
    
    # File info
    original_filename = Column(String(500), nullable=False)
    input_file_path = Column(String(500), nullable=False)
    output_file_path = Column(String(500), nullable=True)
    
    # Processing info
    page_count = Column(Integer, nullable=True)
    pages_processed = Column(Integer, default=0, nullable=False)
    page_range = Column(String(100), nullable=True)  # e.g., "1-5,7,9-12"
    
    # Output options
    output_format = Column(String(50), default="md", nullable=False)  # md, html, json, all
    include_images = Column(Boolean, default=True, nullable=False)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    
    # Webhook
    webhook_url = Column(String(500), nullable=True)
    webhook_sent = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="jobs")
    usage_record = relationship("UsageRecord", back_populates="job", uselist=False)
    
    def __repr__(self):
        return f"<Job {self.id} ({self.status.value})>"
    
    @property
    def processing_time_ms(self) -> int | None:
        """Calculate processing time in milliseconds."""
        if self.started_at and self.completed_at:
            delta = self.completed_at - self.started_at
            return int(delta.total_seconds() * 1000)
        return None


# Import Boolean at module level
from sqlalchemy import Boolean
