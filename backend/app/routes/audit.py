"""Audit record routes."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.db.session import get_db
from app.security.auth import verify_api_key
from app.schemas.audit import AuditRecordResponse, AuditRecordList
from app.models.audit_record import AuditRecord

router = APIRouter()


@router.get("/audit", response_model=AuditRecordList)
async def list_audit_records(
    request_id: Optional[int] = Query(None),
    event_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """List audit records with optional filters."""
    query = db.query(AuditRecord)
    
    if request_id:
        query = query.filter(AuditRecord.service_account_request_id == request_id)
    if event_type:
        query = query.filter(AuditRecord.event_type == event_type)
    
    total = query.count()
    
    records = query.order_by(
        AuditRecord.created_at.desc()
    ).offset((page - 1) * page_size).limit(page_size).all()
    
    return AuditRecordList(
        records=[AuditRecordResponse.model_validate(r) for r in records],
        total=total,
        page=page,
        page_size=page_size,
    )

