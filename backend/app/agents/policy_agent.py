"""Policy Agent for enforcing policies and least-privilege validation using Google ADK."""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from google.adk.agents.llm_agent import Agent
from app.agents.agent_config import create_policy_agent
from app.agents.tools.audit_tool import AuditTool
from app.services.audit_service import AuditService
import json
import re


class PolicyAgent:
    """Agent responsible for policy enforcement and validation using Google ADK."""
    
    def __init__(self, db: Session):
        """Initialize policy agent with ADK."""
        self.db = db
        self.audit_service = AuditService(db)
        self.audit_tool = AuditTool(self.audit_service)
        # Create ADK agent
        self.adk_agent = create_policy_agent(db)
    
    async def enforce_policies(
        self,
        request_id: int,
        requested_permissions: List[Dict[str, Any]],
        environment: str,
        namespace: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Enforce policies on requested permissions using ADK agent.
        
        Args:
            request_id: Service account request ID
            requested_permissions: List of permission rules to check
            environment: Environment (dev, stage, prod)
            namespace: Optional namespace for namespace-scoped policies
            
        Returns:
            Dictionary with:
            - final_permissions: Adjusted permissions (None if blocked)
            - warnings: List of warning messages
            - is_blocked: Whether request is blocked
            - is_valid: Whether permissions follow least-privilege
        """
        policy_prompt = f"""Check and enforce policies for the following permissions:
- Permissions: {requested_permissions}
- Environment: {environment}
- Namespace: {namespace}

Use check_policies_tool to validate permissions and enforce policy rules.
Then use validate_least_privilege_tool to ensure least-privilege compliance."""

        # Run ADK agent - let ADK handle session management internally
        response = await self.adk_agent.run(policy_prompt)
        
        # Extract tool call results from ADK response
        policy_result = {}
        
        # Look for tool call results in the response
        if hasattr(response, 'tool_calls') and response.tool_calls:
            for tool_call in response.tool_calls:
                if tool_call.name == 'check_policies_tool' and tool_call.result:
                    policy_result = tool_call.result
                    break
        
        # If tool results not found in tool_calls, try to extract from messages
        if not policy_result and response.messages:
            for msg in reversed(response.messages):
                # Check if message contains tool result
                if hasattr(msg, 'tool_calls'):
                    for tool_call in msg.tool_calls:
                        if tool_call.name == 'check_policies_tool' and hasattr(tool_call, 'result'):
                            policy_result = tool_call.result
                            break
                    if policy_result:
                        break
                
                # Try to parse JSON from message content
                if hasattr(msg, 'content') and msg.content:
                    content = msg.content
                    # Look for JSON in the content
                    json_match = re.search(r'\{[\s\S]*"final_permissions"[\s\S]*\}', content)
                    if json_match:
                        try:
                            parsed = json.loads(json_match.group())
                            if 'final_permissions' in parsed or 'is_blocked' in parsed:
                                policy_result = parsed
                                break
                        except json.JSONDecodeError:
                            pass
        
        # If still no result, the agent should have called the tool
        if not policy_result:
            raise RuntimeError(
                "ADK agent did not return policy check results. The agent should call check_policies_tool."
            )
        
        # Log policy check
        self.audit_tool.log_event(
            service_account_request_id=request_id,
            event_type="policy_check",
            payload={
                "environment": environment,
                "namespace": namespace,
                "is_blocked": policy_result.get("is_blocked", False),
                "warnings": policy_result.get("warnings", []),
                "is_valid": policy_result.get("is_valid", True),
            },
        )
        
        return policy_result
    
    async def validate_least_privilege(
        self,
        request_id: int,
        permissions: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Validate that permissions follow least-privilege principles using ADK agent.
        
        Args:
            request_id: Service account request ID
            permissions: List of permission rules to validate
            
        Returns:
            Dictionary with validation result and warnings
        """
        validation_prompt = f"""Validate that the following permissions follow least-privilege principles:
{permissions}

Use validate_least_privilege_tool to check for wildcards, dangerous verbs, and sensitive resources."""
        
        # Run ADK agent - let ADK handle session management internally
        response = await self.adk_agent.run(validation_prompt)
        
        # Extract tool call results from ADK response
        result = {}
        
        # Look for tool call results in the response
        if hasattr(response, 'tool_calls') and response.tool_calls:
            for tool_call in response.tool_calls:
                if tool_call.name == 'validate_least_privilege_tool' and tool_call.result:
                    result = tool_call.result
                    break
        
        # If tool results not found in tool_calls, try to extract from messages
        if not result and response.messages:
            for msg in reversed(response.messages):
                # Check if message contains tool result
                if hasattr(msg, 'tool_calls'):
                    for tool_call in msg.tool_calls:
                        if tool_call.name == 'validate_least_privilege_tool' and hasattr(tool_call, 'result'):
                            result = tool_call.result
                            break
                    if result:
                        break
                
                # Try to parse JSON from message content
                if hasattr(msg, 'content') and msg.content:
                    content = msg.content
                    # Look for JSON in the content
                    json_match = re.search(r'\{[\s\S]*"is_valid"[\s\S]*\}', content)
                    if json_match:
                        try:
                            parsed = json.loads(json_match.group())
                            if 'is_valid' in parsed or 'warnings' in parsed:
                                result = parsed
                                break
                        except json.JSONDecodeError:
                            pass
        
        # If still no result, the agent should have called the tool
        if not result:
            raise RuntimeError(
                "ADK agent did not return validation results. The agent should call validate_least_privilege_tool."
            )
        
        # Log validation
        self.audit_tool.log_event(
            service_account_request_id=request_id,
            event_type="least_privilege_validation",
            payload=result,
        )
        
        return result

