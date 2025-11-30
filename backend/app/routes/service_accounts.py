"""Service account request routes."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.session import get_db
from app.security.auth import verify_api_key
from app.schemas.service_account import (
    ServiceAccountRequestCreate,
    ServiceAccountRequestResponse,
    ChatMessageRequest,
    ChatMessageResponse,
    ConfirmRequest,
    ApplyRequest,
    ManifestResponse,
    ServiceAccountRequestList,
)
from app.models.service_account_request import ServiceAccountRequest
from app.models.generated_manifest import GeneratedManifest
from app.models.user import User
from app.services.workflow_service import WorkflowService
from app.services.audit_service import AuditService

router = APIRouter()


@router.post("/service-accounts/request", response_model=ServiceAccountRequestResponse)
async def create_request(
    request_data: ServiceAccountRequestCreate,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Create a new service account request."""
    # Ensure user exists, create if not
    user = db.query(User).filter(User.id == request_data.requester_id).first()
    if not user:
        # Create a default user if it doesn't exist
        user = User(
            id=request_data.requester_id,
            name=f"user_{request_data.requester_id}",
            email=f"user_{request_data.requester_id}@example.com",
        )
        db.add(user)
        db.flush()  # Flush to get the user ID without committing
    
    # Verify cluster exists
    from app.models.cluster_config import ClusterConfig
    cluster = db.query(ClusterConfig).filter(ClusterConfig.id == request_data.cluster_id).first()
    if not cluster:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cluster {request_data.cluster_id} not found",
        )
    
    # Create request
    request = ServiceAccountRequest(**request_data.dict())
    db.add(request)
    db.commit()
    db.refresh(request)
    
    # Log initial request
    audit_service = AuditService(db)
    audit_service.log_event(
        request.id,
        "requested",
        {
            "requester_id": request.requester_id,
            "cluster_id": request.cluster_id,
            "namespace": request.namespace,
            "service_account_name": request.service_account_name,
        },
    )
    
    return request


@router.get("/service-accounts/{request_id}", response_model=ServiceAccountRequestResponse)
async def get_request(
    request_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get a service account request by ID."""
    request = db.query(ServiceAccountRequest).filter(
        ServiceAccountRequest.id == request_id
    ).first()
    
    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Request {request_id} not found",
        )
    
    return request


@router.get("/service-accounts", response_model=List[ServiceAccountRequestList])
async def list_requests(
    status_filter: Optional[str] = Query(None, alias="status"),
    cluster_id: Optional[int] = Query(None),
    environment: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """List service account requests with optional filters."""
    query = db.query(ServiceAccountRequest)
    
    if status_filter:
        query = query.filter(ServiceAccountRequest.status == status_filter)
    if cluster_id:
        query = query.filter(ServiceAccountRequest.cluster_id == cluster_id)
    if environment:
        query = query.filter(ServiceAccountRequest.environment == environment)
    
    requests = query.order_by(ServiceAccountRequest.created_at.desc()).all()
    return requests


@router.post("/service-accounts/{request_id}/chat", response_model=ChatMessageResponse)
async def chat(
    request_id: int,
    chat_request: ChatMessageRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Send a chat message to the workflow."""
    workflow_service = WorkflowService(db)
    
    try:
        response = await workflow_service.process_chat_message(
            request_id,
            chat_request.message,
        )
        return ChatMessageResponse(**response)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Workflow error: {str(e)}",
        )


@router.post("/service-accounts/{request_id}/confirm", response_model=ManifestResponse)
async def confirm_request(
    request_id: int,
    confirm_request: ConfirmRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Confirm request and generate manifests."""
    workflow_service = WorkflowService(db)
    
    try:
        manifests = await workflow_service.confirm_and_generate(request_id)
        
        # Save manifests to database
        existing_manifest = db.query(GeneratedManifest).filter(
            GeneratedManifest.service_account_request_id == request_id
        ).first()
        
        if existing_manifest:
            # Update existing
            for key, value in manifests.items():
                setattr(existing_manifest, key, value)
        else:
            # Create new
            manifest = GeneratedManifest(
                service_account_request_id=request_id,
                **manifests,
            )
            db.add(manifest)
        
        db.commit()
        
        return ManifestResponse(**manifests)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating manifests: {str(e)}",
        )


@router.post("/service-accounts/{request_id}/apply")
async def apply_manifests(
    request_id: int,
    apply_request: ApplyRequest,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Apply manifests to cluster via MCP."""
    workflow_service = WorkflowService(db)
    
    try:
        result = await workflow_service.apply_to_cluster(
            request_id,
            apply_request.cluster_id,
            dry_run=apply_request.dry_run,
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error applying manifests: {str(e)}",
        )

