"""Debug routes for ADK agent tracing and debugging."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from app.db.session import get_db
from app.security.auth import verify_api_key
from app.models.service_account_request import ServiceAccountRequest
from app.models.audit_record import AuditRecord
from app.models.generated_manifest import GeneratedManifest

router = APIRouter()


@router.get("/debug/traces/{request_id}")
async def get_traces(
    request_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
) -> Dict[str, Any]:
    """
    Get agent invocation traces for a request.
    
    Returns invocations with tool calls and execution details.
    """
    request = db.query(ServiceAccountRequest).filter(
        ServiceAccountRequest.id == request_id
    ).first()
    
    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Request {request_id} not found",
        )
    
    # Get audit records to build invocation traces
    audit_records = db.query(AuditRecord).filter(
        AuditRecord.service_account_request_id == request_id
    ).order_by(AuditRecord.created_at).all()
    
    invocations: List[Dict[str, Any]] = []
    current_invocation: Dict[str, Any] = {}
    
    for record in audit_records:
        if record.event_type == "clarified":
            # User message or agent question
            payload = record.payload or {}
            if "answer" in payload:
                # User input - start new invocation
                if current_invocation:
                    invocations.append(current_invocation)
                
                current_invocation = {
                    "id": f"inv-{record.id}",
                    "timestamp": record.created_at.isoformat(),
                    "agent": "conversation_agent",
                    "input": payload.get("answer", ""),
                    "status": "completed",
                    "tool_calls": [],
                }
            elif "question" in payload:
                # Agent output
                if current_invocation:
                    current_invocation["output"] = payload.get("question", "")
        elif record.event_type == "policy_check":
            # Policy agent tool call
            payload = record.payload or {}
            if current_invocation:
                current_invocation["tool_calls"].append({
                    "name": "check_policies",
                    "input": {
                        "environment": payload.get("environment"),
                        "namespace": payload.get("namespace"),
                    },
                    "output": {
                        "is_blocked": payload.get("is_blocked", False),
                        "warnings": payload.get("warnings", []),
                    },
                    "status": "completed",
                })
        elif record.event_type == "generated_yaml":
            # RBAC agent tool call
            payload = record.payload or {}
            if current_invocation:
                current_invocation["tool_calls"].append({
                    "name": "generate_manifests",
                    "input": {
                        "has_service_account": payload.get("has_service_account", False),
                        "has_role": payload.get("has_role", False),
                        "has_cluster_role": payload.get("has_cluster_role", False),
                    },
                    "output": payload,
                    "status": "completed",
                })
    
    if current_invocation:
        invocations.append(current_invocation)
    
    return {
        "request_id": request_id,
        "invocations": invocations,
    }


@router.get("/debug/events/{request_id}")
async def get_events(
    request_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
) -> Dict[str, Any]:
    """Get all events for a request."""
    request = db.query(ServiceAccountRequest).filter(
        ServiceAccountRequest.id == request_id
    ).first()
    
    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Request {request_id} not found",
        )
    
    audit_records = db.query(AuditRecord).filter(
        AuditRecord.service_account_request_id == request_id
    ).order_by(AuditRecord.created_at).all()
    
    events = []
    for record in audit_records:
        events.append({
            "type": record.event_type,
            "timestamp": record.created_at.isoformat(),
            "message": f"Event: {record.event_type}",
            "payload": record.payload,
        })
    
    return {
        "request_id": request_id,
        "events": events,
    }


@router.get("/debug/state/{request_id}")
async def get_state(
    request_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
) -> Dict[str, Any]:
    """Get current agent state for a request."""
    request = db.query(ServiceAccountRequest).filter(
        ServiceAccountRequest.id == request_id
    ).first()
    
    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Request {request_id} not found",
        )
    
    # Get manifests if available
    manifest = db.query(GeneratedManifest).filter(
        GeneratedManifest.service_account_request_id == request_id
    ).first()
    
    state = {
        "request_id": request.id,
        "status": request.status,
        "workflow_state": _get_workflow_state(request),
        "namespace": request.namespace,
        "service_account_name": request.service_account_name,
        "environment": request.environment,
        "requested_permissions": request.requested_permissions,
        "final_permissions": request.final_permissions,
        "has_manifests": manifest is not None,
    }
    
    return {
        "request_id": request_id,
        "state": state,
    }


def _get_workflow_state(request: ServiceAccountRequest) -> str:
    """Determine workflow state from request."""
    if request.status == "rejected":
        return "rejected"
    elif request.status == "completed":
        return "completed"
    elif request.status == "awaiting_confirmation":
        return "summarize_for_confirmation"
    elif request.final_permissions:
        return "policy_check"
    elif request.requested_permissions:
        return "refine_permissions"
    else:
        return "collect_requirements"

