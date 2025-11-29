"""Audit record schemas."""
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime


class AuditRecordResponse(BaseModel):
    """Schema for audit record response."""
    id: int
    service_account_request_id: int
    event_type: str
    payload: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class AuditRecordList(BaseModel):
    """Schema for audit record list with filters."""
    records: list[AuditRecordResponse]
    total: int
    page: int
    page_size: int

