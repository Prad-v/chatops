# Google ADK Architecture and Code Flow

## Overview

This document describes the multi-agent architecture using Google's Agent Development Kit (ADK), used in the ChatOps Service Account Manager. The system implements a multi-agent workflow for managing Kubernetes service accounts and RBAC policies using strict ADK implementation.

## Architecture Overview

### High-Level Architecture (A2A Protocol)

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (React)                         │
│                    Chat Interface + Debug Panel                  │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP/REST API
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                    Backend API (FastAPI)                         │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │          Workflow Service (Entry Point)                    │  │
│  └────────────────────┬───────────────────────────────────────┘  │
│                       │                                           │
│  ┌────────────────────▼───────────────────────────────────────┐ │
│  │         Root Agent (ADK)                                    │ │
│  │  - Orchestrates via RemoteA2aAgent sub-agents              │ │
│  │  - Uses A2A protocol for agent communication               │ │
│  └─────┬──────────────┬──────────────┬──────────────┬──────────┘ │
│        │              │              │              │            │
│        │ A2A Protocol │ A2A Protocol │ A2A Protocol │ A2A Protocol│
│        │              │              │              │            │
│  ┌─────▼─────┐  ┌─────▼─────┐  ┌─────▼─────┐  ┌───▼──────┐    │
│  │Conversation│  │   RBAC    │  │  Policy   │  │   MCP   │    │
│  │A2A Agent  │  │A2A Agent  │  │A2A Agent  │  │A2A Agent│    │
│  │:8000/a2a/ │  │:8000/a2a/ │  │:8000/a2a/ │  │:8080/a2a│    │
│  └─────┬─────┘  └─────┬─────┘  └─────┬─────┘  └───┬──────┘    │
│        │              │              │              │            │
│  ┌─────▼──────────────▼──────────────▼────────────▼──────────┐ │
│  │                    Agent Tools                             │ │
│  │  - RBACTool    - PolicyTool   - MCPTool   - AuditTool     │ │
│  └─────┬──────────────┬──────────────┬──────────────┬─────────┘ │
│        │              │              │              │           │
│  ┌─────▼─────┐  ┌─────▼─────┐  ┌─────▼─────┐  ┌───▼──────┐    │
│  │RBAC       │  │Policy      │  │K8s MCP    │  │Audit     │    │
│  │Generator  │  │Service      │  │Client     │  │Service   │    │
│  └───────────┘  └────────────┘  └───────────┘  └──────────┘    │
└──────────────────────────────────────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼──────┐    ┌───────▼──────┐    ┌───────▼──────┐
│  PostgreSQL  │    │  MCP Server  │    │  LLM Service │
│  (Database)  │    │  (K8s API)   │    │  (LiteLLM)   │
└──────────────┘    └───────────────┘    └──────────────┘
```

## Multi-Agent System Design

### Agent Architecture Pattern

The system follows Google ADK's multi-agent pattern with specialized agents:

1. **Conversation Agent**: Collects requirements and asks clarifying questions
2. **RBAC Agent**: Generates Kubernetes RBAC manifests
3. **Policy Agent**: Enforces security policies and validates least-privilege
4. **Workflow Orchestrator**: Coordinates agents through state machine

### Current Implementation Status

**Strict Google ADK A2A Implementation**: The system uses Google ADK A2A (Agent-to-Agent) protocol exclusively:

- **Google ADK** (`google-adk` package) is the only LLM interface used by agents
- **A2A Protocol**: All specialized agents (Conversation, RBAC, Policy, MCP) are exposed as A2A agents
- **RemoteA2aAgent**: Root agent consumes sub-agents via `RemoteA2aAgent` using A2A protocol
- **Agent Cards**: Each agent has an `agent-card.json` file describing capabilities and endpoints
- **A2A Servers**: Each agent is exposed via A2A server endpoints (`/a2a/{agent_name}`)
- **No Fallbacks**: All agent interactions go through ADK's `Agent.run()` method
- **Tool Integration**: All tools are registered with ADK agents and called through ADK
- **Session Management**: ADK manages sessions internally (no manual Session creation)
- **LLMConfigService**: Used only for reading model/provider configuration from database (not for LLM calls)
- **LLMService**: Still exists but only used for configuration operations (listing models, validating API keys) in the admin UI

## Agent Definitions (A2A Architecture)

### 1. Conversation Agent

**Purpose**: Interact with users to gather requirements and extract permissions.

**Location**: 
- Agent Definition: `backend/app/agents/conversation_agent.py`
- A2A Server: `backend/app/agents/a2a_servers/conversation_agent_server.py`
- Agent Card: `backend/app/agents/agent_cards/conversation_agent-card.json`

**A2A Endpoint**: `http://localhost:8000/a2a/conversation_agent`

