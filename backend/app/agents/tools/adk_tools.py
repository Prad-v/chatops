"""ADK-compatible tool functions for agents."""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.agents.tools.rbac_tool import RBACTool
from app.agents.tools.policy_tool import PolicyTool
from app.agents.tools.mcp_tool import MCPTool
from app.agents.tools.audit_tool import AuditTool


# Global tool instances (will be initialized with db session)
_rbac_tool: Optional[RBACTool] = None
_policy_tool: Optional[PolicyTool] = None
_mcp_tool: Optional[MCPTool] = None
_audit_tool: Optional[AuditTool] = None


def initialize_tools(db: Session, audit_service):
    """Initialize tool instances with database session."""
    global _rbac_tool, _policy_tool, _mcp_tool, _audit_tool
    _rbac_tool = RBACTool()
    _policy_tool = PolicyTool(db)
    _mcp_tool = MCPTool()
    _audit_tool = AuditTool(audit_service)


def generate_manifests_tool(
    service_account_name: str,
    namespace: str,
    permissions: List[Dict[str, Any]],
    is_cluster_scoped: bool = False,
    owner: Optional[str] = None,
    environment: Optional[str] = None,
) -> Dict[str, str]:
    """
    Generate all Kubernetes RBAC manifests for a service account.
    
    Args:
        service_account_name: Name of the service account
        namespace: Kubernetes namespace
        permissions: List of permission rules with apiGroup, resources, verbs
        is_cluster_scoped: Whether to use ClusterRole/ClusterRoleBinding
        owner: Optional owner/team label
        environment: Optional environment label
        
    Returns:
        Dictionary with manifest YAML strings (sa_yaml, role_yaml, etc.)
    """
    if _rbac_tool is None:
        raise RuntimeError("RBAC tool not initialized. Call initialize_tools() first.")
    return _rbac_tool.generate_manifests(
        service_account_name=service_account_name,
        namespace=namespace,
        permissions=permissions,
        is_cluster_scoped=is_cluster_scoped,
        owner=owner,
        environment=environment,
    )


def validate_yaml_tool(yaml_content: str) -> Dict[str, Any]:
    """
    Validate YAML syntax.
    
    Args:
        yaml_content: YAML string to validate
        
    Returns:
        Dictionary with 'valid' (bool) and 'error' (str or None)
    """
    if _rbac_tool is None:
        raise RuntimeError("RBAC tool not initialized. Call initialize_tools() first.")
    return _rbac_tool.validate_yaml(yaml_content)


def check_policies_tool(
    requested_permissions: List[Dict[str, Any]],
    environment: str,
    namespace: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Check requested permissions against policy rules and enforce policies.
    
    Args:
        requested_permissions: List of permission rules to check
        environment: Environment (dev, stage, prod)
        namespace: Optional namespace for namespace-scoped policies
        
    Returns:
        Dictionary with final_permissions, warnings, is_blocked, is_valid
    """
    if _policy_tool is None:
        raise RuntimeError("Policy tool not initialized. Call initialize_tools() first.")
    return _policy_tool.check_policies(
        requested_permissions=requested_permissions,
        environment=environment,
        namespace=namespace,
    )


def validate_least_privilege_tool(
    permissions: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Validate that permissions follow least-privilege principles.
    
    Args:
        permissions: List of permission rules to validate
        
    Returns:
        Dictionary with is_valid (bool) and warnings (list)
    """
    if _policy_tool is None:
        raise RuntimeError("Policy tool not initialized. Call initialize_tools() first.")
    return _policy_tool.validate_least_privilege(permissions)


async def dry_run_manifest_tool(
    cluster_id: str,
    manifest_yaml: str,
) -> Dict[str, Any]:
    """
    Perform a dry-run apply of a manifest to validate it.
    
    Args:
        cluster_id: Cluster identifier
        manifest_yaml: YAML manifest to dry-run
        
    Returns:
        Dry-run result dictionary
    """
    if _mcp_tool is None:
        raise RuntimeError("MCP tool not initialized. Call initialize_tools() first.")
    return await _mcp_tool.dry_run_manifest(cluster_id, manifest_yaml)


async def apply_manifest_tool(
    cluster_id: str,
    manifest_yaml: str,
) -> Dict[str, Any]:
    """
    Apply a manifest to the cluster (privileged operation).
    
    Args:
        cluster_id: Cluster identifier
        manifest_yaml: YAML manifest to apply
        
    Returns:
        Apply result dictionary
    """
    if _mcp_tool is None:
        raise RuntimeError("MCP tool not initialized. Call initialize_tools() first.")
    return await _mcp_tool.apply_manifest(cluster_id, manifest_yaml)


def log_event_tool(
    service_account_request_id: int,
    event_type: str,
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Log an audit event.
    
    Args:
        service_account_request_id: ID of the service account request
        event_type: Type of event
        payload: Optional event-specific data
        
    Returns:
        Dictionary with audit record information
    """
    if _audit_tool is None:
        raise RuntimeError("Audit tool not initialized. Call initialize_tools() first.")
    return _audit_tool.log_event(
        service_account_request_id=service_account_request_id,
        event_type=event_type,
        payload=payload,
    )

