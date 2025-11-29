"""Policy rule model for least-privilege enforcement."""
from sqlalchemy import Column, Integer, String, Text, JSON, DateTime
from sqlalchemy.sql import func
from app.db.session import Base


class PolicyRule(Base):
    """Policy rules for enforcing least-privilege and security guardrails."""
    
    __tablename__ = "policy_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    scope = Column(String(50), nullable=False)  # namespace, cluster
    env_restrictions = Column(JSON, nullable=True)  # e.g., {"prod": {"block_delete": true}}
    sensitive_resources = Column(JSON, nullable=True)  # e.g., ["secrets", "roles", "clusterroles"]
    enforcement_mode = Column(String(50), nullable=False, default="warn")  # warn, block
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

