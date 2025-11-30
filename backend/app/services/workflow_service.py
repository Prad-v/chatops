"""Workflow service using Google ADK multi-agent system."""
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.service_account_request import ServiceAccountRequest
from app.agents.workflow_orchestrator import WorkflowOrchestrator


class WorkflowService:
    """Service for orchestrating agentic workflows using Google ADK multi-agent system."""
    
    def __init__(self, db: Session):
        """Initialize workflow service with ADK orchestrator."""
        self.db = db
        self.orchestrator = WorkflowOrchestrator(db)
    
    async def process_chat_message(
        self,
        request_id: int,
        user_message: str,
    ) -> Dict[str, Any]:
        """
        Process a chat message in the workflow using ADK multi-agent system.
        
        Args:
            request_id: Service account request ID
            user_message: User's message
            
        Returns:
            Response dictionary with assistant message and workflow state
        """
        return await self.orchestrator.process_chat_message(request_id, user_message)
    
    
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
        return await self.orchestrator.confirm_and_generate(request_id)
    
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
        return await self.orchestrator.apply_to_cluster(request_id, cluster_id, dry_run)

