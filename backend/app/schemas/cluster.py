"""Cluster configuration schemas."""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ClusterConfigCreate(BaseModel):
    """Schema for creating a cluster configuration."""
    name: str
    environment: str = Field(..., description="dev, stage, or prod")
    description: Optional[str] = None
    kube_context_name: Optional[str] = None
    kubeconfig_ref: Optional[str] = None
    is_active: bool = True


class ClusterConfigResponse(BaseModel):
    """Schema for cluster configuration response."""
    id: int
    name: str
    environment: str
    description: Optional[str] = None
    kube_context_name: Optional[str] = None
    kubeconfig_ref: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ClusterConfigUpdate(BaseModel):
    """Schema for updating a cluster configuration."""
    description: Optional[str] = None
    kube_context_name: Optional[str] = None
    kubeconfig_ref: Optional[str] = None
    is_active: Optional[bool] = None

