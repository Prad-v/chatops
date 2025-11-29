# requirement

Write your command content here.

This command will be available in chat with /requirement

chatops – SRE Assistant App (K8s, ADK, MCP, LiteLLM)

You are an expert software engineer and solution architect.
You must implement a production-grade SRE Assistant for Kubernetes using:

Agentic workflow: Google ADK (Application Development Kit) for multi-step agent workflows.

Tooling / Context: MCP server for accessing Kubernetes resources (k8s MCP).

LLM provider: LiteLLM as the LLM gateway, using an OpenAI API key.

Backend: Python (FastAPI preferred) with clean architecture.

Frontend: React (TypeScript) SPA.

Database: PostgreSQL or MySQL (configurable), using a proper ORM and migrations.

Runtime: Kubernetes.

Packaging: Helm chart for full deployment (backend, frontend, DB, config, secrets).

Domain: SRE “Service Account Manager” bot that manages fine-grained Kubernetes service accounts & RBAC, with full policy + audit trail.

Your goal is to generate working, cohesive, and secure code across backend, frontend, MCP tooling, and Helm deployment.

1. High-Level Product Definition

Build an SRE Assistant app that:

Exposes an agentic workflow to:

Interact with the user (via UI and backend).

Ask drill-down questions about required access.

Derive least-privilege RBAC for a Kubernetes ServiceAccount.

Confirm the spec with the user.

Generate:

ServiceAccount YAML

Role / ClusterRole YAML

RoleBinding / ClusterRoleBinding YAML

Optionally call an MCP server to preview or apply these resources to a cluster (with clear “dry-run vs apply” semantics).

Persist a complete audit record (who requested, what, where, when, why).

Provides a React UI for:

Chat-like interaction with the SRE Assistant.

Displaying and editing generated YAML manifests.

Viewing audit history and policy configuration.

Managing connection/config to k8s clusters and LLM settings (admin screens).

Uses a Python backend that:

Exposes REST / WebSocket APIs for the UI.

Integrates with Google ADK for orchestration of agentic workflows.

Integrates with LiteLLM as the LLM gateway.

Hosts/registers an MCP client (or MCP bridge) to access k8s via an MCP server.

Manages database persistence for configurations, policies, and audits.

Enforces basic auth / API keys / OIDC placeholder hooks for future security.

Is fully deployable to Kubernetes via a Helm chart.

2. Architecture & Components

Implement the following structure (you may refine file names but keep structure clean and discoverable):

2.1 Repository Layout

Use a monorepo layout:

/backend/

app/main.py (FastAPI entrypoint)

app/config.py (Pydantic settings)

app/models/ (SQLAlchemy or equivalent ORM models)

app/schemas/ (Pydantic schemas for API)

app/routes/ (API routers)

app/services/

workflow_service.py (Google ADK integration)

llm_service.py (LiteLLM wrapper)

k8s_mcp_client.py (MCP client integration)

rbac_generator.py (RBAC + ServiceAccount generation logic)

audit_service.py (audit logging)

policy_service.py (least-privilege / rule enforcement)

app/db/

session.py (DB session management)

migrations/ (Alembic or similar)

app/security/

auth.py (simple API key / token middleware)

tests/ (unit/integration tests)

/mcp-k8s-server/

Python MCP server that:

Connects to Kubernetes API (via kubernetes Python client).

Exposes MCP tools like:

list_namespaces

list_resources (pods, deployments, roles, etc.)

apply_manifest (optional, clearly marked as privileged).

dry_run_manifest

Handles auth via kubeconfig / in-cluster config.

/frontend/

React + TypeScript app:

src/App.tsx

src/components/ChatPanel.tsx

src/components/ManifestViewer.tsx

src/components/AuditTable.tsx

src/components/ConfigPage.tsx

src/hooks/ for API integration

src/services/apiClient.ts (Axios/fetch wrapper)

Routing with React Router.

Clean, minimal UI (Material UI or similar).

/deploy/helm/

Chart.yaml

values.yaml

templates/

backend-deployment.yaml

backend-service.yaml

frontend-deployment.yaml

frontend-service.yaml

mcp-server-deployment.yaml

mcp-server-service.yaml

ingress.yaml (optional, with annotations placeholders)

configmap.yaml

secret.yaml (for OpenAI key / DB credentials)

postgresql.yaml or mysql.yaml (or dependency on Bitnami chart via requirements.yaml / Chart.yaml dependencies)

Environment-driven configuration (values for dev/stage/prod).

Root tooling:

docker-compose.dev.yaml (optional local dev)

Makefile (build, test, run, lint)

.devcontainer/ or basic dev instructions in README.md.

3. Backend – Detailed Requirements (Python + FastAPI)
3.1 Config & Settings

Use Pydantic settings:

OPENAI_API_KEY

LITELLM_MODEL_NAME (e.g. gpt-4.1 or similar)

DATABASE_URL (Postgres/MySQL URL)

K8S_MCP_SERVER_URL (endpoint for MCP server)

APP_ENV (dev, stage, prod)

AUTH_API_KEY (simple shared secret for now)

Expose health endpoints:

GET /healthz – basic health.

GET /readyz – DB + MCP connectivity check.

3.2 Database Schema (ORM Models)

Create models for:

User / Requester (simplified for now):

id, name, email (optional), created_at.

ClusterConfig:

id, name, environment (dev/stage/prod), description

kube_context_name or kubeconfig_ref

is_active, created_at, updated_at.

PolicyRule (least-privilege policies / guardrails):

id, name, description

scope (namespace, cluster)

env_restrictions (e.g., cannot delete in prod)

sensitive_resources (secrets, roles, etc.)

enforcement_mode (warn, block)

ServiceAccountRequest:

id

requester_id

cluster_id

environment

namespace

service_account_name

requested_permissions (JSON – list of apiGroups/resources/verbs)

final_permissions (JSON – after policy enforcement)

status (in_progress, awaiting_confirmation, completed, rejected)

ticket_id / change_id

justification

created_at, updated_at.

AuditRecord:

id

service_account_request_id

event_type (requested, clarified, confirmed, generated_yaml, applied_to_cluster, etc.)

payload (JSON)

created_at.

GeneratedManifest:

id

service_account_request_id

sa_yaml

role_yaml

rolebinding_yaml

clusterrole_yaml / clusterrolebinding_yaml (optional, nullable)

created_at.

Use Alembic migrations.

3.3 API Design

Implement REST endpoints (FastAPI routers), for example:

POST /api/service-accounts/request
Create a new request (initial high-level info).

GET /api/service-accounts/{request_id}
Fetch request + audit + manifests.

GET /api/service-accounts (with filters)
List requests (by status, user, cluster, etc.).

POST /api/service-accounts/{request_id}/chat
Message endpoint where the frontend sends user text, and backend:

Runs the agentic workflow (see section 4) to:

Ask follow-up questions,

Summarize,

Generate YAML when ready.

Returns assistant messages + current state (e.g. status, proposed_permissions, etc.).

POST /api/service-accounts/{request_id}/confirm
Mark the request as confirmed; trigger final manifest generation and optional MCP dry-run or apply.

POST /api/service-accounts/{request_id}/apply
Call MCP server to apply manifests to the target cluster (if allowed).

GET /api/audit
List audit records with filtering.

GET /api/policies / POST /api/policies
Admin CRUD for policy rules.

Secure APIs with a simple API key header (e.g., X-API-Key), with clear hooks to later extend to OIDC.

4. Agentic Workflow (Google ADK + LiteLLM + MCP)

Implement a workflow_service using Google ADK that orchestrates:

Conversation Agent:
Uses LiteLLM (pointed to OpenAI model) with a system prompt aligned to the SRE bot role:

Ask structured follow-up questions:

Owner/team

Namespace/cluster/environment

Purpose (read/write/admin)

Resource types and verbs

Sensitivity (secrets, prod, etc.)

Ticket/change ID, justification, expiry.

Enforce least privilege via reasoning.

Produce a final summary for confirmation.

RBAC Generator Tool:
A tool/function that:

Takes a structured permissions spec (resources + verbs + namespace + scope).

Generates Kubernetes YAML for:

ServiceAccount

Role / ClusterRole

RoleBinding / ClusterRoleBinding

Encodes best practices (no wildcards unless necessary, no silent escalation).

Policy Enforcement Tool:
Checks requested permissions against PolicyRule records:

For prod, block delete where policy says so.

Warn on secrets access.

Adjust or reject based on policy, returning explanation.

K8s MCP Tool (Client):
Calls MCP server to:

Validate that the target namespace/cluster exists.

Optionally perform a dry_run apply.

Optionally perform a real apply when user explicitly triggers it.

Audit Tool:
Records every step:

Question asked, answer given, policy decisions, YAML generation, apply/dry-run actions.

Design the workflow as a sequence of steps in ADK, with clear state transitions:

collect_requirements

refine_permissions

policy_check

summarize_for_confirmation

generate_manifests

optionally_apply_via_mcp

Ensure the workflow is idempotent and stateful per ServiceAccountRequest.

5. MCP K8s Server

Implement /mcp-k8s-server as a Python MCP server with tools:

list_namespaces(cluster_id)

list_resources(cluster_id, namespace, kind)

dry_run_manifest(cluster_id, manifest_yaml)

apply_manifest(cluster_id, manifest_yaml) (optional, flagged as privileged)

Use kubernetes Python client and support:

In-cluster config (when running in k8s).

External kubeconfig (for local dev).

Ensure robust error handling and descriptive error messages.

6. Frontend (React + TypeScript)
6.1 Pages / Views

Implement a minimal but clean UI:

Chat / Request Page

Chat panel on the left.

On the right:

Current request metadata (cluster, namespace, env, status).

Generated YAML tabs:

ServiceAccount

Role

RoleBinding

ClusterRole / ClusterRoleBinding (if any).

Buttons:

“Confirm spec & generate manifests”

“Dry-run in cluster”

“Apply to cluster” (only enabled after confirmation).

Audit & Requests List

Table of service account requests:

ID, requester, cluster, namespace, environment, status, created_at.

Click row → open the detailed view.

Admin / Config Page

Manage:

Cluster configs.

Policy rules.

LLM config (model name, etc.).

Simple forms with validation.

6.2 Client-Backend Contract

Create a typed API client (apiClient.ts) which:

Wraps Axios/fetch.

Handles X-API-Key.

Handles error reporting to the UI.

Use React Query (or similar) for data fetching and caching.

7. Helm Chart & K8s Deployment

Create a Helm chart under /deploy/helm with:

Values for:

Image repo/tag for backend, frontend, mcp server.

Database configuration (either internal Postgres/MySQL or external).

Ingress configuration (hostnames, TLS secret name).

Environment variables (OpenAI key via Secret).

Backend deployment:

Pod with env:

DATABASE_URL

OPENAI_API_KEY

LITELLM_MODEL_NAME

K8S_MCP_SERVER_URL

AUTH_API_KEY

Liveness/readiness probes on /healthz and /readyz.

Frontend deployment:

Serve built static React app via Nginx or a simple Node server.

Configurable base API URL via env or configmap.

MCP server deployment:

In-cluster config for Kubernetes API.

Service for backend to connect.

Database:

Either:

Include a basic Postgres/MySQL StatefulSet (for dev/demo), or

Provide clear values and placeholders for external DB.

Ensure all templates use values.yaml for environment-specific overrides.

8. Non-Functional Requirements & Best Practices

Security

No hardcoded secrets.

API key required for backend APIs.

Clear place to plug in OIDC / JWT in the future.

RBAC generation must respect least-privilege.

Observability

Basic logging in backend (structured logs).

Health and readiness endpoints.

Optional: basic Prometheus metrics hooks.

Code Quality

Type hints in Python.

ESLint + Prettier in React.

Use .env for local dev (not committed).

Basic unit tests (backend services, RBAC generator).

DX

README.md with:

Local dev instructions (backend, frontend, MCP server).

How to run DB migrations.

How to install Helm chart to a dev cluster.

Makefile targets:

make backend-dev

make frontend-dev

make mcp-dev

make helm-install

make helm-uninstall

make test.

9. What You (Cursor) Should Do

Generate all necessary code, config, and manifests to implement this app end to end.

Keep modules cohesive and well-named.

Add inline comments where design choices may not be obvious.

Use current stable best practices for:

FastAPI + SQLAlchemy + Alembic (or equivalent ORM stack),

React + TypeScript,

Helm templating conventions,

Kubernetes resource design.

When in doubt, choose secure, least-privilege defaults and keep the system easily extensible.

Use this specification as the authoritative source of truth while implementing and refactoring the project.
