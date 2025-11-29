"""MCP tool definitions for Kubernetes operations."""
from typing import Dict, Any, List
from k8s_client import K8sClient


class MCPTools:
    """MCP tools for Kubernetes operations."""
    
    def __init__(self, k8s_client: K8sClient):
        """Initialize MCP tools with Kubernetes client."""
        self.k8s_client = k8s_client
    
    def list_namespaces(self, cluster_id: str) -> Dict[str, Any]:
        """
        List namespaces in a cluster.
        
        Args:
            cluster_id: Cluster identifier (for future multi-cluster support)
            
        Returns:
            Dictionary with namespaces list
        """
        try:
            namespaces = self.k8s_client.list_namespaces()
            return {
                "success": True,
                "namespaces": namespaces,
                "cluster_id": cluster_id,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "cluster_id": cluster_id,
            }
    
    def list_resources(
        self,
        cluster_id: str,
        namespace: str,
        kind: str,
    ) -> Dict[str, Any]:
        """
        List resources of a specific kind in a namespace.
        
        Args:
            cluster_id: Cluster identifier
            namespace: Kubernetes namespace
            kind: Resource kind (pods, deployments, etc.)
            
        Returns:
            Dictionary with resources list
        """
        try:
            resources = self.k8s_client.list_resources(namespace, kind)
            return {
                "success": True,
                "resources": resources,
                "cluster_id": cluster_id,
                "namespace": namespace,
                "kind": kind,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "cluster_id": cluster_id,
                "namespace": namespace,
                "kind": kind,
            }
    
    def dry_run_manifest(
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
        result = self.k8s_client.dry_run_apply(manifest_yaml)
        result["cluster_id"] = cluster_id
        return result
    
    def apply_manifest(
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
        result = self.k8s_client.apply_manifest(manifest_yaml)
        result["cluster_id"] = cluster_id
        return result

