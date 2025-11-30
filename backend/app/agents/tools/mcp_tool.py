"""MCP Kubernetes tool for ADK agents."""
from typing import Dict, List, Any
from app.services.k8s_mcp_client import K8sMCPClient


class MCPTool:
    """Tool for interacting with Kubernetes via MCP server."""
    
    def __init__(self):
        """Initialize MCP tool."""
        self.mcp_client = K8sMCPClient()
    
    async def list_namespaces(self, cluster_id: str) -> List[Dict[str, Any]]:
        """
        List namespaces in a cluster.
        
        Args:
            cluster_id: Cluster identifier
            
        Returns:
            List of namespace dictionaries
        """
        return await self.mcp_client.list_namespaces(cluster_id)
    
    async def list_resources(
        self,
        cluster_id: str,
        namespace: str,
        kind: str,
    ) -> List[Dict[str, Any]]:
        """
        List resources of a specific kind in a namespace.
        
        Args:
            cluster_id: Cluster identifier
            namespace: Kubernetes namespace
            kind: Resource kind (e.g., "pods", "deployments")
            
        Returns:
            List of resource dictionaries
        """
        return await self.mcp_client.list_resources(cluster_id, namespace, kind)
    
    async def dry_run_manifest(
        self,
        cluster_id: str,
        manifest_yaml: str,
    ) -> Dict[str, Any]:
        """
        Perform a dry-run apply of a manifest.
        
        Args:
            cluster_id: Cluster identifier
            manifest_yaml: YAML manifest to dry-run
            
        Returns:
            Dry-run result dictionary
        """
        return await self.mcp_client.dry_run_manifest(cluster_id, manifest_yaml)
    
    async def apply_manifest(
        self,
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
        return await self.mcp_client.apply_manifest(cluster_id, manifest_yaml)
    
    async def validate_namespace(
        self,
        cluster_id: str,
        namespace: str,
    ) -> bool:
        """
        Validate that a namespace exists in the cluster.
        
        Args:
            cluster_id: Cluster identifier
            namespace: Namespace to validate
            
        Returns:
            True if namespace exists, False otherwise
        """
        return await self.mcp_client.validate_namespace(cluster_id, namespace)

