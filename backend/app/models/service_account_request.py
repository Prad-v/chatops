"""Service account request model."""
from sqlalchemy import Column, Integer, String, ForeignKey, Text, JSON, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.session import Base


class ServiceAccountRequest(Base):
    """Service account request tracking."""
    
    __tablename__ = "service_account_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    requester_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    cluster_id = Column(Integer, ForeignKey("cluster_configs.id"), nullable=False, index=True)
    environment = Column(String(50), nullable=False, index=True)  # dev, stage, prod
    namespace = Column(String(255), nullable=False, index=True)
    service_account_name = Column(String(255), nullable=False)
    requested_permissions = Column(JSON, nullable=True)  # List of apiGroups/resources/verbs
    final_permissions = Column(JSON, nullable=True)  # After policy enforcement
    status = Column(String(50), nullable=False, default="in_progress", index=True)  # in_progress, awaiting_confirmation, completed, rejected
    ticket_id = Column(String(255), nullable=True, index=True)
    change_id = Column(String(255), nullable=True)
    justification = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    requester = relationship("User", backref="service_account_requests")
    cluster = relationship("ClusterConfig", backref="service_account_requests")
    audit_records = relationship("AuditRecord", back_populates="service_account_request", cascade="all, delete-orphan")
    generated_manifest = relationship("GeneratedManifest", back_populates="service_account_request", uselist=False, cascade="all, delete-orphan")

