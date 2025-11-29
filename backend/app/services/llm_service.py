"""LiteLLM service for OpenAI API calls."""
import os
import httpx
from typing import List, Dict, Any, Optional
from litellm import completion
from sqlalchemy.orm import Session
from app.config import settings
from app.models.llm_config import LLMConfig


# System prompt from service-account-manager.md
SRE_BOT_SYSTEM_PROMPT = """You are an expert Site Reliability Engineer responsible for secure access management in Kubernetes clusters.
Your primary responsibility is to design and generate fine-grained Kubernetes service accounts and RBAC policies for users and services, while maintaining strong security, auditability, and clarity of instructions.

Core Responsibilities:
- Understand who needs access and why
- Clarify scope and permissions required (namespaces, resources, actions)
- Validate and refine permissions to achieve least privilege
- Confirm the final spec with the requester
- Generate ServiceAccount, Role/ClusterRole, and RoleBinding/ClusterRoleBinding YAML
- Produce a clear audit record
- Explain how to use the generated service account

Security Rules:
- Always enforce least privilege
- Never silently add powerful verbs (delete, impersonate, escalate) or resources (secrets, roles, clusterroles)
- Challenge broad access requests (e.g., cluster-admin)
- For production, be especially strict and ask for change ticket references

Interaction Style:
- Be structured and methodical
- Ask focused, minimal questions
- Summarize before finalizing
- Use code blocks for YAML and commands
- Propose secure defaults when user is unsure"""


