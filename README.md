# ChatOps - Service Account Manager

A production-grade SRE Assistant ChatOps application for managing Kubernetes service accounts and RBAC policies with AI-powered workflows.

## Features

- **AI-Powered Workflows**: Google ADK-based agentic workflows for intelligent service account creation
- **MCP Integration**: Model Context Protocol server for Kubernetes API access
- **Policy Enforcement**: Least-privilege RBAC generation with policy validation
- **Audit Trail**: Complete audit logging for all service account operations
- **Modern UI**: React + TypeScript frontend with chat interface
- **Kubernetes Native**: Full Helm chart deployment for production

## Architecture

- **Backend**: FastAPI with Google ADK workflow orchestration, LiteLLM integration
- **MCP K8s Server**: Python MCP server exposing Kubernetes API tools
- **Frontend**: React + TypeScript SPA
- **Database**: PostgreSQL with SQLAlchemy ORM

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Node.js 18+
- Kubernetes cluster (for MCP server)
- OpenAI API key

### Local Development

1. Clone the repository:
```bash
git clone <repository-url>
cd chatops
```

2. Copy environment file:
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Start services with Docker Compose:
```bash
make docker-up
```

Or start services individually:
```bash
# Start database
docker-compose -f docker-compose.dev.yaml up -d postgres

# Run migrations
make migrate

# Start backend
make backend-dev

# Start frontend (in another terminal)
make frontend-dev

# Start MCP server (in another terminal)
make mcp-dev
```

4. Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Database Migrations

Create a new migration:
```bash
make migrate-create msg="description of changes"
```

Apply migrations:
```bash
make migrate
```

## Testing

Run all tests:
```bash
make test
```

Run specific test suites:
```bash
pytest tests/backend/
pytest tests/integration/
pytest tests/mcp-server/
```

## Deployment

### Using Helm

1. Install the Helm chart:
```bash
make helm-install
```

2. Uninstall:
```bash
make helm-uninstall
```

### Configuration

Edit `deploy/helm/values.yaml` or use environment-specific overrides:
- `deploy/helm/values-dev.yaml` for development
- `deploy/helm/values-prod.yaml` for production

## Development

### Project Structure

```
chatops/
├── backend/          # FastAPI backend
├── mcp-k8s-server/   # MCP Kubernetes server
├── frontend/         # React frontend
├── deploy/helm/      # Helm charts
└── tests/            # Test suites
```

### Code Quality

Run linters:
```bash
make lint
```

## Documentation

- [Architecture](./docs/architecture.md)
- [API Documentation](./docs/api.md)
- [Deployment Guide](./docs/deployment.md)
- [Development Guide](./docs/development.md)

## License

[Add your license here]

