"""MCP client for communicating with MCP K8s server."""
import httpx
from typing import Dict, Any, Optional, List
from app.config import settings


class K8sMCPClient:
    """Client for MCP K8s server."""
    
    def __init__(self):
        """Initialize MCP client with server URL."""
        self.base_url = settings.k8s_mcp_server_url
        self.timeout = 30.0
    
    async def list_namespaces(self, cluster_id: str) -> List[Dict[str, Any]]:
        """
        List namespaces in a cluster.
        
        Args:
            cluster_id: Cluster identifier
            
        Returns:
            List of namespace dictionaries
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/mcp/tools/list_namespaces",
                json={"cluster_id": cluster_id},
            )
            response.raise_for_status()
            return response.json().get("namespaces", [])
    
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
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/mcp/tools/list_resources",
                json={
                    "cluster_id": cluster_id,
                    "namespace": namespace,
                    "kind": kind,
                },
            )
            response.raise_for_status()
            return response.json().get("resources", [])
    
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
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/mcp/tools/dry_run_manifest",
                json={
                    "cluster_id": cluster_id,
                    "manifest_yaml": manifest_yaml,
                },
            )
            response.raise_for_status()
            return response.json()
    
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
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/mcp/tools/apply_manifest",
                json={
                    "cluster_id": cluster_id,
                    "manifest_yaml": manifest_yaml,
                },
            )
            response.raise_for_status()
            return response.json()
    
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
        try:
            namespaces = await self.list_namespaces(cluster_id)
            return any(ns.get("name") == namespace for ns in namespaces)
        except Exception:
            return False

