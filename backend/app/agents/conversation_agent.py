"""Conversation Agent for collecting requirements and asking questions using Google ADK."""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from google.adk.agents.llm_agent import Agent
from app.agents.agent_config import create_conversation_agent
from app.agents.tools.audit_tool import AuditTool
from app.services.audit_service import AuditService


class ConversationAgent:
    """Agent responsible for conversational interaction with users using Google ADK."""
    
    def __init__(self, db: Session):
        """Initialize conversation agent with ADK."""
        self.db = db
        self.audit_service = AuditService(db)
        self.audit_tool = AuditTool(self.audit_service)
        # Create ADK agent
        self.adk_agent = create_conversation_agent(db)
    
    async def ask_question(
        self,
        request_id: int,
        conversation_history: List[Dict[str, str]],
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Generate and ask the next question to collect requirements using ADK agent.
        
        Args:
            request_id: Service account request ID
            conversation_history: Previous conversation messages
            context: Optional context about current request state
            
        Returns:
            Question string to ask the user
        """
        # Prepare context message
        if context is None:
            context = {}
        
        context_msg = f"Current request context: {context}"
        
        # Build message content from conversation history and context
        # ADK will handle session management internally
        messages = []
        for msg in conversation_history:
            messages.append(msg.get("content", ""))
        messages.append(context_msg)
        
        # Run ADK agent - let ADK handle session management
        # Pass messages directly, ADK will create and manage the session
        user_message = "\n".join(messages)
        response = await self.adk_agent.run(user_message)
        
        # Extract question from response
        question = ""
        if response.messages:
            # Get the last assistant message
            for msg in reversed(response.messages):
                if hasattr(msg, 'role') and msg.role == 'assistant':
                    question = msg.content if hasattr(msg, 'content') else str(msg)
                    break
            # Fallback: get last message content
            if not question:
                question = response.messages[-1].content if hasattr(response.messages[-1], 'content') else str(response.messages[-1])
        
        # Log the question
        self.audit_tool.log_question_asked(
            service_account_request_id=request_id,
            question=question,
            context=context,
        )
        
        return question
    
    async def extract_permissions(
        self,
        request_id: int,
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """
        Extract permissions from conversation when enough information is gathered using ADK agent.
        
        Args:
            request_id: Service account request ID
            conversation_history: Full conversation history
            
        Returns:
            Dictionary with extracted permissions and metadata
        """
        extraction_prompt = """Based on the conversation, extract the requested permissions in JSON format:
{
  "permissions": [
    {
      "apiGroup": "",
      "resources": ["pods"],
      "verbs": ["get", "list", "watch"]
    }
  ],
  "is_cluster_scoped": false,
  "owner": "team-name",
  "ticket_id": "TICKET-123"
}

Extract only what has been confirmed. If information is missing, respond with a question."""
        
        # Build message from conversation history and extraction prompt
        # ADK will handle session management internally
        messages = []
        for msg in conversation_history:
            messages.append(msg.get("content", ""))
        messages.append(extraction_prompt)
        
        user_message = "\n".join(messages)
        response = await self.adk_agent.run(user_message)
        
        # Extract response content
        llm_response = ""
        if response.messages:
            # Get the last assistant message
            for msg in reversed(response.messages):
                if hasattr(msg, 'role') and msg.role == 'assistant':
                    llm_response = msg.content if hasattr(msg, 'content') else str(msg)
                    break
            # Fallback: get last message content
            if not llm_response:
                llm_response = response.messages[-1].content if hasattr(response.messages[-1], 'content') else str(response.messages[-1])
        
        # Try to parse JSON from response
        import json
        import re
        
        json_match = re.search(r'\{[\s\S]*\}', llm_response)
        if json_match:
            try:
                extracted_data = json.loads(json_match.group())
                return extracted_data
            except json.JSONDecodeError:
                pass
        
        # If extraction fails, return structure indicating more info needed
        return {
            "permissions": [],
            "is_cluster_scoped": False,
            "needs_more_info": True,
            "llm_response": llm_response,
        }
    
    async def summarize_for_confirmation(
        self,
        request_id: int,
        conversation_history: List[Dict[str, str]],
        request_details: Dict[str, Any],
    ) -> str:
        """
        Generate a confirmation summary for the user using ADK agent.
        
        Args:
            request_id: Service account request ID
            conversation_history: Full conversation history
            request_details: Extracted request details
            
        Returns:
            Confirmation summary text
        """
        summary_prompt = f"""Generate a confirmation summary for the following service account request:

Request Details:
{request_details}

Provide a clear, structured summary that the user can review and confirm."""
        
        # Build message from conversation history and summary prompt
        # ADK will handle session management internally
        messages = []
        for msg in conversation_history:
            messages.append(msg.get("content", ""))
        messages.append(summary_prompt)
        
        user_message = "\n".join(messages)
        response = await self.adk_agent.run(user_message)
        
        # Extract summary from response
        summary = ""
        if response.messages:
            # Get the last assistant message
            for msg in reversed(response.messages):
                if hasattr(msg, 'role') and msg.role == 'assistant':
                    summary = msg.content if hasattr(msg, 'content') else str(msg)
                    break
            # Fallback: get last message content
            if not summary:
                summary = response.messages[-1].content if hasattr(response.messages[-1], 'content') else str(response.messages[-1])
        
        if not summary:
            summary = "Please review and confirm the service account request details above."
        
        return summary

