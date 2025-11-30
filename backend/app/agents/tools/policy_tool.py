"""Policy enforcement tool for ADK agents."""
from typing import Dict, List, Any, Optional, Tuple
from sqlalchemy.orm import Session
from app.services.policy_service import PolicyService


class PolicyTool:
    """Tool for enforcing policy rules and least-privilege validation."""
    
    def __init__(self, db: Session):
        """Initialize policy tool with database session."""
        self.policy_service = PolicyService(db)
    
    def check_policies(
        self,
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
            Dictionary with:
            - final_permissions: Adjusted permissions (None if blocked)
            - warnings: List of warning messages
            - is_blocked: Whether request is blocked
            - is_valid: Whether permissions follow least-privilege
        """
        return self.policy_service.enforce_policies(
            requested_permissions=requested_permissions,
            environment=environment,
            namespace=namespace,
        )
    
    def validate_least_privilege(
        self,
        permissions: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Validate that permissions follow least-privilege principles.
        
        Args:
            permissions: List of permission rules to validate
            
        Returns:
            Dictionary with:
            - is_valid: Whether permissions are valid
            - warnings: List of warning messages
        """
        is_valid, warnings = self.policy_service.validate_least_privilege(permissions)
        return {
            "is_valid": is_valid,
            "warnings": warnings,
        }