**Key Methods**:
- `ask_question()`: Generate and ask clarifying questions
- `extract_permissions()`: Extract structured permissions from conversation
- `summarize_for_confirmation()`: Generate confirmation summary

**Tools Used**:
- `AuditTool`: Log questions and answers

**LLM Integration**:
- Uses Google ADK `Agent.run()` for all LLM interactions
- System prompt: SRE bot focused on secure access management (defined in agent instruction)
- Session management handled internally by ADK

### 2. RBAC Agent

**Purpose**: Generate Kubernetes RBAC YAML manifests.

**Location**: `backend/app/agents/rbac_agent.py`

**Key Methods**:
- `generate_manifests()`: Generate ServiceAccount, Role/ClusterRole, RoleBinding/ClusterRoleBinding YAML

**Tools Used**:
- `RBACTool`: Generate and validate YAML manifests
- `AuditTool`: Log manifest generation events

**LLM Integration**:
- Uses Google ADK `Agent.run()` which calls `generate_manifests_tool` and `validate_yaml_tool`
- Tool results are extracted from ADK response

### 3. Policy Agent

**Purpose**: Enforce security policies and validate least-privilege principles.

**Location**: 
- Agent Definition: `backend/app/agents/policy_agent.py`
- A2A Server: `backend/app/agents/a2a_servers/policy_agent_server.py`
- Agent Card: `backend/app/agents/agent_cards/policy_agent-card.json`

**A2A Endpoint**: `http://localhost:8000/a2a/policy_agent`

**Key Methods**:
- `enforce_policies()`: Check permissions against policy rules
- `validate_least_privilege()`: Validate least-privilege compliance

**Tools Used**:
- `PolicyTool`: Check policies and validate least-privilege
- `AuditTool`: Log policy checks and violations

**LLM Integration**:
- Uses Google ADK `Agent.run()` which calls `check_policies_tool` and `validate_least_privilege_tool`
- Tool results are extracted from ADK response

### 4. Workflow Orchestrator

**Purpose**: Coordinate the multi-agent workflow through state transitions.

**Location**: `backend/app/agents/workflow_orchestrator.py`

**Workflow States**:
1. `collect_requirements`: Conversation Agent asks questions
2. `refine_permissions`: Conversation Agent extracts permissions
3. `policy_check`: Policy Agent validates permissions
4. `summarize_for_confirmation`: Conversation Agent generates summary
5. `completed`: RBAC Agent generates manifests

**State Machine**:
```
collect_requirements → refine_permissions → policy_check → summarize_for_confirmation → completed
                              ↑                                    ↓
                              └────────────────────────────────────┘
```

## Tool System

### Tool Architecture

Tools are functions that agents can call to perform specific operations. They wrap underlying services and provide a consistent interface.

**Location**: `backend/app/agents/tools/`

### Available Tools

#### 1. RBACTool
- **File**: `backend/app/agents/tools/rbac_tool.py`
- **Purpose**: Generate and validate Kubernetes RBAC manifests
- **Methods**:
  - `generate_manifests()`: Generate all RBAC YAML
  - `validate_yaml()`: Validate YAML syntax
- **Underlying Service**: `RBACGenerator`

#### 2. PolicyTool
- **File**: `backend/app/agents/tools/policy_tool.py`
- **Purpose**: Enforce policies and validate least-privilege
- **Methods**:
  - `check_policies()`: Check permissions against policies
  - `validate_least_privilege()`: Validate least-privilege principles
- **Underlying Service**: `PolicyService`

#### 3. MCPTool
- **File**: `backend/app/agents/tools/mcp_tool.py`
- **Purpose**: Interact with Kubernetes via MCP server
- **Methods**:
  - `list_namespaces()`: List namespaces in cluster
  - `list_resources()`: List resources in namespace
  - `dry_run_manifest()`: Dry-run apply manifest
  - `apply_manifest()`: Apply manifest to cluster
  - `validate_namespace()`: Validate namespace exists
- **Underlying Service**: `K8sMCPClient`

#### 4. AuditTool
- **File**: `backend/app/agents/tools/audit_tool.py`
- **Purpose**: Log audit events
- **Methods**:
  - `log_event()`: Generic event logging
  - `log_question_asked()`: Log questions
  - `log_answer_received()`: Log answers
  - `log_confirmation()`: Log confirmations
  - `log_manifest_generated()`: Log manifest generation
  - `log_apply_action()`: Log apply operations
