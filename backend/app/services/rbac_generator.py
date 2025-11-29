"""RBAC and ServiceAccount YAML generation logic."""
import yaml
from typing import Dict, List, Any, Optional


class RBACGenerator:
    """Generate Kubernetes RBAC manifests."""
    
    @staticmethod
    def generate_service_account(
        name: str,
        namespace: str,
        owner: Optional[str] = None,
        environment: Optional[str] = None,
    ) -> str:
        """
        Generate ServiceAccount YAML.
        
        Args:
            name: Service account name
            namespace: Kubernetes namespace
            owner: Owner/team label
            environment: Environment label
            
        Returns:
            ServiceAccount YAML as string
        """
        metadata = {
            "name": name,
            "namespace": namespace,
        }
        
        labels = {}
        if owner:
            labels["owner"] = owner
        if environment:
            labels["environment"] = environment
        
        if labels:
            metadata["labels"] = labels
        
        sa = {
            "apiVersion": "v1",
            "kind": "ServiceAccount",
            "metadata": metadata,
        }
        
        return yaml.dump(sa, default_flow_style=False, sort_keys=False)
    
    @staticmethod
    def generate_role(
        name: str,
        namespace: str,
        rules: List[Dict[str, Any]],
    ) -> str:
        """
        Generate Role YAML.
        
        Args:
            name: Role name
            namespace: Kubernetes namespace
            rules: List of RBAC rules (apiGroups, resources, verbs)
            
        Returns:
            Role YAML as string
        """
        role = {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "Role",
            "metadata": {
                "name": name,
                "namespace": namespace,
            },
            "rules": rules,
        }
        
        return yaml.dump(role, default_flow_style=False, sort_keys=False)
    
    @staticmethod
    def generate_cluster_role(
        name: str,
        rules: List[Dict[str, Any]],
    ) -> str:
        """
        Generate ClusterRole YAML.
        
        Args:
            name: ClusterRole name
            rules: List of RBAC rules
            
        Returns:
            ClusterRole YAML as string
        """
        cluster_role = {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "ClusterRole",
            "metadata": {
                "name": name,
            },
            "rules": rules,
        }
        
        return yaml.dump(cluster_role, default_flow_style=False, sort_keys=False)
    
    @staticmethod
    def generate_role_binding(
        name: str,
        namespace: str,
        role_name: str,
        service_account_name: str,
        service_account_namespace: Optional[str] = None,
    ) -> str:
        """
        Generate RoleBinding YAML.
        
        Args:
            name: RoleBinding name
            namespace: Kubernetes namespace
            role_name: Name of the Role to bind
            service_account_name: Service account name
            service_account_namespace: Service account namespace (defaults to binding namespace)
            
        Returns:
            RoleBinding YAML as string
        """
        if service_account_namespace is None:
            service_account_namespace = namespace
        
        role_binding = {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "RoleBinding",
            "metadata": {
                "name": name,
                "namespace": namespace,
            },
            "subjects": [
                {
                    "kind": "ServiceAccount",
                    "name": service_account_name,
                    "namespace": service_account_namespace,
                }
            ],
            "roleRef": {
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "Role",
                "name": role_name,
            },
        }
        
        return yaml.dump(role_binding, default_flow_style=False, sort_keys=False)
    
    @staticmethod
    def generate_cluster_role_binding(
        name: str,
        cluster_role_name: str,
        service_account_name: str,
        service_account_namespace: str,
    ) -> str:
        """
        Generate ClusterRoleBinding YAML.
        
        Args:
            name: ClusterRoleBinding name
            cluster_role_name: Name of the ClusterRole to bind
            service_account_name: Service account name
            service_account_namespace: Service account namespace
            
        Returns:
            ClusterRoleBinding YAML as string
        """
        cluster_role_binding = {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "ClusterRoleBinding",
            "metadata": {
                "name": name,
            },
            "subjects": [
                {
                    "kind": "ServiceAccount",
                    "name": service_account_name,
                    "namespace": service_account_namespace,
                }
            ],
            "roleRef": {
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "ClusterRole",
                "name": cluster_role_name,
            },
        }
        
        return yaml.dump(cluster_role_binding, default_flow_style=False, sort_keys=False)
    
    @staticmethod
    def generate_all_manifests(
        service_account_name: str,
        namespace: str,
        permissions: List[Dict[str, Any]],
        is_cluster_scoped: bool = False,
        owner: Optional[str] = None,
        environment: Optional[str] = None,
    ) -> Dict[str, str]:
        """
        Generate all manifests for a service account request.
        
        Args:
            service_account_name: Service account name
            namespace: Kubernetes namespace
            permissions: List of permission rules (apiGroups, resources, verbs)
            is_cluster_scoped: Whether to use ClusterRole/ClusterRoleBinding
            owner: Owner/team label
            environment: Environment label
            
        Returns:
            Dictionary with manifest YAML strings
        """
        # Generate ServiceAccount
        sa_yaml = RBACGenerator.generate_service_account(
            service_account_name, namespace, owner, environment
        )
        
        # Generate Role or ClusterRole
        role_name = f"{service_account_name}-role"
        if is_cluster_scoped:
            role_yaml = None
            cluster_role_yaml = RBACGenerator.generate_cluster_role(role_name, permissions)
        else:
            role_yaml = RBACGenerator.generate_role(role_name, namespace, permissions)
            cluster_role_yaml = None
        
        # Generate RoleBinding or ClusterRoleBinding
        binding_name = f"{service_account_name}-binding"
        if is_cluster_scoped:
            rolebinding_yaml = None
            cluster_rolebinding_yaml = RBACGenerator.generate_cluster_role_binding(
                binding_name, role_name, service_account_name, namespace
            )
        else:
            rolebinding_yaml = RBACGenerator.generate_role_binding(
                binding_name, namespace, role_name, service_account_name
            )
            cluster_rolebinding_yaml = None
        
        return {
            "sa_yaml": sa_yaml,
            "role_yaml": role_yaml,
            "rolebinding_yaml": rolebinding_yaml,
            "clusterrole_yaml": cluster_role_yaml,
            "clusterrolebinding_yaml": cluster_rolebinding_yaml,
        }

