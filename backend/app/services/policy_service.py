"""Policy enforcement service for least-privilege validation."""
from typing import Dict, List, Any, Optional, Tuple
from sqlalchemy.orm import Session
from app.models.policy_rule import PolicyRule


class PolicyService:
    """Service for enforcing policy rules."""
    
    def __init__(self, db: Session):
        """Initialize policy service with database session."""
        self.db = db
    
    def check_permissions(
        self,
        requested_permissions: List[Dict[str, Any]],
        environment: str,
        namespace: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], List[str], bool]:
        """
        Check requested permissions against policy rules.
        
        Args:
            requested_permissions: List of permission rules
            environment: Environment (dev, stage, prod)
            namespace: Optional namespace for namespace-scoped policies
            
        Returns:
            Tuple of (adjusted_permissions, warnings, is_blocked)
        """
        adjusted_permissions = requested_permissions.copy()
        warnings = []
        is_blocked = False
        
        # Get applicable policy rules
        policies = self.db.query(PolicyRule).filter(
            PolicyRule.enforcement_mode.in_(["warn", "block"])
        ).all()
        
        for policy in policies:
            # Check environment restrictions
            if policy.env_restrictions:
                env_restrictions = policy.env_restrictions.get(environment, {})
                
                # Check for blocked delete operations in prod
                if env_restrictions.get("block_delete", False) and environment == "prod":
                    for perm in adjusted_permissions:
                        if "delete" in perm.get("verbs", []):
                            if policy.enforcement_mode == "block":
                                is_blocked = True
                                warnings.append(
                                    f"Policy '{policy.name}': Delete operations are blocked in production"
                                )
                            else:
                                warnings.append(
                                    f"Policy '{policy.name}': Delete operations are not recommended in production"
                                )
                                # Remove delete verbs
                                perm["verbs"] = [v for v in perm.get("verbs", []) if v != "delete"]
            
            # Check sensitive resources
            if policy.sensitive_resources:
                sensitive_resources = policy.sensitive_resources
                for perm in adjusted_permissions:
                    resources = perm.get("resources", [])
                    if any(r in sensitive_resources for r in resources):
                        resource_list = [r for r in resources if r in sensitive_resources]
                        if policy.enforcement_mode == "block":
                            is_blocked = True
                            warnings.append(
                                f"Policy '{policy.name}': Access to sensitive resources {resource_list} is blocked"
                            )
                        else:
                            warnings.append(
                                f"Policy '{policy.name}': Access to sensitive resources {resource_list} requires justification"
                            )
        
        return adjusted_permissions, warnings, is_blocked
    
    def validate_least_privilege(
        self,
        permissions: List[Dict[str, Any]],
    ) -> Tuple[bool, List[str]]:
        """
        Validate that permissions follow least-privilege principles.
        
        Args:
            permissions: List of permission rules
            
        Returns:
            Tuple of (is_valid, warnings)
        """
        warnings = []
        
        for perm in permissions:
            # Check for wildcards
            if "*" in perm.get("resources", []):
                warnings.append("Wildcard resources (*) violate least-privilege principle")
            
            if "*" in perm.get("verbs", []):
                warnings.append("Wildcard verbs (*) violate least-privilege principle")
            
            # Check for dangerous verbs
            dangerous_verbs = ["delete", "deletecollection", "impersonate", "escalate", "bind"]
            found_dangerous = [v for v in perm.get("verbs", []) if v in dangerous_verbs]
            if found_dangerous:
                warnings.append(
                    f"Dangerous verbs detected: {found_dangerous}. Ensure these are necessary."
                )
            
            # Check for sensitive resources
            sensitive_resources = ["secrets", "roles", "clusterroles", "rolebindings", "clusterrolebindings"]
            found_sensitive = [r for r in perm.get("resources", []) if r in sensitive_resources]
            if found_sensitive:
                warnings.append(
                    f"Sensitive resources detected: {found_sensitive}. Ensure access is justified."
                )
        
        return len(warnings) == 0, warnings
    
    def enforce_policies(
        self,
        requested_permissions: List[Dict[str, Any]],
        environment: str,
        namespace: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Enforce all policies and return adjusted permissions with warnings.
        
        Args:
            requested_permissions: Original requested permissions
            environment: Environment (dev, stage, prod)
            namespace: Optional namespace
            
        Returns:
            Dictionary with final_permissions, warnings, and is_blocked
        """
        # Check against policy rules
        adjusted_perms, policy_warnings, is_blocked = self.check_permissions(
            requested_permissions, environment, namespace
        )
        
        # Validate least privilege
        is_valid, privilege_warnings = self.validate_least_privilege(adjusted_perms)
        
        all_warnings = policy_warnings + privilege_warnings
        
        return {
            "final_permissions": adjusted_perms if not is_blocked else None,
            "warnings": all_warnings,
            "is_blocked": is_blocked,
            "is_valid": is_valid,
        }

