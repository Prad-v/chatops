"""Audit logging service."""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.audit_record import AuditRecord
from datetime import datetime


class AuditService:
    """Service for audit logging."""
    
    def __init__(self, db: Session):
        """Initialize audit service with database session."""
        self.db = db
    
    def log_event(
        self,
        service_account_request_id: int,
        event_type: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> AuditRecord:
        """
        Log an audit event.
        
        Args:
            service_account_request_id: ID of the service account request
            event_type: Type of event (requested, clarified, confirmed, generated_yaml, applied_to_cluster, etc.)
            payload: Optional event-specific data
            
        Returns:
            Created AuditRecord
        """
        audit_record = AuditRecord(
            service_account_request_id=service_account_request_id,
            event_type=event_type,
            payload=payload,
        )
        
        self.db.add(audit_record)
        self.db.commit()
        self.db.refresh(audit_record)
        
        return audit_record
    
    def log_question_asked(
        self,
        service_account_request_id: int,
        question: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> AuditRecord:
        """Log when a question is asked to the user."""
        return self.log_event(
            service_account_request_id,
            "clarified",
            {
                "question": question,
                "context": context,
            },
        )
    
    def log_answer_received(
        self,
        service_account_request_id: int,
        answer: str,
    ) -> AuditRecord:
        """Log when an answer is received from the user."""
        return self.log_event(
            service_account_request_id,
            "clarified",
            {
                "answer": answer,
            },
        )
    
    def log_confirmation(
        self,
        service_account_request_id: int,
        confirmed_details: Dict[str, Any],
    ) -> AuditRecord:
        """Log when user confirms the request."""
        return self.log_event(
            service_account_request_id,
            "confirmed",
            confirmed_details,
        )
    
    def log_manifest_generated(
        self,
        service_account_request_id: int,
        manifest_summary: Dict[str, Any],
    ) -> AuditRecord:
        """Log when manifests are generated."""
        return self.log_event(
            service_account_request_id,
            "generated_yaml",
            manifest_summary,
        )
    
    def log_apply_action(
        self,
        service_account_request_id: int,
        action: str,  # "dry_run" or "apply"
        result: Dict[str, Any],
    ) -> AuditRecord:
        """Log when manifests are applied or dry-run."""
        event_type = "applied_to_cluster" if action == "apply" else "dry_run_cluster"
        return self.log_event(
            service_account_request_id,
            event_type,
            result,
        )