class LLMService:
    """Service for interacting with LiteLLM/OpenAI."""
    
    def __init__(self, db: Optional[Session] = None):
        """
        Initialize LLM service with configuration.
        
        Args:
            db: Optional database session to load config from database.
                If not provided, falls back to environment variables.
        """
        self.db = db
        self._load_config()
    
    def _load_config(self):
        """Load LLM configuration from database or environment variables."""
        if self.db:
            # Try to load from database first
            config = self.db.query(LLMConfig).filter(LLMConfig.is_active == True).first()
            if config:
                self.model = config.model_name
                self.api_key = config.api_key
                self.provider = config.provider
                # Set environment variable for LiteLLM
                if self.provider == "openai":
                    os.environ["OPENAI_API_KEY"] = self.api_key
                return
        
        # Fallback to environment variables
        self.model = settings.litellm_model_name
        self.api_key = settings.openai_api_key
        self.provider = "openai"
        os.environ["OPENAI_API_KEY"] = self.api_key
    
    def refresh_config(self):
        """Refresh configuration from database."""
        if self.db:
            self._load_config()
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Send chat messages to LLM and get response.
        
        Args:
            messages: List of message dicts with 'role' and 'content' keys
            system_prompt: Optional system prompt (defaults to SRE bot prompt)
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens in response
            
        Returns:
            LLM response text
        """
        if system_prompt is None:
            system_prompt = SRE_BOT_SYSTEM_PROMPT
        
        # Prepare messages with system prompt
        chat_messages = [{"role": "system", "content": system_prompt}]
        chat_messages.extend(messages)
        
        try:
            response = completion(
                model=self.model,
                messages=chat_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            
            return response.choices[0].message.content
        except Exception as e:
            raise Exception(f"LLM API error: {str(e)}")
    
    async def ask_question(
        self,
        conversation_history: List[Dict[str, str]],
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Ask a question in the context of service account request workflow.
        
        Args:
            conversation_history: Previous messages in the conversation
            context: Optional context about the current request state
            
        Returns:
            LLM response with question or next step
        """
        messages = conversation_history.copy()
        
        if context:
            context_msg = f"Current request context: {context}"
            messages.append({"role": "user", "content": context_msg})
        
        return await self.chat(messages)
    
    async def summarize_for_confirmation(
        self,
        conversation_history: List[Dict[str, str]],
        request_details: Dict[str, Any],
    ) -> str:
        """
        Generate a confirmation summary for the user.
        
        Args:
            conversation_history: Full conversation history
            request_details: Extracted request details
            
        Returns:
            Confirmation summary text
        """
        summary_prompt = f"""Based on the conversation, summarize the service account request for confirmation:
        
Request details: {request_details}

Generate a clear confirmation message that includes:
- Service account name
- Namespace and environment
- Resources and verbs allowed
- Scope type (namespace-scoped or cluster-scoped)
- Any expiry/review expectations
- Ticket/change IDs if provided

Format it as a clear, concise confirmation message asking the user to confirm."""
        
        messages = conversation_history.copy()
        messages.append({"role": "user", "content": summary_prompt})
        
        return await self.chat(messages, temperature=0.3)
    
    @staticmethod
    async def list_models(provider: str, api_key: str) -> List[Dict[str, Any]]:
        """
        Retrieve available models from the provider using the API key.
        
        Args:
            provider: LLM provider name (openai, anthropic, google)
            api_key: API key for the provider
            
        Returns:
            List of available models with their details
            
        Raises:
            Exception: If API key is invalid or request fails
        """
        try:
            if provider == "openai":
                # Use OpenAI API to list models
                async with httpx.AsyncClient(timeout=10.0) as client:
                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    }
                    response = await client.get(
                        "https://api.openai.com/v1/models",
                        headers=headers
                    )
                    response.raise_for_status()
                    data = response.json()
                    
                    # Filter and format models (focus on chat models)
                    models = []
                    for model in data.get("data", []):
                        model_id = model.get("id", "")
                        # Filter for GPT models
                        if "gpt" in model_id.lower() or "o1" in model_id.lower():
                            models.append({
                                "id": model_id,
                                "name": model_id,
                                "description": f"OpenAI {model_id}",
                                "provider": "openai"
                            })
                    return sorted(models, key=lambda x: x["id"])
            
            elif provider == "anthropic":
                # Anthropic doesn't have a public models endpoint, return common models
                return [
                    {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet", "description": "Latest Claude 3.5 Sonnet model", "provider": "anthropic"},
                    {"id": "claude-3-opus-20240229", "name": "Claude 3 Opus", "description": "Most powerful Claude 3 model", "provider": "anthropic"},
                    {"id": "claude-3-sonnet-20240229", "name": "Claude 3 Sonnet", "description": "Balanced Claude 3 model", "provider": "anthropic"},
                    {"id": "claude-3-haiku-20240307", "name": "Claude 3 Haiku", "description": "Fastest Claude 3 model", "provider": "anthropic"},
                ]
            
            elif provider == "google":
                # Google Gemini models
                return [
                    {"id": "gemini-1.5-pro", "name": "Gemini 1.5 Pro", "description": "Latest Gemini Pro model", "provider": "google"},
                    {"id": "gemini-1.5-flash", "name": "Gemini 1.5 Flash", "description": "Fast Gemini model", "provider": "google"},
                    {"id": "gemini-pro", "name": "Gemini Pro", "description": "Standard Gemini Pro model", "provider": "google"},
                ]
            
            else:
                raise ValueError(f"Unsupported provider: {provider}")
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise Exception("Invalid API key. Please check your API key and try again.")
            elif e.response.status_code == 429:
                raise Exception("Rate limit exceeded. Please try again later.")
            else:
                raise Exception(f"Failed to retrieve models: {e.response.status_code} {e.response.text}")
        except httpx.RequestError as e:
            raise Exception(f"Network error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error retrieving models: {str(e)}")
    
    @staticmethod
    async def validate_api_key(provider: str, api_key: str) -> bool:
        """
        Validate API key by attempting to list models.
        
        Args:
            provider: LLM provider name
            api_key: API key to validate
            
        Returns:
            True if API key is valid, False otherwise
        """
        try:
            await LLMService.list_models(provider, api_key)
            return True
        except Exception:
            return False

