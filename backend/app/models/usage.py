"""Usage tracking model."""
import uuid
from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class UsageRecord(Base):
    """Usage record for tracking API usage and billing."""
    
    __tablename__ = "usage_records"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    api_key_id = Column(UUID(as_uuid=True), ForeignKey("api_keys.id"), nullable=False)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False)
    
    pages_processed = Column(Integer, nullable=False)
    processing_time_ms = Column(Integer, nullable=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="usage_records")
    api_key = relationship("APIKey", back_populates="usage_records")
    job = relationship("Job", back_populates="usage_record")
    
    def __repr__(self):
        return f"<UsageRecord {self.id} - {self.pages_processed} pages>"
