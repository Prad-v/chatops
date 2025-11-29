# Deployment Guide

## Prerequisites

- Kubernetes cluster (1.24+)
- Helm 3.x
- kubectl configured
- Docker (for building images)

## Local Development

### Using Docker Compose

1. Copy environment file:
```bash
cp .env.example .env
# Edit .env with your configuration
```

2. Start services:
```bash
make docker-up
```

3. Access services:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Manual Setup

1. Start PostgreSQL:
```bash
docker-compose -f docker-compose.dev.yaml up -d postgres
```

2. Run migrations:
```bash
make migrate
```

3. Start backend:
```bash
make backend-dev
```

4. Start frontend (in another terminal):
```bash
make frontend-dev
```

5. Start MCP server (in another terminal):
```bash
make mcp-dev
```

## Kubernetes Deployment

### Build Images

Build Docker images for all services:

```bash
# Backend
docker build -t chatops-backend:latest ./backend

# Frontend
docker build -t chatops-frontend:latest ./frontend

# MCP Server
docker build -t chatops-mcp-server:latest ./mcp-k8s-server
```

Push to your container registry:

```bash
docker tag chatops-backend:latest your-registry/chatops-backend:latest
docker push your-registry/chatops-backend:latest
# Repeat for frontend and mcp-server
```

### Configure Helm Values

1. Update `deploy/helm/values.yaml` or use environment-specific overrides:
   - `deploy/helm/values-dev.yaml` for development
   - `deploy/helm/values-prod.yaml` for production

2. Set secrets:
```bash
# Encode secrets (base64)
echo -n "your-openai-api-key" | base64
echo -n "your-auth-api-key" | base64
echo -n "your-db-password" | base64

# Update deploy/helm/values.yaml with encoded values
```

### Install Helm Chart

#### Development
```bash
helm install chatops deploy/helm/ -f deploy/helm/values-dev.yaml \
  --set secrets.openaiApiKey=<base64-encoded> \
  --set secrets.authApiKey=<base64-encoded> \
  --set secrets.databasePassword=<base64-encoded>
```

#### Production
```bash
helm install chatops deploy/helm/ -f deploy/helm/values-prod.yaml \
  --set secrets.openaiApiKey=<base64-encoded> \
  --set secrets.authApiKey=<base64-encoded> \
  --set secrets.databasePassword=<base64-encoded> \
  --namespace chatops --create-namespace
```

### Run Migrations

After deployment, run database migrations:

```bash
# Get backend pod name
kubectl get pods -l component=backend

# Run migrations
kubectl exec -it <backend-pod-name> -- alembic upgrade head
```

### Verify Deployment

```bash
# Check pods
kubectl get pods

# Check services
kubectl get services

# Check ingress
kubectl get ingress
```

### Uninstall

```bash
helm uninstall chatops
```

## Environment-Specific Configuration

### Development
- Single replica per service
- Lower resource limits
- Ingress enabled for easy access

### Production
- Multiple replicas for high availability
- Higher resource limits
- TLS-enabled ingress
- Persistent storage for PostgreSQL

## Troubleshooting

### Backend not starting
- Check database connectivity
- Verify secrets are set correctly
- Check logs: `kubectl logs <backend-pod-name>`

### Frontend not loading
- Verify backend API URL is correct
- Check ingress configuration
- Check frontend pod logs

### MCP server errors
- Verify Kubernetes RBAC permissions
- Check service account configuration
- Verify in-cluster config is working

## Scaling

To scale services:

```bash
# Scale backend
kubectl scale deployment chatops-backend --replicas=3

# Scale frontend
kubectl scale deployment chatops-frontend --replicas=3
```

Or update Helm values and upgrade:

```bash
helm upgrade chatops deploy/helm/ -f deploy/helm/values-prod.yaml \
  --set backend.replicaCount=3
```

