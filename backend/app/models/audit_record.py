"""Audit record model."""
from sqlalchemy import Column, Integer, String, ForeignKey, Text, JSON, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.session import Base


class AuditRecord(Base):
    """Audit log for all service account operations."""
    
    __tablename__ = "audit_records"
    
    id = Column(Integer, primary_key=True, index=True)
    service_account_request_id = Column(Integer, ForeignKey("service_account_requests.id"), nullable=False, index=True)
    event_type = Column(String(100), nullable=False, index=True)  # requested, clarified, confirmed, generated_yaml, applied_to_cluster, etc.
    payload = Column(JSON, nullable=True)  # Event-specific data
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    service_account_request = relationship("ServiceAccountRequest", back_populates="audit_records")

