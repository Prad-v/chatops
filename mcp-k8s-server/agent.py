"""MCP A2A Agent for Kubernetes operations."""
import os
from google.adk.agents.llm_agent import Agent
from k8s_client import K8sClient
from mcp_tools import MCPTools


def create_mcp_agent() -> Agent:
    """
    Create the MCP A2A agent for Kubernetes operations.
    
    Returns:
        ADK Agent instance configured for MCP/Kubernetes operations
    """
    # Initialize Kubernetes client
    kubeconfig_path = os.getenv("KUBECONFIG_PATH")
    k8s_client = K8sClient(kubeconfig_path=kubeconfig_path)
    mcp_tools = MCPTools(k8s_client)
    
    # Create tool functions for ADK
    def list_namespaces_tool(cluster_id: str) -> dict:
        """List namespaces in a Kubernetes cluster."""
        return mcp_tools.list_namespaces(cluster_id)
    
    def list_resources_tool(cluster_id: str, namespace: str, kind: str) -> dict:
        """List resources of a specific kind in a namespace."""
        return mcp_tools.list_resources(cluster_id, namespace, kind)
    
    def dry_run_manifest_tool(cluster_id: str, manifest_yaml: str) -> dict:
        """Perform a dry-run apply of a manifest."""
        return mcp_tools.dry_run_manifest(cluster_id, manifest_yaml)
    
    def apply_manifest_tool(cluster_id: str, manifest_yaml: str) -> dict:
        """Apply a manifest to the cluster (privileged operation)."""
        return mcp_tools.apply_manifest(cluster_id, manifest_yaml)
    
    # Get model from environment (default to gemini if not set)
    model = os.getenv("ADK_MODEL", "gemini-2.0-flash")
    
    agent = Agent(
        model=model,
        name="mcp_agent",
        description="An agent specialized in Kubernetes cluster operations via MCP. Provides tools for listing namespaces, listing resources, performing dry-run manifest validation, and applying manifests to Kubernetes clusters.",
        instruction="""You are a Kubernetes operations specialist agent.

Your responsibilities:
- List namespaces in clusters using list_namespaces_tool
- List resources (pods, deployments, services, etc.) using list_resources_tool
- Validate manifests using dry_run_manifest_tool before applying
- Apply manifests to clusters using apply_manifest_tool (privileged operation)

Always validate manifests with dry_run before applying them.
Be cautious with apply operations as they modify the cluster state.
Report clear success/error messages for all operations.""",
        tools=[
            list_namespaces_tool,
            list_resources_tool,
            dry_run_manifest_tool,
            apply_manifest_tool,
        ],
    )
    
    return agent

