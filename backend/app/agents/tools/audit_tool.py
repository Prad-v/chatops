"""Audit logging tool for ADK agents."""
from typing import Dict, Any, Optional
from app.services.audit_service import AuditService


class AuditTool:
    """Tool for audit logging."""
    
    def __init__(self, audit_service: AuditService):
        """Initialize audit tool with audit service."""
        self.audit_service = audit_service
    
    def log_event(
        self,
        service_account_request_id: int,
        event_type: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Log an audit event.
        
        Args:
            service_account_request_id: ID of the service account request
            event_type: Type of event
            payload: Optional event-specific data
            
        Returns:
            Dictionary with audit record information
        """
        record = self.audit_service.log_event(
            service_account_request_id=service_account_request_id,
            event_type=event_type,
            payload=payload,
        )
        return {
            "id": record.id,
            "event_type": record.event_type,
            "created_at": record.created_at.isoformat(),
        }
    
    def log_question_asked(
        self,
        service_account_request_id: int,
        question: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Log when a question is asked to the user."""
        record = self.audit_service.log_question_asked(
            service_account_request_id=service_account_request_id,
            question=question,
            context=context,
        )
        return {
            "id": record.id,
            "event_type": record.event_type,
            "created_at": record.created_at.isoformat(),
        }
    
    def log_answer_received(
        self,
        service_account_request_id: int,
        answer: str,
    ) -> Dict[str, Any]:
        """Log when an answer is received from the user."""
        record = self.audit_service.log_answer_received(
            service_account_request_id=service_account_request_id,
            answer=answer,
        )
        return {
            "id": record.id,
            "event_type": record.event_type,
            "created_at": record.created_at.isoformat(),
        }
    
    def log_confirmation(
        self,
        service_account_request_id: int,
        confirmation_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Log when a request is confirmed."""
        record = self.audit_service.log_confirmation(
            service_account_request_id=service_account_request_id,
            confirmation_data=confirmation_data,
        )
        return {
            "id": record.id,
            "event_type": record.event_type,
            "created_at": record.created_at.isoformat(),
        }
    
    def log_manifest_generated(
        self,
        service_account_request_id: int,
        manifest_info: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Log when manifests are generated."""
        record = self.audit_service.log_manifest_generated(
            service_account_request_id=service_account_request_id,
            manifest_info=manifest_info,
        )
        return {
            "id": record.id,
            "event_type": record.event_type,
            "created_at": record.created_at.isoformat(),
        }
    
    def log_apply_action(
        self,
        service_account_request_id: int,
        action: str,
        result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Log when manifests are applied to cluster."""
        record = self.audit_service.log_apply_action(
            service_account_request_id=service_account_request_id,
            action=action,
            result=result,
        )
        return {
            "id": record.id,
            "event_type": record.event_type,
            "created_at": record.created_at.isoformat(),
        }

