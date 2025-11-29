"""LLM configuration schemas."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class LLMConfigCreate(BaseModel):
    """Schema for creating LLM configuration."""
    provider: str = Field(default="openai", description="LLM provider (openai, anthropic, etc.)")
    api_key: str = Field(..., description="API key for the LLM provider")
    model_name: str = Field(default="gpt-4", description="Model name to use")
    is_active: bool = Field(default=True, description="Whether this config is active")


class LLMConfigUpdate(BaseModel):
    """Schema for updating LLM configuration."""
    provider: Optional[str] = None
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    is_active: Optional[bool] = None


class LLMConfigResponse(BaseModel):
    """Schema for LLM configuration response (without sensitive API key)."""
    id: int
    provider: str
    model_name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class LLMConfigFullResponse(BaseModel):
    """Schema for LLM configuration with API key (for admin use)."""
    id: int
    provider: str
    api_key: str
    model_name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ModelInfo(BaseModel):
    """Schema for model information."""
    id: str
    name: str
    description: str
    provider: str


class ListModelsRequest(BaseModel):
    """Schema for listing models request."""
    provider: str = Field(..., description="LLM provider (openai, anthropic, google)")
    api_key: str = Field(..., description="API key for the provider")


class ListModelsResponse(BaseModel):
    """Schema for listing models response."""
    models: List[ModelInfo]
    provider: str
    api_key_valid: bool
