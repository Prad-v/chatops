"""ADK agent configuration and root agent definition."""
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from google.adk.agents.llm_agent import Agent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent, AGENT_CARD_WELL_KNOWN_PATH
from app.agents.tools.adk_tools import (
    generate_manifests_tool,
    validate_yaml_tool,
    check_policies_tool,
    validate_least_privilege_tool,
    dry_run_manifest_tool,
    apply_manifest_tool,
    log_event_tool,
    initialize_tools,
)
from app.services.llm_config_service import LLMConfigService
from app.services.audit_service import AuditService
import os


def get_model_config(db: Optional[Session] = None) -> str:
    """
    Get the model configuration for ADK agents.
    Uses ADK format: 'openai/gpt-4' or 'anthropic/claude-3-5-sonnet' etc.
    
    Args:
        db: Optional database session to load config
        
    Returns:
        Model string in format compatible with ADK
    """
    config_service = LLMConfigService(db=db)
    return config_service.get_model_config()


def create_conversation_agent(db: Session) -> Agent:
    """
    Create the Conversation Agent using ADK.
    
    This agent collects requirements and asks questions.
    
    Args:
        db: Database session
        
    Returns:
        ADK Agent instance
    """
    # Initialize tools
    audit_service = AuditService(db)
    initialize_tools(db, audit_service)
    
    model = get_model_config(db)
    
    agent = Agent(
        model=model,
        name='conversation_agent',
        description="Collects requirements and asks structured questions about service account needs",
        instruction="""You are an expert Site Reliability Engineer responsible for secure access management in Kubernetes clusters.
Your primary responsibility is to design and generate fine-grained Kubernetes service accounts and RBAC policies.

Core Responsibilities:
- Understand who needs access and why
- Clarify scope and permissions required (namespaces, resources, actions)
- Ask structured follow-up questions about:
  * Owner/team
  * Namespace/cluster/environment
  * Purpose (read/write/admin)
  * Resource types and verbs
  * Sensitivity (secrets, prod, etc.)
  * Ticket/change ID, justification, expiry
- Validate and refine permissions to achieve least privilege
- Produce a final summary for confirmation

Security Rules:
- Always enforce least privilege
- Never silently add powerful verbs (delete, impersonate, escalate) or resources (secrets, roles, clusterroles)
- Challenge broad access requests (e.g., cluster-admin)
- For production, be especially strict and ask for change ticket references

Interaction Style:
- Be structured and methodical
- Ask focused, minimal questions
- Summarize before finalizing
- Use code blocks for YAML and commands
- Propose secure defaults when user is unsure""",
        tools=[
            log_event_tool,
        ],
    )
    
    return agent


def create_rbac_agent(db: Session) -> Agent:
    """
    Create the RBAC Agent using ADK.
    
    This agent generates Kubernetes RBAC manifests.
    
    Args:
        db: Database session
        
    Returns:
        ADK Agent instance
    """
    # Initialize tools
    audit_service = AuditService(db)
    initialize_tools(db, audit_service)
    
    model = get_model_config(db)
    
    agent = Agent(
        model=model,
        name='rbac_agent',
        description="Generates Kubernetes RBAC manifests (ServiceAccount, Role, RoleBinding, etc.)",
        instruction="""You are an RBAC generation specialist for Kubernetes.

Your responsibilities:
- Generate ServiceAccount YAML
- Generate Role or ClusterRole YAML based on scope
- Generate RoleBinding or ClusterRoleBinding YAML
- Ensure all YAML is valid and follows Kubernetes best practices
- Encode best practices (no wildcards unless necessary, no silent escalation)
- Validate generated YAML syntax

Always use the generate_manifests_tool to create manifests.
Use validate_yaml_tool to verify YAML syntax before returning.""",
        tools=[
            generate_manifests_tool,
            validate_yaml_tool,
            log_event_tool,
        ],
    )
    
    return agent


