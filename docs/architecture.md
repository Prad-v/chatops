# Architecture Documentation

## Overview

The ChatOps Service Account Manager is a production-grade SRE Assistant application for managing Kubernetes service accounts and RBAC policies with AI-powered workflows.

**For detailed ADK architecture and code flow documentation, see:**
- [ADK Architecture Documentation](./adk-architecture.md) - Multi-agent system architecture
- [ADK Code Flow Documentation](./adk-code-flow.md) - Detailed code flow diagrams

## System Architecture

```
┌─────────────┐
│   Frontend  │ (React + TypeScript)
│   (Port 80) │
└──────┬──────┘
       │
       │ HTTP/REST
       │
┌──────▼──────┐
│   Backend   │ (FastAPI + Python)
│  (Port 8000)│
└──────┬──────┘
       │
       ├─────────────┐
       │             │
┌──────▼──────┐ ┌───▼────────┐
│  PostgreSQL │ │ MCP Server │
│  (Port 5432)│ │ (Port 8080)│
└─────────────┘ └─────┬───────┘
                      │
                      │ Kubernetes API
                      │
              ┌───────▼───────┐
              │   Kubernetes   │
              │     Cluster    │
              └────────────────┘
```

## Components

### Backend Service

- **Framework**: FastAPI
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Workflow Engine**: State machine-based workflow (Google ADK pattern)
- **LLM Integration**: LiteLLM with OpenAI
- **Authentication**: API key-based (X-API-Key header)

### MCP K8s Server

- **Purpose**: Expose Kubernetes API operations via MCP protocol
- **Protocol**: HTTP REST with SSE/WebSocket support
- **Tools**: list_namespaces, list_resources, dry_run_manifest, apply_manifest
- **Authentication**: In-cluster config or kubeconfig

### Frontend Application

- **Framework**: React + TypeScript
- **UI Library**: Material-UI
- **State Management**: React Query
- **Routing**: React Router

### Database

- **Type**: PostgreSQL
- **ORM**: SQLAlchemy
- **Migrations**: Alembic

## Data Flow

1. **Request Creation**: User creates a service account request via frontend
2. **Workflow Initiation**: Backend workflow service processes the request
3. **LLM Interaction**: LiteLLM service asks clarifying questions
4. **Policy Enforcement**: Policy service validates permissions
5. **Manifest Generation**: RBAC generator creates Kubernetes YAML
6. **MCP Integration**: MCP client communicates with MCP server for cluster operations
7. **Audit Logging**: All operations are logged to audit records

## Security

- API key authentication for backend APIs
- Least-privilege RBAC generation
- Policy enforcement with warn/block modes
- Audit trail for all operations
- Secure secret management via Kubernetes Secrets

## Deployment

- **Local**: Docker Compose
- **Production**: Kubernetes with Helm charts
- **Environments**: Dev, Stage, Prod (via Helm values)

