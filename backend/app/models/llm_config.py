"""LLM configuration model."""
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime
from sqlalchemy.sql import func
from app.db.session import Base


class LLMConfig(Base):
    """LLM provider configuration."""
    
    __tablename__ = "llm_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String(50), nullable=False, default="openai")  # openai, anthropic, etc.
    api_key = Column(Text, nullable=False)  # Encrypted in production
    model_name = Column(String(255), nullable=False, default="gpt-4")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

