"""LLM configuration routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.session import get_db
from app.security.auth import verify_api_key
from app.schemas.llm_config import (
    LLMConfigCreate,
    LLMConfigResponse,
    LLMConfigFullResponse,
    LLMConfigUpdate,
    ListModelsRequest,
    ListModelsResponse,
)
from app.models.llm_config import LLMConfig
from app.services.llm_service import LLMService

router = APIRouter()


@router.get("/llm-configs", response_model=List[LLMConfigResponse])
async def list_llm_configs(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """List all LLM configurations (without API keys)."""
    configs = db.query(LLMConfig).all()
    return configs


@router.get("/llm-configs/active", response_model=LLMConfigFullResponse)
async def get_active_llm_config(
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get the active LLM configuration."""
    config = db.query(LLMConfig).filter(LLMConfig.is_active == True).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active LLM configuration found",
        )
    
    return config


@router.get("/llm-configs/{config_id}", response_model=LLMConfigFullResponse)
async def get_llm_config(
    config_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Get LLM configuration by ID (with API key)."""
    config = db.query(LLMConfig).filter(LLMConfig.id == config_id).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM config {config_id} not found",
        )
    
    return config


@router.post("/llm-configs", response_model=LLMConfigFullResponse, status_code=status.HTTP_201_CREATED)
async def create_llm_config(
    config_data: LLMConfigCreate,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Create a new LLM configuration."""
    # If this is set as active, deactivate all others
    if config_data.is_active:
        db.query(LLMConfig).update({LLMConfig.is_active: False})
    
    config = LLMConfig(**config_data.dict())
    db.add(config)
    db.commit()
    db.refresh(config)
    
    return config


@router.put("/llm-configs/{config_id}", response_model=LLMConfigFullResponse)
async def update_llm_config(
    config_id: int,
    config_update: LLMConfigUpdate,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Update an LLM configuration."""
    config = db.query(LLMConfig).filter(LLMConfig.id == config_id).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM config {config_id} not found",
        )
    
    # If setting as active, deactivate all others
    if config_update.is_active is True:
        db.query(LLMConfig).filter(LLMConfig.id != config_id).update({LLMConfig.is_active: False})
    
    # Update fields
    update_data = config_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(config, key, value)
    
    db.commit()
    db.refresh(config)
    
    return config


@router.delete("/llm-configs/{config_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_llm_config(
    config_id: int,
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key),
):
    """Delete an LLM configuration."""
    config = db.query(LLMConfig).filter(LLMConfig.id == config_id).first()
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM config {config_id} not found",
        )
    
    db.delete(config)
    db.commit()
    
    return None


@router.post("/llm-configs/list-models", response_model=ListModelsResponse)
async def list_models(
    request: ListModelsRequest,
    api_key: str = Depends(verify_api_key),
):
    """
    Retrieve available models from the provider using the provided API key.
    This validates the API key and returns available models.
    """
    try:
        models = await LLMService.list_models(request.provider, request.api_key)
        return ListModelsResponse(
            models=models,
            provider=request.provider,
            api_key_valid=True
        )
    except Exception as e:
        error_msg = str(e)
        # Check if it's an authentication error
        if "Invalid API key" in error_msg or "401" in error_msg:
            return ListModelsResponse(
                models=[],
                provider=request.provider,
                api_key_valid=False
            )
        # For other errors, still return invalid but with empty models
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )

