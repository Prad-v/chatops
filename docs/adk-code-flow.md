# ADK Code Flow Documentation

## Detailed Code Flow Diagrams

This document provides detailed code flow diagrams for the multi-agent system.

## 1. Complete Request Lifecycle

```
┌─────────────────────────────────────────────────────────────────────┐
│                         REQUEST LIFECYCLE                             │
└─────────────────────────────────────────────────────────────────────┘

1. CREATE REQUEST
   ┌──────────────┐
   │   Frontend   │
   └──────┬───────┘
          │ POST /api/service-accounts/request
          │ { service_account_name, namespace, environment, ... }
          ▼
   ┌──────────────────────┐
   │ service_accounts.py │
   │ create_request()    │
   └──────┬───────────────┘
          │
          ├─ Create ServiceAccountRequest
          ├─ Create User if not exists
          ├─ Verify ClusterConfig exists
          ├─ Log "requested" event
          │
          ▼
   ┌──────────────┐
   │  PostgreSQL  │
   │ status="pending"
   └──────────────┘

2. CHAT INTERACTION
   ┌──────────────┐
   │   Frontend   │
   └──────┬───────┘
          │ POST /api/service-accounts/{id}/chat
          │ { message: "I need access to pods in production" }
          ▼
   ┌──────────────────────┐
   │ service_accounts.py │
   │ chat_message()      │
   └──────┬───────────────┘
          │
          ▼
   ┌──────────────────────┐
   │ WorkflowService      │
   │ process_chat_message()│
   └──────┬───────────────┘
          │
          ▼
   ┌──────────────────────────┐
   │ WorkflowOrchestrator     │
   │ process_chat_message()   │
   └──────┬───────────────────┘
          │
          ├─ Get request from DB
          ├─ Get conversation history from AuditRecord
          ├─ Determine current state
          │
          ├─ STATE: collect_requirements
          │   │
          │   ▼
          │   ┌──────────────────────┐
          │   │ Root Agent (ADK)     │
          │   │ delegates to         │
          │   │ RemoteA2aAgent       │
          │   └──────┬───────────────┘
          │          │ A2A Protocol
          │          ▼
          │   ┌──────────────────────┐
          │   │ ConversationAgent    │
          │   │ (A2A Server)         │
          │   │ ask_question()       │
          │   └──────┬───────────────┘
          │          │
          │          ├─ ADK Agent.run()
          │          │   └─ LLM via ADK
          │          │
          │          ├─ AuditTool.log_question_asked()
          │          │
          │          └─ Return question
          │
          ├─ STATE: refine_permissions
          │   │
          │   ▼
          │   ┌──────────────────────┐
          │   │ Root Agent (ADK)     │
          │   │ delegates to         │
          │   │ RemoteA2aAgent       │
          │   └──────┬───────────────┘
          │          │ A2A Protocol
          │          ▼
          │   ┌──────────────────────┐
          │   │ ConversationAgent    │
          │   │ (A2A Server)         │
          │   │ extract_permissions()│
          │   └──────┬───────────────┘
          │          │
          │          ├─ ADK Agent.run() with extraction prompt
          │          │   └─ Parse JSON from response
          │          │
          │          ├─ Update request.requested_permissions
          │          │
          │          └─ Transition to policy_check
          │
          ├─ STATE: policy_check
          │   │
          │   ▼
          │   ┌──────────────────────┐
          │   │ Root Agent (ADK)     │
          │   │ delegates to         │
          │   │ RemoteA2aAgent       │
          │   └──────┬───────────────┘
          │          │ A2A Protocol
          │          ▼
          │   ┌──────────────────────┐
          │   │ PolicyAgent          │
          │   │ (A2A Server)         │
          │   │ enforce_policies()   │
          │   └──────┬───────────────┘
          │          │
          │          ├─ PolicyTool.check_policies()
          │          │   └─ PolicyService.enforce_policies()
          │          │       ├─ Query PolicyRule from DB
          │          │       ├─ Check permissions
          │          │       └─ Apply enforcement
          │          │
          │          ├─ PolicyTool.validate_least_privilege()
          │          │
          │          ├─ AuditTool.log_event("policy_check")
          │          │
          │          ├─ Update request.final_permissions
          │          │
          │          └─ Transition to summarize_for_confirmation
          │
          └─ STATE: summarize_for_confirmation
              │
              ▼
              ┌──────────────────────┐
              │ ConversationAgent    │
              │ summarize_for_confirmation()│
              └──────┬───────────────┘
                     │
                     ├─ LLMService.summarize_for_confirmation()
                     │
                     ├─ Update request.status = "awaiting_confirmation"
                     │
                     └─ Return summary

3. CONFIRM AND GENERATE
   ┌──────────────┐
   │   Frontend   │
   └──────┬───────┘
          │ POST /api/service-accounts/{id}/confirm
          ▼
   ┌──────────────────────┐
   │ service_accounts.py │
   │ confirm_request()   │
   └──────┬───────────────┘
          │
          ▼
   ┌──────────────────────┐
   │ WorkflowService      │
   │ confirm_and_generate()│
   └──────┬───────────────┘
          │
          ▼
   ┌──────────────────────────┐
   │ WorkflowOrchestrator     │
   │ confirm_and_generate()   │
   └──────┬───────────────────┘
          │
          ├─ AuditTool.log_confirmation()
          │
          ▼
   ┌──────────────────────┐
   │ RBACAgent           │
   │ generate_manifests()│
   └──────┬───────────────┘
          │
          ├─ RBACTool.generate_manifests()
          │   └─ RBACGenerator.generate_all_manifests()
          │       ├─ Generate ServiceAccount YAML
          │       ├─ Generate Role/ClusterRole YAML
          │       └─ Generate RoleBinding/ClusterRoleBinding YAML
          │
          ├─ RBACTool.validate_yaml() for each manifest
          │
          ├─ Create GeneratedManifest record
          │
          ├─ AuditTool.log_manifest_generated()
          │
          └─ Update request.status = "completed"

4. APPLY TO CLUSTER
   ┌──────────────┐
   │   Frontend   │
   └──────┬───────┘
          │ POST /api/service-accounts/{id}/apply
          │ { cluster_id, dry_run: true }
          ▼
   ┌──────────────────────┐
   │ service_accounts.py │
   │ apply_to_cluster()  │
   └──────┬───────────────┘
          │
          ▼
   ┌──────────────────────┐
   │ WorkflowService      │
   │ apply_to_cluster()   │
   └──────┬───────────────┘
          │
          ▼
   ┌──────────────────────────┐
   │ WorkflowOrchestrator     │
   │ apply_to_cluster()       │
   └──────┬───────────────────┘
          │
          ├─ Get GeneratedManifest from DB
          ├─ Combine all YAML manifests
          │
          ▼
   ┌──────────────────────┐
   │ MCPTool             │
   │ dry_run_manifest()  │
   │ or apply_manifest()  │
   └──────┬───────────────┘
          │
          ▼
   ┌──────────────────────┐
   │ K8sMCPClient        │
   │ HTTP POST to MCP     │
   └──────┬───────────────┘
          │
          ▼
   ┌──────────────────────┐
   │ MCP Server          │
   │ (mcp-k8s-server)   │
   └──────┬───────────────┘
          │
          ├─ Parse YAML
          ├─ kubectl apply --dry-run (or apply)
          │
          ▼
   ┌──────────────────────┐
   │ Kubernetes Cluster  │
   └──────────────────────┘
```

## 2. Agent Interaction Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                    AGENT INTERACTION FLOW                            │
└─────────────────────────────────────────────────────────────────────┘

WorkflowOrchestrator
    │
    ├─ Determines workflow state
    │
    ├─ Routes to appropriate agent
    │
    ├─────────────────────────────────────────────────────────┐
    │                                                           │
    ▼                                                           ▼
┌──────────────────┐                                  ┌──────────────────┐
│ ConversationAgent │                                  │   PolicyAgent    │
│                  │                                  │                  │
│ ask_question()   │                                  │ enforce_policies()│
│   │              │                                  │   │              │
│   ├─ LLMService  │                                  │   ├─ PolicyTool  │
│   │              │                                  │   │   │          │
│   └─ AuditTool   │                                  │   │   └─ PolicyService│
│                  │                                  │   │              │
│ extract_permissions()│                              │   └─ AuditTool   │
│   │              │                                  │                  │
│   ├─ LLMService  │                                  │ validate_least_privilege()│
│   │              │                                  │   │              │
│   └─ Parse JSON  │                                  │   ├─ PolicyTool  │
│                  │                                  │   └─ AuditTool   │
│ summarize_for_confirmation()│                       └──────────────────┘
│   │              │
│   └─ LLMService  │
└──────────────────┘
    │
    │
    ▼
┌──────────────────┐
│   RBACAgent      │
│                  │
│ generate_manifests()│
│   │              │
│   ├─ RBACTool    │
│   │   │          │
│   │   └─ RBACGenerator│
│   │              │
│   ├─ Validate YAML│
│   │              │
│   └─ AuditTool   │
└──────────────────┘
```

## 3. Tool Execution Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                        TOOL EXECUTION FLOW                           │
└─────────────────────────────────────────────────────────────────────┘

Agent calls tool
    │
    ▼
Tool Function (e.g., generate_manifests_tool)
    │
    ├─ Validate tool is initialized
    │
    ▼
Tool Class (e.g., RBACTool)
    │
    ├─ Execute tool logic
    │
    ▼
Underlying Service (e.g., RBACGenerator)
    │
    ├─ Perform actual operation
    │   ├─ Database queries
    │   ├─ YAML generation
    │   ├─ Policy checks
    │   └─ Kubernetes API calls
    │
    ▼
Return Result
    │
    └─ Tool returns result to agent
```

## 4. LLM Integration Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                      LLM INTEGRATION FLOW                            │
└─────────────────────────────────────────────────────────────────────┘

Agent needs LLM
    │
    ▼
