"""RBAC generation tool for ADK agents."""
from typing import Dict, List, Any, Optional
from app.services.rbac_generator import RBACGenerator


class RBACTool:
    """Tool for generating Kubernetes RBAC manifests."""
    
    def __init__(self):
        """Initialize RBAC tool."""
        self.generator = RBACGenerator()
    
    def generate_manifests(
        self,
        service_account_name: str,
        namespace: str,
        permissions: List[Dict[str, Any]],
        is_cluster_scoped: bool = False,
        owner: Optional[str] = None,
        environment: Optional[str] = None,
    ) -> Dict[str, str]:
        """
        Generate all Kubernetes RBAC manifests.
        
        Args:
            service_account_name: Name of the service account
            namespace: Kubernetes namespace
            permissions: List of permission rules with apiGroup, resources, verbs
            is_cluster_scoped: Whether to use ClusterRole/ClusterRoleBinding
            owner: Optional owner/team label
            environment: Optional environment label
            
        Returns:
            Dictionary with manifest YAML strings:
            - sa_yaml: ServiceAccount YAML
            - role_yaml: Role YAML (if namespace-scoped)
            - rolebinding_yaml: RoleBinding YAML (if namespace-scoped)
            - clusterrole_yaml: ClusterRole YAML (if cluster-scoped)
            - clusterrolebinding_yaml: ClusterRoleBinding YAML (if cluster-scoped)
        """
        return self.generator.generate_all_manifests(
            service_account_name=service_account_name,
            namespace=namespace,
            permissions=permissions,
            is_cluster_scoped=is_cluster_scoped,
            owner=owner,
            environment=environment,
        )
    
    def validate_yaml(self, yaml_content: str) -> Dict[str, Any]:
        """
        Validate YAML syntax.
        
        Args:
            yaml_content: YAML string to validate
            
        Returns:
            Dictionary with validation result:
            - valid: bool indicating if YAML is valid
            - error: Optional error message if invalid
        """
        import yaml
        try:
            yaml.safe_load(yaml_content)
            return {"valid": True, "error": None}
        except yaml.YAMLError as e:
            return {"valid": False, "error": str(e)}

