"""Policy rule routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.session import get_db
from app.security.auth import verify_api_key
from app.schemas.policy import PolicyRuleCreate, PolicyRuleResponse, PolicyRuleUpdate
from app.models.policy_rule import PolicyRule

router = APIRouter()


@router.get("/policies", response_model=List[PolicyRuleResponse])
async def list_policies(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """List all policy rules."""
    policies = db.query(PolicyRule).all()
    return policies


@router.post("/policies", response_model=PolicyRuleResponse, status_code=status.HTTP_201_CREATED)
async def create_policy(
    policy_data: PolicyRuleCreate,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Create a new policy rule."""
    # Check if policy with same name exists
    existing = db.query(PolicyRule).filter(PolicyRule.name == policy_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Policy with name '{policy_data.name}' already exists",
        )
    
    policy = PolicyRule(**policy_data.dict())
    db.add(policy)
    db.commit()
    db.refresh(policy)
    
    return policy


@router.get("/policies/{policy_id}", response_model=PolicyRuleResponse)
async def get_policy(
    policy_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get a policy rule by ID."""
    policy = db.query(PolicyRule).filter(PolicyRule.id == policy_id).first()
    
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Policy {policy_id} not found",
        )
    
    return policy


@router.put("/policies/{policy_id}", response_model=PolicyRuleResponse)
async def update_policy(
    policy_id: int,
    policy_update: PolicyRuleUpdate,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Update a policy rule."""
    policy = db.query(PolicyRule).filter(PolicyRule.id == policy_id).first()
    
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Policy {policy_id} not found",
        )
    
    # Update fields
    update_data = policy_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(policy, key, value)
    
    db.commit()
    db.refresh(policy)
    
    return policy


@router.delete("/policies/{policy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_policy(
    policy_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Delete a policy rule."""
    policy = db.query(PolicyRule).filter(PolicyRule.id == policy_id).first()
    
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Policy {policy_id} not found",
        )
    
    db.delete(policy)
    db.commit()
    
    return None