LLMService (LiteLLM)
    │
    ├─ Load config from DB (LLMConfig model)
    │   └─ Falls back to env vars if not found
    │
    ├─ Format request for LiteLLM
    │   ├─ Provider: openai, anthropic, google
    │   ├─ Model: gpt-4, claude-3, etc.
    │   └─ API key from config
    │
    ▼
LiteLLM API Call
    │
    ├─ OpenAI API (if provider=openai)
    ├─ Anthropic API (if provider=anthropic)
    └─ Google API (if provider=google)
    │
    ▼
Parse Response
    │
    ├─ Extract text content
    ├─ Parse JSON if structured output
    └─ Handle errors
    │
    ▼
Return to Agent
    │
    └─ Agent processes response
```

## 5. Audit Trail Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                        AUDIT TRAIL FLOW                              │
└─────────────────────────────────────────────────────────────────────┘

Agent/Tool performs action
    │
    ▼
AuditTool.log_*()
    │
    ├─ log_event()
    ├─ log_question_asked()
    ├─ log_answer_received()
    ├─ log_confirmation()
    ├─ log_manifest_generated()
    └─ log_apply_action()
    │
    ▼
AuditService
    │
    ├─ Create AuditRecord
    │   ├─ service_account_request_id
    │   ├─ event_type
    │   ├─ payload (JSON)
    │   └─ timestamp
    │
    ▼
PostgreSQL (audit_records table)
    │
    └─ Stored for:
        ├─ Conversation history reconstruction
        ├─ Debug traces
        ├─ Compliance reporting
        └─ Audit queries
```

## 6. State Machine Transitions

```
┌─────────────────────────────────────────────────────────────────────┐
│                    STATE MACHINE TRANSITIONS                         │
└─────────────────────────────────────────────────────────────────────┘

Initial State: pending
    │
    ├─ User sends first message
    │
    ▼
collect_requirements
    │
    ├─ ConversationAgent asks questions
    ├─ User provides answers
    │
    ├─ Enough info gathered?
    │   │
    │   ├─ NO → Stay in collect_requirements
    │   │
    │   └─ YES → Transition to refine_permissions
    │
    ▼
refine_permissions
    │
    ├─ ConversationAgent extracts permissions
    │
    ├─ Permissions extracted?
    │   │
    │   ├─ NO → Return to collect_requirements
    │   │
    │   └─ YES → Transition to policy_check
    │
    ▼
policy_check
    │
    ├─ PolicyAgent enforces policies
    │
    ├─ Request blocked?
    │   │
    │   ├─ YES → Transition to rejected
    │   │
    │   └─ NO → Transition to summarize_for_confirmation
    │
    ▼
summarize_for_confirmation
    │
    ├─ ConversationAgent generates summary
    │
    ├─ User confirms?
    │   │
    │   └─ YES → confirm_and_generate() → Transition to completed
    │
    ▼
completed
    │
    ├─ RBACAgent generates manifests
    │
    └─ Manifests stored in GeneratedManifest
```

## 7. Error Handling Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                       ERROR HANDLING FLOW                            │
└─────────────────────────────────────────────────────────────────────┘

Agent/Tool encounters error
    │
    ├─ ADK Error?
    │   │
    │   └─ YES → Log error and raise exception
    │
    ├─ LLM API Error?
    │   │
    │   └─ YES → Return error message, log to audit
    │
    ├─ Tool Error?
    │   │
    │   └─ YES → Log error, return error response
    │
    ├─ Database Error?
    │   │
    │   └─ YES → Rollback transaction, return 500 error
    │
    └─ Validation Error?
        │
        └─ YES → Return 400 error with details
```

## Key Files Reference

### Entry Points
- `backend/app/routes/service_accounts.py`: API endpoints
- `backend/app/services/workflow_service.py`: Workflow service entry point

### Orchestration
- `backend/app/agents/workflow_orchestrator.py`: Workflow orchestrator

### Agents
- `backend/app/agents/conversation_agent.py`: Conversation agent
- `backend/app/agents/rbac_agent.py`: RBAC agent
- `backend/app/agents/policy_agent.py`: Policy agent
- `backend/app/agents/agent_config.py`: Agent configuration

### Tools
- `backend/app/agents/tools/rbac_tool.py`: RBAC tool
- `backend/app/agents/tools/policy_tool.py`: Policy tool
- `backend/app/agents/tools/mcp_tool.py`: MCP tool
- `backend/app/agents/tools/audit_tool.py`: Audit tool
- `backend/app/agents/tools/adk_tools.py`: Tool initialization

### Services
- `backend/app/services/llm_service.py`: LLM service (LiteLLM)
- `backend/app/services/rbac_generator.py`: RBAC generator
- `backend/app/services/policy_service.py`: Policy service
- `backend/app/services/audit_service.py`: Audit service
- `backend/app/services/k8s_mcp_client.py`: MCP client

### Models
- `backend/app/models/service_account_request.py`: Request model
- `backend/app/models/generated_manifest.py`: Manifest model
- `backend/app/models/audit_record.py`: Audit model
- `backend/app/models/policy_rule.py`: Policy model