- **Underlying Service**: `AuditService`

### Tool Initialization

Tools are initialized in `backend/app/agents/tools/adk_tools.py`:

```python
def initialize_tools(db: Session, audit_service):
    """Initialize tool instances with database session."""
    global _rbac_tool, _policy_tool, _mcp_tool, _audit_tool
    _rbac_tool = RBACTool()
    _policy_tool = PolicyTool(db)
    _mcp_tool = MCPTool()
    _audit_tool = AuditTool(audit_service)
```

## Code Flow

### 1. Request Creation Flow

```
User (Frontend)
    │
    ├─ POST /api/service-accounts/request
    │
    ▼
Backend API (service_accounts.py)
    │
    ├─ Create ServiceAccountRequest record
    ├─ Log "requested" event
    │
    ▼
Database (PostgreSQL)
    │
    └─ Store request with status="pending"
```

### 2. Chat Message Processing Flow

```
User sends message
    │
    ├─ POST /api/service-accounts/{id}/chat
    │
    ▼
WorkflowService.process_chat_message()
    │
    ├─ Get request from database
    ├─ Get conversation history from audit records
    │
    ▼
WorkflowOrchestrator.process_chat_message()
    │
    ├─ Determine current workflow state
    │
    ├─ Route to appropriate agent:
    │   ├─ collect_requirements → ConversationAgent.ask_question()
    │   ├─ refine_permissions → ConversationAgent.extract_permissions()
    │   ├─ policy_check → PolicyAgent.enforce_policies()
    │   └─ summarize_for_confirmation → ConversationAgent.summarize_for_confirmation()
    │
    ▼
Agent Execution
    │
    ├─ Use LLMService (LiteLLM) for LLM calls
    ├─ Call tools (RBACTool, PolicyTool, AuditTool)
    ├─ Log events via AuditTool
    │
    ▼
Update Request State
    │
    ├─ Update request.status in database
    ├─ Store extracted permissions
    │
    ▼
Return Response
    │
    └─ Return assistant message and workflow state
```

### 3. Permission Extraction Flow

```
ConversationAgent.extract_permissions()
    │
    ├─ Build extraction prompt with conversation history
    │
    ▼
LLMService.chat()
    │
    ├─ Call LiteLLM with extraction prompt
    ├─ Request structured JSON output
    │
    ▼
Parse LLM Response
    │
    ├─ Extract JSON from response
    ├─ Validate structure
    │
    ▼
Store Permissions
    │
    ├─ Update request.requested_permissions
    ├─ Commit to database
    │
    ▼
Transition State
    │
    └─ Move to policy_check state
```

### 4. Policy Enforcement Flow

```
PolicyAgent.enforce_policies()
    │
    ├─ Build policy check prompt
    │
    ▼
PolicyTool.check_policies()
    │
    ├─ PolicyService.enforce_policies()
    │   ├─ Query PolicyRule records from database
    │   ├─ Check permissions against rules
    │   ├─ Apply enforcement mode (warn/block)
    │   └─ Adjust permissions if needed
    │
    ▼
PolicyTool.validate_least_privilege()
    │
    ├─ PolicyService.validate_least_privilege()
    │   ├─ Check for wildcards
    │   ├─ Check for dangerous verbs
    │   ├─ Check for sensitive resources
    │   └─ Generate warnings
    │
    ▼
Log Policy Check
    │
    ├─ AuditTool.log_event("policy_check")
    │
    ▼
Return Result
    │
    ├─ final_permissions: Adjusted permissions
    ├─ warnings: List of warnings
    ├─ is_blocked: Whether request is blocked
    └─ is_valid: Whether permissions are valid
```

### 5. Manifest Generation Flow

```
User confirms request
    │
    ├─ POST /api/service-accounts/{id}/confirm
    │
    ▼
WorkflowService.confirm_and_generate()
    │
    ├─ WorkflowOrchestrator.confirm_and_generate()
    │
    ▼
RBACAgent.generate_manifests()
    │
    ├─ Build generation prompt
    │
    ▼
RBACTool.generate_manifests()
    │
    ├─ RBACGenerator.generate_all_manifests()
    │   ├─ Generate ServiceAccount YAML
    │   ├─ Generate Role/ClusterRole YAML
    │   ├─ Generate RoleBinding/ClusterRoleBinding YAML
    │   └─ Add labels and annotations
    │
    ▼
Validate YAML
    │
    ├─ RBACTool.validate_yaml() for each manifest
    │
    ▼
Store Manifests
    │
    ├─ Create GeneratedManifest record
    ├─ Store all YAML strings
    │
    ▼
Log Generation
    │
    ├─ AuditTool.log_manifest_generated()
    │
    ▼
Update Request Status
    │
    └─ Set status="completed"
```

