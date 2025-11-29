"""Service account request schemas."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ServiceAccountRequestCreate(BaseModel):
    """Schema for creating a service account request."""
    requester_id: int
    cluster_id: int
    environment: str = Field(..., description="dev, stage, or prod")
    namespace: str
    service_account_name: str
    ticket_id: Optional[str] = None
    change_id: Optional[str] = None
    justification: Optional[str] = None


class ServiceAccountRequestResponse(BaseModel):
    """Schema for service account request response."""
    id: int
    requester_id: int
    cluster_id: int
    environment: str
    namespace: str
    service_account_name: str
    requested_permissions: Optional[List[Dict[str, Any]]] = None
    final_permissions: Optional[List[Dict[str, Any]]] = None
    status: str
    ticket_id: Optional[str] = None
    change_id: Optional[str] = None
    justification: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ChatMessageRequest(BaseModel):
    """Schema for chat message request."""
    message: str


class ChatMessageResponse(BaseModel):
    """Schema for chat message response."""
    message: str
    state: str
    request_id: int
    warnings: Optional[List[str]] = None
    request_details: Optional[Dict[str, Any]] = None


class ConfirmRequest(BaseModel):
    """Schema for confirming a request."""
    pass  # No additional fields needed


class ApplyRequest(BaseModel):
    """Schema for applying manifests."""
    cluster_id: str
    dry_run: bool = True


class ManifestResponse(BaseModel):
    """Schema for generated manifests."""
    sa_yaml: str
    role_yaml: Optional[str] = None
    rolebinding_yaml: Optional[str] = None
    clusterrole_yaml: Optional[str] = None
    clusterrolebinding_yaml: Optional[str] = None


class ServiceAccountRequestList(BaseModel):
    """Schema for listing service account requests."""
    id: int
    requester_id: int
    cluster_id: int
    environment: str
    namespace: str
    service_account_name: str
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

