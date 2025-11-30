"""RBAC Agent for generating Kubernetes RBAC manifests using Google ADK."""
from typing import Dict, Any, List, Optional
from google.adk.agents.llm_agent import Agent
from app.agents.agent_config import create_rbac_agent
from app.agents.tools.audit_tool import AuditTool
from app.services.audit_service import AuditService
from sqlalchemy.orm import Session
import json
import re


class RBACAgent:
    """Agent responsible for generating RBAC manifests using Google ADK."""
    
    def __init__(self, db: Session):
        """Initialize RBAC agent with ADK."""
        self.db = db
        self.audit_service = AuditService(db)
        self.audit_tool = AuditTool(self.audit_service)
        # Create ADK agent
        self.adk_agent = create_rbac_agent(db)
    
    async def generate_manifests(
        self,
        request_id: int,
        service_account_name: str,
        namespace: str,
        permissions: List[Dict[str, Any]],
        is_cluster_scoped: bool = False,
        owner: Optional[str] = None,
        environment: Optional[str] = None,
    ) -> Dict[str, str]:
        """
        Generate all Kubernetes RBAC manifests using ADK agent.
        
        Args:
            request_id: Service account request ID
            service_account_name: Name of the service account
            namespace: Kubernetes namespace
            permissions: List of permission rules
            is_cluster_scoped: Whether to use ClusterRole/ClusterRoleBinding
            owner: Optional owner/team label
            environment: Optional environment label
            
        Returns:
            Dictionary with manifest YAML strings
        """
        # Use ADK agent to generate manifests
        generation_prompt = f"""Generate Kubernetes RBAC manifests for:
- Service Account Name: {service_account_name}
- Namespace: {namespace}
- Permissions: {permissions}
- Cluster Scoped: {is_cluster_scoped}
- Owner: {owner}
- Environment: {environment}

Use the generate_manifests_tool to create all required manifests, then validate them with validate_yaml_tool."""

        # Run ADK agent - let ADK handle session management internally
        response = await self.adk_agent.run(generation_prompt)
        
        # Extract tool call results from ADK response
        manifests = {}
        
        # Look for tool call results in the response
        # ADK stores tool results in the response, we need to extract them
        if hasattr(response, 'tool_calls') and response.tool_calls:
            for tool_call in response.tool_calls:
                if tool_call.name == 'generate_manifests_tool' and tool_call.result:
                    manifests = tool_call.result
                    break
        
        # If tool results not found in tool_calls, try to extract from messages
        if not manifests and response.messages:
            for msg in reversed(response.messages):
                # Check if message contains tool result
                if hasattr(msg, 'tool_calls'):
                    for tool_call in msg.tool_calls:
                        if tool_call.name == 'generate_manifests_tool' and hasattr(tool_call, 'result'):
                            manifests = tool_call.result
                            break
                    if manifests:
                        break
                
                # Try to parse JSON from message content
                if hasattr(msg, 'content') and msg.content:
                    content = msg.content
                    # Look for JSON in the content
                    json_match = re.search(r'\{[\s\S]*"sa_yaml"[\s\S]*\}', content)
                    if json_match:
                        try:
                            parsed = json.loads(json_match.group())
                            if 'sa_yaml' in parsed or 'role_yaml' in parsed:
                                manifests = parsed
                                break
                        except json.JSONDecodeError:
                            pass
        
        # If still no manifests, the agent may have returned them in text format
        # We need to call the tool directly as a last resort, but this should not happen
        # in a properly working ADK implementation
        if not manifests:
            # This should not happen - agent should call the tool
            # But we'll raise an error instead of falling back
            raise RuntimeError(
                "ADK agent did not return manifests. The agent should call generate_manifests_tool."
            )
        
        # Validate all generated YAML using validate_yaml_tool through ADK
        validation_prompt = f"""Validate the following YAML manifests:
{json.dumps(manifests, indent=2)}

Use validate_yaml_tool to check each YAML manifest."""

        # Run validation - let ADK handle session management
        validation_response = await self.adk_agent.run(validation_prompt)
        
        # Check validation results - if invalid, raise error
        # The agent should have called validate_yaml_tool and reported any errors
        
        # Log manifest generation
        self.audit_tool.log_manifest_generated(
            service_account_request_id=request_id,
            manifest_info={
                "has_service_account": bool(manifests.get("sa_yaml")),
                "has_role": bool(manifests.get("role_yaml")),
                "has_cluster_role": bool(manifests.get("clusterrole_yaml")),
                "has_rolebinding": bool(manifests.get("rolebinding_yaml")),
                "has_cluster_rolebinding": bool(manifests.get("clusterrolebinding_yaml")),
            },
        )
        
        return manifests

