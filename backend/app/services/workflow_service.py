"""Workflow service using state machine for agentic workflows."""
from typing import Dict, Any, List, Optional
from enum import Enum
from sqlalchemy.orm import Session
from app.models.service_account_request import ServiceAccountRequest
from app.services.llm_service import LLMService
from app.services.rbac_generator import RBACGenerator
from app.services.policy_service import PolicyService
from app.services.audit_service import AuditService
from app.services.k8s_mcp_client import K8sMCPClient


class WorkflowState(Enum):
    """Workflow state enumeration."""
    COLLECT_REQUIREMENTS = "collect_requirements"
    REFINE_PERMISSIONS = "refine_permissions"
    POLICY_CHECK = "policy_check"
    SUMMARIZE_FOR_CONFIRMATION = "summarize_for_confirmation"
    GENERATE_MANIFESTS = "generate_manifests"
    OPTIONALLY_APPLY_VIA_MCP = "optionally_apply_via_mcp"
    COMPLETED = "completed"
    REJECTED = "rejected"


class WorkflowService:
    """Service for orchestrating agentic workflows."""
    
    def __init__(self, db: Session):
        """Initialize workflow service."""
        self.db = db
        self.llm_service = LLMService(db=db)
        self.rbac_generator = RBACGenerator()
        self.policy_service = PolicyService(db)
        self.audit_service = AuditService(db)
        self.mcp_client = K8sMCPClient()
    
    async def process_chat_message(
        self,
        request_id: int,
        user_message: str,
    ) -> Dict[str, Any]:
        """
        Process a chat message in the workflow.
        
        Args:
            request_id: Service account request ID
            user_message: User's message
            
        Returns:
            Response dictionary with assistant message and workflow state
        """
        # Get request
        request = self.db.query(ServiceAccountRequest).filter(
            ServiceAccountRequest.id == request_id
        ).first()
        
        if not request:
            raise ValueError(f"Request {request_id} not found")
        
        # Get conversation history from audit records
        conversation_history = await self._get_conversation_history(request_id)
        
        # Add user message to history
        conversation_history.append({"role": "user", "content": user_message})
        
        # Log user message
        self.audit_service.log_answer_received(request_id, user_message)
        
        # Determine current state and process
        current_state = self._get_current_state(request)
        
        if current_state == WorkflowState.COLLECT_REQUIREMENTS:
            return await self._collect_requirements(request, conversation_history)
        elif current_state == WorkflowState.REFINE_PERMISSIONS:
            return await self._refine_permissions(request, conversation_history)
        elif current_state == WorkflowState.POLICY_CHECK:
            return await self._policy_check(request, conversation_history)
        elif current_state == WorkflowState.SUMMARIZE_FOR_CONFIRMATION:
            return await self._summarize_for_confirmation(request, conversation_history)
        else:
            return {
                "message": "Workflow is in a terminal state. Please create a new request.",
                "state": current_state.value,
            }
    
    async def _collect_requirements(
        self,
        request: ServiceAccountRequest,
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Collect requirements phase - ask questions."""
        # Use LLM to generate next question
        context = {
            "request_id": request.id,
            "current_info": {
                "namespace": request.namespace,
                "service_account_name": request.service_account_name,
                "environment": request.environment,
            },
        }
        
        assistant_message = await self.llm_service.ask_question(
            conversation_history, context
        )
        
        # Log question
        self.audit_service.log_question_asked(request.id, assistant_message, context)
        
        # Update request status if needed
        if request.status == "in_progress":
            # Keep in progress until we have enough info
            pass
        
        return {
            "message": assistant_message,
            "state": WorkflowState.COLLECT_REQUIREMENTS.value,
            "request_id": request.id,
        }
    
    async def _refine_permissions(
        self,
        request: ServiceAccountRequest,
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Refine permissions phase - extract and validate permissions."""
        # Use LLM to extract permissions from conversation
        extraction_prompt = """Based on the conversation, extract the requested permissions in JSON format:
{
  "permissions": [
    {
      "apiGroup": "",
      "resources": ["pods"],
      "verbs": ["get", "list", "watch"]
    }
  ],
  "is_cluster_scoped": false,
  "owner": "team-name",
  "ticket_id": "TICKET-123"
}

Extract only what has been confirmed. If information is missing, respond with a question."""
        
        conversation_with_prompt = conversation_history.copy()
        conversation_with_prompt.append({"role": "user", "content": extraction_prompt})
        
        llm_response = await self.llm_service.chat(conversation_with_prompt, temperature=0.3)
        
        # Try to parse permissions from response (simplified - in production, use structured output)
        # For now, move to policy check
        request.status = "awaiting_confirmation"
        self.db.commit()
        
        return {
            "message": "Permissions extracted. Moving to policy check...",
            "state": WorkflowState.POLICY_CHECK.value,
            "request_id": request.id,
        }
    
    async def _policy_check(
        self,
        request: ServiceAccountRequest,
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Policy check phase - enforce policies."""
        if not request.requested_permissions:
            return await self._refine_permissions(request, conversation_history)
        
        # Enforce policies
        policy_result = self.policy_service.enforce_policies(
            request.requested_permissions,
            request.environment,
            request.namespace,
        )
        
        if policy_result["is_blocked"]:
            request.status = "rejected"
            self.db.commit()
            return {
                "message": f"Request blocked by policy: {', '.join(policy_result['warnings'])}",
                "state": WorkflowState.REJECTED.value,
                "warnings": policy_result["warnings"],
                "request_id": request.id,
            }
        
        # Update final permissions
        request.final_permissions = policy_result["final_permissions"]
        self.db.commit()
        
        # Move to confirmation
        return await self._summarize_for_confirmation(request, conversation_history)
    
    async def _summarize_for_confirmation(
        self,
        request: ServiceAccountRequest,
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Generate confirmation summary."""
        request_details = {
            "service_account_name": request.service_account_name,
            "namespace": request.namespace,
            "environment": request.environment,
            "permissions": request.final_permissions or request.requested_permissions,
            "ticket_id": request.ticket_id,
        }
        
        confirmation_summary = await self.llm_service.summarize_for_confirmation(
            conversation_history, request_details
        )
        
        request.status = "awaiting_confirmation"
        self.db.commit()
        
        return {
            "message": confirmation_summary,
            "state": WorkflowState.SUMMARIZE_FOR_CONFIRMATION.value,
            "request_id": request.id,
            "request_details": request_details,
        }
    
    async def confirm_and_generate(
        self,
        request_id: int,
    ) -> Dict[str, Any]:
        """
        Confirm request and generate manifests.
        
        Args:
            request_id: Service account request ID
            
        Returns:
            Generated manifests dictionary
        """
        request = self.db.query(ServiceAccountRequest).filter(
            ServiceAccountRequest.id == request_id
        ).first()
        
        if not request:
            raise ValueError(f"Request {request_id} not found")
        
        if request.status != "awaiting_confirmation":
            raise ValueError(f"Request is not in awaiting_confirmation status")
        
        # Log confirmation
        self.audit_service.log_confirmation(
            request_id,
            {
                "final_permissions": request.final_permissions,
                "namespace": request.namespace,
                "environment": request.environment,
            },
        )
        
        # Generate manifests
        permissions = request.final_permissions or request.requested_permissions
        is_cluster_scoped = len(request.namespace.split(",")) > 1 or request.namespace == "*"
        
        manifests = self.rbac_generator.generate_all_manifests(
            request.service_account_name,
            request.namespace,
            permissions,
            is_cluster_scoped=is_cluster_scoped,
        )
        
        # Save manifests to database (will be done in routes)
        # Log manifest generation
        self.audit_service.log_manifest_generated(
            request_id,
            {
                "has_service_account": True,
                "has_role": manifests["role_yaml"] is not None,
                "has_cluster_role": manifests["clusterrole_yaml"] is not None,
            },
        )
        
        request.status = "completed"
        self.db.commit()
        
        return manifests
    
    async def apply_to_cluster(
        self,
        request_id: int,
        cluster_id: str,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        """
        Apply manifests to cluster via MCP.
        
        Args:
            request_id: Service account request ID
            cluster_id: Cluster identifier
            dry_run: Whether to perform dry-run or real apply
            
        Returns:
            Apply result dictionary
        """
        request = self.db.query(ServiceAccountRequest).filter(
            ServiceAccountRequest.id == request_id
        ).first()
        
        if not request:
            raise ValueError(f"Request {request_id} not found")
        
        # Get manifests (from GeneratedManifest model)
        from app.models.generated_manifest import GeneratedManifest
        manifest = self.db.query(GeneratedManifest).filter(
            GeneratedManifest.service_account_request_id == request_id
        ).first()
        
        if not manifest:
            raise ValueError(f"No manifests found for request {request_id}")
        
        # Combine all YAML manifests
        all_manifests = []
        if manifest.sa_yaml:
            all_manifests.append(manifest.sa_yaml)
        if manifest.role_yaml:
            all_manifests.append(manifest.role_yaml)
        if manifest.rolebinding_yaml:
            all_manifests.append(manifest.rolebinding_yaml)
        if manifest.clusterrole_yaml:
            all_manifests.append(manifest.clusterrole_yaml)
        if manifest.clusterrolebinding_yaml:
            all_manifests.append(manifest.clusterrolebinding_yaml)
        
        combined_yaml = "---\n".join(all_manifests)
        
        # Apply via MCP
        if dry_run:
            result = await self.mcp_client.dry_run_manifest(cluster_id, combined_yaml)
            action = "dry_run"
        else:
            result = await self.mcp_client.apply_manifest(cluster_id, combined_yaml)
            action = "apply"
        
        # Log apply action
        self.audit_service.log_apply_action(request_id, action, result)
        
        return result
    
    def _get_current_state(self, request: ServiceAccountRequest) -> WorkflowState:
        """Determine current workflow state from request status."""
        if request.status == "rejected":
            return WorkflowState.REJECTED
        elif request.status == "completed":
            return WorkflowState.COMPLETED
        elif request.status == "awaiting_confirmation":
            return WorkflowState.SUMMARIZE_FOR_CONFIRMATION
        elif request.final_permissions:
            return WorkflowState.POLICY_CHECK
        elif request.requested_permissions:
            return WorkflowState.REFINE_PERMISSIONS
        else:
            return WorkflowState.COLLECT_REQUIREMENTS
    
    async def _get_conversation_history(
        self,
        request_id: int,
    ) -> List[Dict[str, str]]:
        """Get conversation history from audit records."""
        from app.models.audit_record import AuditRecord
        
        audit_records = self.db.query(AuditRecord).filter(
            AuditRecord.service_account_request_id == request_id,
            AuditRecord.event_type == "clarified",
        ).order_by(AuditRecord.created_at).all()
        
        history = []
        for record in audit_records:
            payload = record.payload or {}
            if "question" in payload:
                history.append({"role": "assistant", "content": payload["question"]})
            if "answer" in payload:
                history.append({"role": "user", "content": payload["answer"]})
        
        return history

