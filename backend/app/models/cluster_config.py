"""Cluster configuration model."""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from app.db.session import Base


class ClusterConfig(Base):
    """Kubernetes cluster configuration."""
    
    __tablename__ = "cluster_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    environment = Column(String(50), nullable=False, index=True)  # dev, stage, prod
    description = Column(Text, nullable=True)
    kube_context_name = Column(String(255), nullable=True)
    kubeconfig_ref = Column(Text, nullable=True)  # Reference to kubeconfig storage
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