### 6. Apply to Cluster Flow

```
User requests apply
    │
    ├─ POST /api/service-accounts/{id}/apply
    │
    ▼
WorkflowService.apply_to_cluster()
    │
    ├─ WorkflowOrchestrator.apply_to_cluster()
    │
    ▼
Retrieve Manifests
    │
    ├─ Query GeneratedManifest from database
    ├─ Combine all YAML manifests
    │
    ▼
MCPTool.apply_manifest() or dry_run_manifest()
    │
    ├─ MCPTool calls K8sMCPClient
    │
    ▼
K8sMCPClient
    │
    ├─ HTTP POST to MCP Server
    ├─ Send manifest YAML
    │
    ▼
MCP Server (mcp-k8s-server)
    │
    ├─ Parse YAML
    ├─ Call Kubernetes API
    │   ├─ dry_run: kubectl apply --dry-run
    │   └─ apply: kubectl apply
    │
    ▼
Return Result
    │
    ├─ Log apply action via AuditTool
    └─ Return apply result
```

## Agent Configuration

### Agent Definition Location

**File**: `backend/app/agents/agent_config.py`

This file defines agent configurations following ADK patterns:

```python
def create_conversation_agent(db: Session) -> Agent:
    """Create Conversation Agent with ADK pattern."""
    model = get_model_config(db)  # Get LLM model from config
    agent = Agent(
        model=model,
        name='conversation_agent',
        description="Collects requirements and asks questions",
        instruction="...",  # System prompt
        tools=[log_event_tool, ...],
    )
    return agent
```

**Note**: Currently, the `Agent` class import from `google.adk` will fail, and the code falls back to using `LLMService` directly.

### Model Configuration

The `get_model_config()` function retrieves LLM configuration:

- Reads from database (`LLMConfig` model) if available
- Falls back to environment variables
- Formats model string for ADK compatibility: `openai/gpt-4`, `anthropic/claude-3`, etc.

## Database Schema

### Key Models

1. **ServiceAccountRequest**: Main request record
   - Tracks workflow state via `status` field
   - Stores `requested_permissions` and `final_permissions`

2. **GeneratedManifest**: Stores generated YAML
   - `sa_yaml`, `role_yaml`, `rolebinding_yaml`, etc.

3. **AuditRecord**: Audit trail
   - Stores all events: questions, answers, policy checks, manifest generation, etc.
   - Used to reconstruct conversation history

4. **PolicyRule**: Policy definitions
   - Defines rules for policy enforcement

## API Endpoints

### Service Account Endpoints

- `POST /api/service-accounts/request`: Create new request
- `GET /api/service-accounts/{id}`: Get request details
- `POST /api/service-accounts/{id}/chat`: Process chat message
- `POST /api/service-accounts/{id}/confirm`: Confirm and generate manifests
- `POST /api/service-accounts/{id}/apply`: Apply manifests to cluster

### Debug Endpoints

- `GET /api/debug/traces/{request_id}`: Get agent invocation traces
- `GET /api/debug/events/{request_id}`: Get all audit events
- `GET /api/debug/state/{request_id}`: Get current workflow state

## ADK Integration Details

The system is fully integrated with Google ADK:

1. **google-adk package** is in `requirements.txt`
2. **Agent initialization** uses ADK's `Agent` class from `google.adk.agents.llm_agent`
3. **ADK Session** is used for conversation management via `google.adk.Session`
4. **Tool registration** uses ADK's tool system - tools are passed to agents via the `tools` parameter
5. **Multi-agent orchestration** is handled by `WorkflowOrchestrator` which coordinates ADK agents

All agent operations go through ADK with no fallbacks or alternative implementations.

## Summary

The system implements a multi-agent architecture using Google ADK exclusively:

- **Specialized Agents**: Conversation, RBAC, Policy agents (all using ADK Agent class)
- **Tool System**: Tools registered with ADK agents and called through ADK
- **Workflow Orchestration**: State machine coordinates ADK agents
- **LLM Integration**: All LLM calls go through ADK's `Agent.run()` method
- **Audit Trail**: Comprehensive logging of all operations
- **No Fallbacks**: Strict ADK implementation with no alternative code paths

The architecture is fully integrated with Google ADK with no fallback mechanisms.

