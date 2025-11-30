"""Service for reading LLM configuration from database."""
from typing import Optional
from sqlalchemy.orm import Session
from app.config import settings
from app.models.llm_config import LLMConfig


class LLMConfigService:
    """Service for reading LLM configuration (model, provider, API key) from database."""
    
    def __init__(self, db: Optional[Session] = None):
        """
        Initialize config service.
        
        Args:
            db: Optional database session to load config from database.
                If not provided, falls back to environment variables.
        """
        self.db = db
    
    def get_provider(self) -> str:
        """Get LLM provider name."""
        if self.db:
            config = self.db.query(LLMConfig).filter(LLMConfig.is_active == True).first()
            if config:
                return config.provider
        
        return "openai"
    
    def get_model_name(self) -> str:
        """Get LLM model name."""
        if self.db:
            config = self.db.query(LLMConfig).filter(LLMConfig.is_active == True).first()
            if config:
                return config.model_name
        
        return settings.litellm_model_name
    
    def get_api_key(self) -> str:
        """Get LLM API key."""
        if self.db:
            config = self.db.query(LLMConfig).filter(LLMConfig.is_active == True).first()
            if config:
                return config.api_key
        
        return settings.openai_api_key
    
    def get_model_config(self) -> str:
        """
        Get the model configuration string for ADK agents.
        Format: 'openai/gpt-4' or 'anthropic/claude-3-5-sonnet' etc.
        
        Returns:
            Model string in format compatible with ADK
        """
        provider = self.get_provider()
        model_name = self.get_model_name()
        
        # Format for ADK
        if provider == "openai":
            return f"openai/{model_name}"
        elif provider == "anthropic":
            return f"anthropic/{model_name}"
        elif provider == "google":
            # Google models may use different format
            return model_name
        else:
            return f"{provider}/{model_name}"

