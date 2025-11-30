# ADK Quick Reference Guide

## Overview

This is a quick reference guide for the Google ADK multi-agent architecture. For detailed documentation, see:
- [ADK Architecture](./adk-architecture.md) - Complete architecture documentation
- [ADK Code Flow](./adk-code-flow.md) - Detailed code flow diagrams

## Architecture at a Glance

```
Frontend → Backend API → Workflow Orchestrator → Agents → Tools → Services
```

## Agents

| Agent | Purpose | Key Methods | Tools |
|-------|---------|-------------|-------|
| **ConversationAgent** | Collect requirements, ask questions | `ask_question()`, `extract_permissions()`, `summarize_for_confirmation()` | AuditTool |
| **RBACAgent** | Generate Kubernetes RBAC manifests | `generate_manifests()` | RBACTool, AuditTool |
| **PolicyAgent** | Enforce policies, validate least-privilege | `enforce_policies()`, `validate_least_privilege()` | PolicyTool, AuditTool |
| **WorkflowOrchestrator** | Coordinate multi-agent workflow | `process_chat_message()`, `confirm_and_generate()`, `apply_to_cluster()` | All tools |

## Tools

| Tool | Purpose | Underlying Service |
|------|---------|-------------------|
| **RBACTool** | Generate/validate RBAC YAML | RBACGenerator |
| **PolicyTool** | Check policies, validate least-privilege | PolicyService |
| **MCPTool** | Interact with Kubernetes via MCP | K8sMCPClient |
| **AuditTool** | Log audit events | AuditService |

## Workflow States

```
pending → collect_requirements → refine_permissions → policy_check → 
summarize_for_confirmation → completed
```

## Key Files

### Entry Points
- `backend/app/routes/service_accounts.py` - API endpoints
- `backend/app/services/workflow_service.py` - Workflow service

### Core Components
- `backend/app/agents/workflow_orchestrator.py` - Orchestrator
- `backend/app/agents/conversation_agent.py` - Conversation agent
- `backend/app/agents/rbac_agent.py` - RBAC agent
- `backend/app/agents/policy_agent.py` - Policy agent
- `backend/app/agents/agent_config.py` - Agent configuration

### Tools
- `backend/app/agents/tools/rbac_tool.py` - RBAC tool
- `backend/app/agents/tools/policy_tool.py` - Policy tool
- `backend/app/agents/tools/mcp_tool.py` - MCP tool
- `backend/app/agents/tools/audit_tool.py` - Audit tool

## API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/service-accounts/request` | POST | Create new request |
| `/api/service-accounts/{id}/chat` | POST | Process chat message |
| `/api/service-accounts/{id}/confirm` | POST | Confirm and generate manifests |
| `/api/service-accounts/{id}/apply` | POST | Apply manifests to cluster |
| `/api/debug/traces/{id}` | GET | Get agent traces |
| `/api/debug/events/{id}` | GET | Get audit events |
| `/api/debug/state/{id}` | GET | Get workflow state |

## Data Models

| Model | Purpose | Key Fields |
|-------|---------|------------|
| **ServiceAccountRequest** | Main request record | `status`, `requested_permissions`, `final_permissions` |
| **GeneratedManifest** | Generated YAML | `sa_yaml`, `role_yaml`, `rolebinding_yaml` |
| **AuditRecord** | Audit trail | `event_type`, `payload`, `timestamp` |
| **PolicyRule** | Policy definitions | `rule_type`, `resource`, `verbs`, `enforcement_mode` |

## Current Implementation Status

**Strict Google ADK Implementation**: The system uses Google ADK exclusively.

**Current Implementation**:
- Uses **Google ADK** (`google-adk` package) as the only LLM interface for agents
- All agents use ADK's `Agent` class from `google.adk.agents.llm_agent`
- All agent operations go through `Agent.run()` with ADK Session
- Tools are registered with ADK agents and called through ADK
- **No fallback mechanisms** - strict ADK-only implementation
- **LLMConfigService** used only for reading configuration from database

## Common Patterns

### Agent Initialization
```python
def __init__(self, db: Session):
    self.db = db
    self.llm_service = LLMService(db=db)
    self.audit_service = AuditService(db)
    self.audit_tool = AuditTool(self.audit_service)
    # ADK agent (currently falls back to LLMService)
    self.adk_agent = create_conversation_agent(db)
```

### Tool Usage
```python
# Agent calls tool
manifests = self.rbac_tool.generate_manifests(
    service_account_name=name,
    namespace=namespace,
    permissions=permissions,
)

# Tool calls underlying service
return self.generator.generate_all_manifests(...)
```

### State Transitions
```python
# Orchestrator determines state
current_state = self._get_current_state(request)

# Routes to appropriate agent
if current_state == "collect_requirements":
    return await self._collect_requirements(...)
elif current_state == "policy_check":
    return await self._policy_check(...)
```

## Debugging

### View Agent Traces
```bash
GET /api/debug/traces/{request_id}
```

### View Audit Events
```bash
GET /api/debug/events/{request_id}
```

### View Workflow State
```bash
GET /api/debug/state/{request_id}
```

### Frontend Debug Panel
- Click the bug icon in the top right corner
- View traces, events, and state for the current request

## Troubleshooting

### Agent Not Responding
1. Check LLM configuration in database (`LLMConfig` model)
2. Verify API key is valid
3. Check audit logs for errors

### Tool Errors
1. Verify tool is initialized (`initialize_tools()` called)
2. Check underlying service is working
3. Review error logs in audit records

### State Machine Stuck
1. Check request status in database
2. Review conversation history in audit records
3. Manually update state if needed (for debugging)

## Best Practices

1. **Always log events**: Use AuditTool for all significant operations
2. **Handle errors properly**: ADK errors should be logged and handled appropriately
3. **Validate inputs**: Check permissions structure before processing
4. **Maintain state consistency**: Update request status atomically
5. **Use tools consistently**: Don't bypass tools to call services directly