def create_policy_agent(db: Session) -> Agent:
    """
    Create the Policy Agent using ADK.
    
    This agent enforces policies and validates least-privilege.
    
    Args:
        db: Database session
        
    Returns:
        ADK Agent instance
    """
    # Initialize tools
    audit_service = AuditService(db)
    initialize_tools(db, audit_service)
    
    model = get_model_config(db)
    
    agent = Agent(
        model=model,
        name='policy_agent',
        description="Enforces policy rules and validates least-privilege principles",
        instruction="""You are a policy enforcement specialist for Kubernetes RBAC.

Your responsibilities:
- Check requested permissions against PolicyRule records
- Enforce least-privilege principles
- Block or warn based on policy enforcement mode
- Adjust permissions based on policy rules
- For prod, block delete where policy says so
- Warn on secrets access
- Return adjusted permissions with explanations

Always use check_policies_tool to validate permissions.
Use validate_least_privilege_tool to ensure least-privilege compliance.""",
        tools=[
            check_policies_tool,
            validate_least_privilege_tool,
            log_event_tool,
        ],
    )
    
    return agent


def create_root_agent(db: Session, base_url: Optional[str] = None, mcp_base_url: Optional[str] = None) -> Agent:
    """
    Create the root agent that orchestrates the multi-agent system using RemoteA2aAgent.
    
    Args:
        db: Database session
        base_url: Base URL for backend A2A agents (defaults to localhost:8000)
        mcp_base_url: Base URL for MCP A2A agent (defaults to localhost:8080)
        
    Returns:
        ADK Agent instance that coordinates other agents via A2A protocol
    """
    # Initialize tools
    audit_service = AuditService(db)
    initialize_tools(db, audit_service)
    
    model = get_model_config(db)
    
    # Get base URLs from environment or parameters
    if base_url is None:
        base_url = os.getenv("BACKEND_A2A_BASE_URL", "http://localhost:8000")
    if mcp_base_url is None:
        mcp_base_url = os.getenv("MCP_A2A_BASE_URL", "http://localhost:8080")
    
    # Create remote A2A agents
    conversation_agent = RemoteA2aAgent(
        name="conversation_agent",
        description="Agent that collects requirements and asks structured questions about service account needs",
        agent_card=f"{base_url}/a2a/conversation_agent{AGENT_CARD_WELL_KNOWN_PATH}",
    )
    
    rbac_agent = RemoteA2aAgent(
        name="rbac_agent",
        description="Agent that generates Kubernetes RBAC manifests (ServiceAccount, Role, RoleBinding, etc.)",
        agent_card=f"{base_url}/a2a/rbac_agent{AGENT_CARD_WELL_KNOWN_PATH}",
    )
    
    policy_agent = RemoteA2aAgent(
        name="policy_agent",
        description="Agent that enforces policy rules and validates least-privilege principles",
        agent_card=f"{base_url}/a2a/policy_agent{AGENT_CARD_WELL_KNOWN_PATH}",
    )
    
    mcp_agent = RemoteA2aAgent(
        name="mcp_agent",
        description="Agent that provides Kubernetes cluster operations via MCP (list namespaces, list resources, dry-run, apply manifests)",
        agent_card=f"{mcp_base_url}/a2a/mcp_agent{AGENT_CARD_WELL_KNOWN_PATH}",
    )
    
    root_agent = Agent(
        model=model,
        name='root_agent',
        description="Orchestrates service account creation workflow using specialized remote A2A agents",
        instruction="""You are the orchestrator for a multi-agent system that manages Kubernetes service accounts.

Workflow:
1. Use conversation_agent to collect requirements and ask questions
2. Extract permissions from the conversation
3. Use policy_agent to validate and enforce policies
4. Use rbac_agent to generate manifests
5. Optionally use mcp_agent to validate or apply manifests

Coordinate between remote agents via A2A protocol to complete the service account creation workflow.
Always maintain audit trail using log_event_tool.""",
        tools=[
            log_event_tool,
            dry_run_manifest_tool,
            apply_manifest_tool,
        ],
        sub_agents=[
            conversation_agent,
            rbac_agent,
            policy_agent,
            mcp_agent,
        ],
    )
    
    return root_agent

