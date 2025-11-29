"""Policy rule schemas."""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class PolicyRuleCreate(BaseModel):
    """Schema for creating a policy rule."""
    name: str
    description: Optional[str] = None
    scope: str = Field(..., description="namespace or cluster")
    env_restrictions: Optional[Dict[str, Any]] = None
    sensitive_resources: Optional[List[str]] = None
    enforcement_mode: str = Field(default="warn", description="warn or block")


class PolicyRuleResponse(BaseModel):
    """Schema for policy rule response."""
    id: int
    name: str
    description: Optional[str] = None
    scope: str
    env_restrictions: Optional[Dict[str, Any]] = None
    sensitive_resources: Optional[List[str]] = None
    enforcement_mode: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class PolicyRuleUpdate(BaseModel):
    """Schema for updating a policy rule."""
    description: Optional[str] = None
    scope: Optional[str] = None
    env_restrictions: Optional[Dict[str, Any]] = None
    sensitive_resources: Optional[List[str]] = None
    enforcement_mode: Optional[str] = None

