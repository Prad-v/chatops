"""Kubernetes client wrapper."""
import os
from kubernetes import client, config
from kubernetes.client.rest import ApiException
from typing import Optional, Dict, Any, List


class K8sClient:
    """Kubernetes API client wrapper."""
    
    def __init__(self, kubeconfig_path: Optional[str] = None):
        """
        Initialize Kubernetes client.
        
        Args:
            kubeconfig_path: Path to kubeconfig file (for external clusters)
                           If None, uses in-cluster config
        """
        self.kubeconfig_path = kubeconfig_path
        self._load_config()
    
    def _load_config(self):
        """Load Kubernetes configuration."""
        if self.kubeconfig_path and os.path.exists(self.kubeconfig_path):
            # Load from kubeconfig file
            config.load_kube_config(config_file=self.kubeconfig_path)
        else:
            # Try in-cluster config
            try:
                config.load_incluster_config()
            except config.ConfigException:
                # Fallback to default kubeconfig
                try:
                    config.load_kube_config()
                except Exception as e:
                    raise Exception(f"Failed to load Kubernetes config: {str(e)}")
        
        self.core_v1 = client.CoreV1Api()
        self.apps_v1 = client.AppsV1Api()
        self.rbac_v1 = client.RbacAuthorizationV1Api()
        self.custom_objects = client.CustomObjectsApi()
    
    def list_namespaces(self) -> List[Dict[str, Any]]:
        """
        List all namespaces in the cluster.
        
        Returns:
            List of namespace dictionaries
        """
        try:
            namespaces = self.core_v1.list_namespace()
            return [
                {
                    "name": ns.metadata.name,
                    "labels": ns.metadata.labels or {},
                    "status": ns.status.phase,
                }
                for ns in namespaces.items
            ]
        except ApiException as e:
            raise Exception(f"Failed to list namespaces: {str(e)}")
    
    def list_resources(
        self,
        namespace: str,
        kind: str,
    ) -> List[Dict[str, Any]]:
        """
        List resources of a specific kind in a namespace.
        
        Args:
            namespace: Kubernetes namespace
            kind: Resource kind (pods, deployments, etc.)
            
        Returns:
            List of resource dictionaries
        """
        try:
            if kind.lower() == "pods":
                items = self.core_v1.list_namespaced_pod(namespace).items
            elif kind.lower() == "deployments":
                items = self.apps_v1.list_namespaced_deployment(namespace).items
            elif kind.lower() == "services":
                items = self.core_v1.list_namespaced_service(namespace).items
            elif kind.lower() == "configmaps":
                items = self.core_v1.list_namespaced_config_map(namespace).items
            elif kind.lower() == "secrets":
                items = self.core_v1.list_namespaced_secret(namespace).items
            elif kind.lower() == "roles":
                items = self.rbac_v1.list_namespaced_role(namespace).items
            elif kind.lower() == "rolebindings":
                items = self.rbac_v1.list_namespaced_role_binding(namespace).items
            else:
                raise ValueError(f"Unsupported resource kind: {kind}")
            
            return [
                {
                    "name": item.metadata.name,
                    "namespace": item.metadata.namespace,
                    "kind": kind,
                    "labels": item.metadata.labels or {},
                }
                for item in items
            ]
        except ApiException as e:
            raise Exception(f"Failed to list {kind} in {namespace}: {str(e)}")
    
    def dry_run_apply(
        self,
        manifest_yaml: str,
    ) -> Dict[str, Any]:
        """
        Perform a dry-run apply of a manifest.
        
        Args:
            manifest_yaml: YAML manifest to dry-run
            
        Returns:
            Dry-run result dictionary
        """
        import yaml
        from io import StringIO
        
        try:
            # Parse YAML
            manifests = list(yaml.safe_load_all(StringIO(manifest_yaml)))
            
            results = []
            for manifest in manifests:
                if not manifest:
                    continue
                
                kind = manifest.get("kind", "")
                namespace = manifest.get("metadata", {}).get("namespace", "default")
                name = manifest.get("metadata", {}).get("name", "")
                
                # Perform dry-run based on kind
                if kind == "ServiceAccount":
                    self.core_v1.create_namespaced_service_account(
                        namespace=namespace,
                        body=manifest,
                        dry_run="All",
                    )
                elif kind == "Role":
                    self.rbac_v1.create_namespaced_role(
                        namespace=namespace,
                        body=manifest,
                        dry_run="All",
                    )
                elif kind == "RoleBinding":
                    self.rbac_v1.create_namespaced_role_binding(
                        namespace=namespace,
                        body=manifest,
                        dry_run="All",
                    )
                elif kind == "ClusterRole":
                    self.rbac_v1.create_cluster_role(
                        body=manifest,
                        dry_run="All",
                    )
                elif kind == "ClusterRoleBinding":
                    self.rbac_v1.create_cluster_role_binding(
                        body=manifest,
                        dry_run="All",
                    )
                else:
                    results.append({
                        "kind": kind,
                        "name": name,
                        "status": "skipped",
                        "message": f"Unsupported kind: {kind}",
                    })
                    continue
                
                results.append({
                    "kind": kind,
                    "name": name,
                    "namespace": namespace,
                    "status": "success",
                    "message": "Dry-run successful",
                })
            
            return {
                "success": True,
                "results": results,
                "message": "Dry-run completed successfully",
            }
        except ApiException as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Dry-run failed: {str(e)}",
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error during dry-run: {str(e)}",
            }
    
    def apply_manifest(
        self,
        manifest_yaml: str,
    ) -> Dict[str, Any]:
        """
        Apply a manifest to the cluster (privileged operation).
        
        Args:
            manifest_yaml: YAML manifest to apply
            
        Returns:
            Apply result dictionary
        """
        import yaml
        from io import StringIO
        
        try:
            # Parse YAML
            manifests = list(yaml.safe_load_all(StringIO(manifest_yaml)))
            
            results = []
            for manifest in manifests:
                if not manifest:
                    continue
                
                kind = manifest.get("kind", "")
                namespace = manifest.get("metadata", {}).get("namespace", "default")
                name = manifest.get("metadata", {}).get("name", "")
                
                # Apply based on kind
                if kind == "ServiceAccount":
                    try:
                        # Try to get existing
                        self.core_v1.read_namespaced_service_account(name, namespace)
                        # Update if exists
                        result = self.core_v1.patch_namespaced_service_account(
                            name=name,
                            namespace=namespace,
                            body=manifest,
                        )
                        action = "updated"
                    except ApiException:
                        # Create if doesn't exist
                        result = self.core_v1.create_namespaced_service_account(
                            namespace=namespace,
                            body=manifest,
                        )
                        action = "created"
                elif kind == "Role":
                    try:
                        self.rbac_v1.read_namespaced_role(name, namespace)
                        result = self.rbac_v1.patch_namespaced_role(
                            name=name,
                            namespace=namespace,
                            body=manifest,
                        )
                        action = "updated"
                    except ApiException:
                        result = self.rbac_v1.create_namespaced_role(
                            namespace=namespace,
                            body=manifest,
                        )
                        action = "created"
                elif kind == "RoleBinding":
                    try:
                        self.rbac_v1.read_namespaced_role_binding(name, namespace)
                        result = self.rbac_v1.patch_namespaced_role_binding(
                            name=name,
                            namespace=namespace,
                            body=manifest,
                        )
                        action = "updated"
                    except ApiException:
                        result = self.rbac_v1.create_namespaced_role_binding(
                            namespace=namespace,
                            body=manifest,
                        )
                        action = "created"
                elif kind == "ClusterRole":
                    try:
                        self.rbac_v1.read_cluster_role(name)
                        result = self.rbac_v1.patch_cluster_role(
                            name=name,
                            body=manifest,
                        )
                        action = "updated"
                    except ApiException:
                        result = self.rbac_v1.create_cluster_role(body=manifest)
                        action = "created"
                elif kind == "ClusterRoleBinding":
                    try:
                        self.rbac_v1.read_cluster_role_binding(name)
                        result = self.rbac_v1.patch_cluster_role_binding(
                            name=name,
                            body=manifest,
                        )
                        action = "updated"
                    except ApiException:
                        result = self.rbac_v1.create_cluster_role_binding(body=manifest)
                        action = "created"
                else:
                    results.append({
                        "kind": kind,
                        "name": name,
                        "status": "skipped",
                        "message": f"Unsupported kind: {kind}",
                    })
                    continue
                
                results.append({
                    "kind": kind,
                    "name": name,
                    "namespace": namespace if namespace else "cluster",
                    "status": "success",
                    "action": action,
                    "message": f"{kind} {action} successfully",
                })
            
            return {
                "success": True,
                "results": results,
                "message": "Manifests applied successfully",
            }
        except ApiException as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Apply failed: {str(e)}",
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error during apply: {str(e)}",
            }

