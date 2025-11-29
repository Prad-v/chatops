# Development Guide

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker and Docker Compose
- PostgreSQL (or use Docker Compose)
- Kubernetes cluster (for MCP server testing)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd chatops
```

2. Set up backend:
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. Set up frontend:
```bash
cd frontend
npm install
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. Start database:
```bash
docker-compose -f docker-compose.dev.yaml up -d postgres
```

6. Run migrations:
```bash
cd backend
alembic upgrade head
```

## Development Workflow

### Backend Development

1. Start backend server:
```bash
make backend-dev
# Or
cd backend
uvicorn app.main:app --reload
```

2. Run tests:
```bash
pytest tests/backend/ -v
```

3. Create migration:
```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### Frontend Development

1. Start frontend dev server:
```bash
make frontend-dev
# Or
cd frontend
npm run dev
```

2. Run linter:
```bash
cd frontend
npm run lint
```

### MCP Server Development

1. Start MCP server:
```bash
make mcp-dev
# Or
cd mcp-k8s-server
python main.py
```

2. Test MCP tools:
```bash
curl -X POST http://localhost:8080/mcp/tools/list_namespaces \
  -H "Content-Type: application/json" \
  -d '{"cluster_id": "default"}'
```

## Code Structure

### Backend

```
backend/
├── app/
│   ├── main.py              # FastAPI app entrypoint
│   ├── config.py            # Configuration
│   ├── models/              # SQLAlchemy models
│   ├── schemas/             # Pydantic schemas
│   ├── routes/              # API routes
│   ├── services/            # Business logic
│   ├── db/                  # Database setup
│   └── security/            # Authentication
├── alembic.ini              # Alembic config
└── requirements.txt         # Dependencies
```

### Frontend

```
frontend/
├── src/
│   ├── App.tsx              # Main app component
│   ├── components/          # React components
│   ├── pages/               # Page components
│   ├── hooks/               # React hooks
│   ├── services/            # API client
│   └── types/               # TypeScript types
├── package.json
└── vite.config.ts
```

### MCP Server

```
mcp-k8s-server/
├── main.py                  # MCP server entrypoint
├── mcp_tools.py             # MCP tool definitions
├── k8s_client.py            # Kubernetes client
└── requirements.txt
```

## Testing

### Running Tests

```bash
# All tests
pytest tests/ -v

# Backend tests
pytest tests/backend/ -v

# Integration tests
pytest tests/integration/ -v

# MCP server tests
pytest tests/mcp-server/ -v
```

### Writing Tests

- Unit tests: Test individual functions/classes
- Integration tests: Test API endpoints
- Use fixtures from `tests/conftest.py`

## Code Quality

### Python

- Use type hints
- Follow PEP 8
- Run linter: `flake8 app/ --max-line-length=120`
- Format code: `black app/`

### TypeScript

- Use strict mode
- Follow ESLint rules
- Run linter: `npm run lint`

## Git Workflow

1. Create feature branch:
```bash
git checkout -b feature/your-feature
```

2. Make changes and commit:
```bash
git add .
git commit -m "Description of changes"
```

3. Push and create PR:
```bash
git push origin feature/your-feature
```

## Debugging

### Backend

- Use FastAPI's automatic docs: http://localhost:8000/docs
- Check logs: `kubectl logs <pod-name>`
- Use debugger: Set breakpoints in IDE

### Frontend

- Use browser DevTools
- Check React Query DevTools
- Check network requests in DevTools

### Database

- Connect to database:
```bash
kubectl port-forward svc/chatops-postgresql 5432:5432
psql -h localhost -U postgres -d chatops
```

## Common Tasks

### Add New API Endpoint

1. Create schema in `app/schemas/`
2. Add route in `app/routes/`
3. Implement service logic in `app/services/`
4. Add tests in `tests/`

### Add New Database Model

1. Create model in `app/models/`
2. Create migration: `alembic revision --autogenerate -m "description"`
3. Apply migration: `alembic upgrade head`

### Add New Frontend Component

1. Create component in `frontend/src/components/`
2. Add to page in `frontend/src/pages/`
3. Add TypeScript types if needed

## Troubleshooting

### Database Connection Issues
- Check DATABASE_URL in .env
- Verify PostgreSQL is running
- Check network connectivity

### API Key Issues
- Verify AUTH_API_KEY is set correctly
- Check X-API-Key header in requests

### Kubernetes Issues
- Verify kubeconfig is configured
- Check RBAC permissions for MCP server
- Verify in-cluster config if running in Kubernetes

