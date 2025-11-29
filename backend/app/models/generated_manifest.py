"""Generated manifest model."""
from sqlalchemy import Column, Integer, ForeignKey, Text, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.session import Base


class GeneratedManifest(Base):
    """Generated Kubernetes manifests for service account requests."""
    
    __tablename__ = "generated_manifests"
    
    id = Column(Integer, primary_key=True, index=True)
    service_account_request_id = Column(Integer, ForeignKey("service_account_requests.id"), nullable=False, unique=True, index=True)
    sa_yaml = Column(Text, nullable=False)  # ServiceAccount YAML
    role_yaml = Column(Text, nullable=True)  # Role YAML (nullable if ClusterRole is used)
    rolebinding_yaml = Column(Text, nullable=True)  # RoleBinding YAML (nullable if ClusterRoleBinding is used)
    clusterrole_yaml = Column(Text, nullable=True)  # ClusterRole YAML (optional)
    clusterrolebinding_yaml = Column(Text, nullable=True)  # ClusterRoleBinding YAML (optional)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    service_account_request = relationship("ServiceAccountRequest", back_populates="generated_manifest")

