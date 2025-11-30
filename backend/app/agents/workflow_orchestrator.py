"""Workflow orchestrator for coordinating multi-agent system."""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.service_account_request import ServiceAccountRequest
from app.agents.conversation_agent import ConversationAgent
from app.agents.rbac_agent import RBACAgent
from app.agents.policy_agent import PolicyAgent
from app.agents.tools.mcp_tool import MCPTool


class WorkflowOrchestrator:
    """Orchestrates multi-agent workflow for service account requests."""
    
    def __init__(self, db: Session):
        """Initialize workflow orchestrator."""
        self.db = db
        self.conversation_agent = ConversationAgent(db)
        self.rbac_agent = RBACAgent(db)
        self.policy_agent = PolicyAgent(db)
        self.mcp_tool = MCPTool()
    
    async def process_chat_message(
        self,
        request_id: int,
        user_message: str,
    ) -> Dict[str, Any]:
        """
        Process a chat message through the multi-agent workflow.
        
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
        
        # Get conversation history
        conversation_history = await self._get_conversation_history(request_id)
        
        # Add user message to history
        conversation_history.append({"role": "user", "content": user_message})
        
        # Log user message
        from app.services.audit_service import AuditService
        audit_service = AuditService(self.db)
        audit_service.log_answer_received(request_id, user_message)
        
        # Determine current state and route to appropriate agent
        current_state = self._get_current_state(request)
        
        if current_state == "collect_requirements":
            return await self._collect_requirements(request, conversation_history)
        elif current_state == "refine_permissions":
            return await self._refine_permissions(request, conversation_history)
        elif current_state == "policy_check":
            return await self._policy_check(request, conversation_history)
        elif current_state == "summarize_for_confirmation":
            return await self._summarize_for_confirmation(request, conversation_history)
        else:
            return {
                "message": "Workflow is in a terminal state. Please create a new request.",
                "state": current_state,
            }
    
    async def _collect_requirements(
        self,
        request: ServiceAccountRequest,
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Collect requirements phase - use Conversation Agent."""
        context = {
            "request_id": request.id,
            "current_info": {
                "namespace": request.namespace,
                "service_account_name": request.service_account_name,
                "environment": request.environment,
            },
        }
        
        question = await self.conversation_agent.ask_question(
            request_id=request.id,
            conversation_history=conversation_history,
            context=context,
        )
        
        return {
            "message": question,
            "state": "collect_requirements",
            "request_id": request.id,
        }
    
    async def _refine_permissions(
        self,
        request: ServiceAccountRequest,
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Refine permissions phase - use Conversation Agent to extract."""
        extracted = await self.conversation_agent.extract_permissions(
            request_id=request.id,
            conversation_history=conversation_history,
        )
        
        if extracted.get("needs_more_info"):
            # Still need more information, ask follow-up
            return await self._collect_requirements(request, conversation_history)
        
        # Store extracted permissions
        request.requested_permissions = extracted.get("permissions", [])
        self.db.commit()
        
        # Move to policy check
        return await self._policy_check(request, conversation_history)
    
    async def _policy_check(
        self,
        request: ServiceAccountRequest,
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Policy check phase - use Policy Agent."""
        if not request.requested_permissions:
            return await self._refine_permissions(request, conversation_history)
        
        # Use Policy Agent to enforce policies (now async with ADK)
        policy_result = await self.policy_agent.enforce_policies(
            request_id=request.id,
            requested_permissions=request.requested_permissions,
            environment=request.environment,
            namespace=request.namespace,
        )
        
        if policy_result.get("is_blocked"):
            request.status = "rejected"
            self.db.commit()
            return {
                "message": f"Request blocked by policy: {', '.join(policy_result.get('warnings', []))}",
                "state": "rejected",
                "warnings": policy_result.get("warnings", []),
                "request_id": request.id,
            }
        
        # Update final permissions
        request.final_permissions = policy_result.get("final_permissions")
        self.db.commit()
        
        # Move to confirmation
        return await self._summarize_for_confirmation(request, conversation_history)
    
    async def _summarize_for_confirmation(
        self,
        request: ServiceAccountRequest,
        conversation_history: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """Generate confirmation summary - use Conversation Agent."""
        request_details = {
            "service_account_name": request.service_account_name,
            "namespace": request.namespace,
            "environment": request.environment,
            "permissions": request.final_permissions or request.requested_permissions,
            "ticket_id": request.ticket_id,
        }
        
        summary = await self.conversation_agent.summarize_for_confirmation(
            request_id=request.id,
            conversation_history=conversation_history,
            request_details=request_details,
        )
        
        request.status = "awaiting_confirmation"
        self.db.commit()
        
        return {
            "message": summary,
            "state": "summarize_for_confirmation",
            "request_id": request.id,
            "request_details": request_details,
        }
    
    async def confirm_and_generate(
        self,
        request_id: int,
    ) -> Dict[str, Any]:
        """
        Confirm request and generate manifests using RBAC Agent.
        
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
        from app.services.audit_service import AuditService
        audit_service = AuditService(self.db)
        audit_service.log_confirmation(
            request_id,
            {
                "final_permissions": request.final_permissions,
                "namespace": request.namespace,
                "environment": request.environment,
            },
        )
        
        # Generate manifests using RBAC Agent (now async with ADK)
        permissions = request.final_permissions or request.requested_permissions
        is_cluster_scoped = len(request.namespace.split(",")) > 1 or request.namespace == "*"
        
        manifests = await self.rbac_agent.generate_manifests(
            request_id=request.id,
            service_account_name=request.service_account_name,
            namespace=request.namespace,
            permissions=permissions,
            is_cluster_scoped=is_cluster_scoped,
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
        Apply manifests to cluster via MCP tool.
        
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
        
        # Get manifests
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
        
        # Apply via MCP tool
        if dry_run:
            result = await self.mcp_tool.dry_run_manifest(cluster_id, combined_yaml)
            action = "dry_run"
        else:
            result = await self.mcp_tool.apply_manifest(cluster_id, combined_yaml)
            action = "apply"
        
        # Log apply action
        from app.services.audit_service import AuditService
        audit_service = AuditService(self.db)
        audit_service.log_apply_action(request_id, action, result)
        
        return result
    
    def _get_current_state(self, request: ServiceAccountRequest) -> str:
        """Determine current workflow state from request status."""
        if request.status == "rejected":
            return "rejected"
        elif request.status == "completed":
            return "completed"
        elif request.status == "awaiting_confirmation":
            return "summarize_for_confirmation"
        elif request.final_permissions:
            return "policy_check"
        elif request.requested_permissions:
            return "refine_permissions"
        else:
            return "collect_requirements"
    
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

