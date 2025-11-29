"""Application configuration using Pydantic settings."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # OpenAI / LiteLLM Configuration
    openai_api_key: str
    litellm_model_name: str = "gpt-4"
    
    # Database Configuration
    database_url: str
    
    # MCP Server Configuration
    k8s_mcp_server_url: str = "http://localhost:8080"
    
    # Application Environment
    app_env: str = "dev"  # dev, stage, prod
    
    # Authentication
    auth_api_key: str
    
    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()

