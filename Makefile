# Variables
DOCKER_REGISTRY ?= 
IMAGE_TAG ?= latest
NAMESPACE ?= chatops
HELM_RELEASE ?= chatops
KIND_CLUSTER ?= chatops-test
BACKEND_IMAGE ?= chatops-backend:$(IMAGE_TAG)
FRONTEND_IMAGE ?= chatops-frontend:$(IMAGE_TAG)
MCP_IMAGE ?= chatops-mcp-server:$(IMAGE_TAG)

.PHONY: help backend-dev frontend-dev mcp-dev test lint migrate helm-install helm-uninstall helm-upgrade docker-build docker-build-backend docker-build-frontend docker-build-mcp docker-build-all docker-up docker-down port-forward-backend port-forward-frontend port-forward-all build build-backend build-frontend build-mcp build-all deploy deploy-dev deploy-prod deploy-all kind-load-images kind-load-backend kind-load-frontend kind-load-mcp kind-load-all check-prerequisites

help:
	@echo "ChatOps - Service Account Manager"
	@echo ""
	@echo "Development:"
	@echo "  backend-dev          - Run backend in development mode"
	@echo "  frontend-dev         - Run frontend in development mode"
	@echo "  mcp-dev              - Run MCP server in development mode"
	@echo ""
	@echo "Build:"
	@echo "  build                - Build all Docker images"
	@echo "  build-backend        - Build backend Docker image"
	@echo "  build-frontend       - Build frontend Docker image"
	@echo "  build-mcp            - Build MCP server Docker image"
	@echo "  build-all            - Build all images (alias for build)"
	@echo ""
	@echo "Deploy:"
	@echo "  deploy               - Build all and deploy to Kubernetes (dev)"
	@echo "  deploy-dev           - Deploy to development environment"
	@echo "  deploy-prod          - Deploy to production environment"
	@echo "  deploy-all           - Build all, load to kind, and deploy (dev)"
	@echo "  build-and-deploy     - Build all and deploy (alias for deploy-all)"
	@echo "  build-deploy         - Build all and deploy (alias for deploy-all)"
	@echo ""
	@echo "Helm:"
	@echo "  helm-install         - Install Helm chart (dev)"
	@echo "  helm-upgrade         - Upgrade Helm chart (dev)"
	@echo "  helm-uninstall       - Uninstall Helm chart"
	@echo ""
	@echo "Kind (Local K8s):"
	@echo "  kind-load-images     - Load all images to kind cluster"
	@echo "  kind-load-backend    - Load backend image to kind"
	@echo "  kind-load-frontend   - Load frontend image to kind"
	@echo "  kind-load-mcp        - Load MCP server image to kind"
	@echo "  kind-load-all        - Load all images to kind (alias)"
	@echo ""
	@echo "Testing & Maintenance:"
	@echo "  test                 - Run all tests"
	@echo "  lint                 - Run linters"
	@echo "  migrate              - Run database migrations"
	@echo "  check-prerequisites  - Check if required tools are installed"
	@echo ""
	@echo "Port Forwarding:"
	@echo "  port-forward-backend - Port-forward backend service (port 8000)"
	@echo "  port-forward-frontend - Port-forward frontend service (port 3000)"
	@echo "  port-forward-all     - Port-forward both frontend and backend"
	@echo ""
	@echo "Docker Compose:"
	@echo "  docker-build         - Build Docker images with docker-compose"
	@echo "  docker-up            - Start services with docker-compose"
	@echo "  docker-down          - Stop services with docker-compose"
	@echo ""
	@echo "Variables:"
	@echo "  IMAGE_TAG            - Docker image tag (default: latest)"
	@echo "  NAMESPACE            - Kubernetes namespace (default: chatops)"
	@echo "  HELM_RELEASE          - Helm release name (default: chatops)"
	@echo "  KIND_CLUSTER          - Kind cluster name (default: chatops-test)"

backend-dev:
	cd backend && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend-dev:
	cd frontend && npm run dev

mcp-dev:
	cd mcp-k8s-server && python main.py

test:
	pytest tests/ -v

lint:
	cd backend && flake8 app/ --max-line-length=120
	cd frontend && npm run lint

migrate:
	@echo "Running database migrations..."
	@if kubectl get namespace $(NAMESPACE) >/dev/null 2>&1; then \
		kubectl exec -n $(NAMESPACE) $$(kubectl get pods -n $(NAMESPACE) -l component=backend -o jsonpath='{.items[0].metadata.name}') -- alembic upgrade head || echo "Migration failed"; \
	else \
		cd backend && alembic upgrade head; \
	fi

migrate-create:
	cd backend && alembic revision --autogenerate -m "$(msg)"

# Build targets
build-backend:
	@echo "Building backend Docker image..."
	docker build -t $(BACKEND_IMAGE) ./backend

build-frontend:
	@echo "Building frontend Docker image..."
	docker build -t $(FRONTEND_IMAGE) ./frontend

build-mcp:
	@echo "Building MCP server Docker image..."
	docker build -t $(MCP_IMAGE) ./mcp-k8s-server

build-all: build-backend build-frontend build-mcp
	@echo "All images built successfully!"

build: build-all

# Kind image loading targets
kind-load-backend:
	@echo "Loading backend image to kind cluster..."
	kind load docker-image $(BACKEND_IMAGE) --name $(KIND_CLUSTER)

kind-load-frontend:
	@echo "Loading frontend image to kind cluster..."
	kind load docker-image $(FRONTEND_IMAGE) --name $(KIND_CLUSTER)

kind-load-mcp:
	@echo "Loading MCP server image to kind cluster..."
	kind load docker-image $(MCP_IMAGE) --name $(KIND_CLUSTER)

kind-load-all: kind-load-backend kind-load-frontend kind-load-mcp
	@echo "All images loaded to kind cluster!"

kind-load-images: kind-load-all

# Deploy targets
deploy-all: check-prerequisites build-all kind-load-all helm-upgrade
	@echo "Waiting for pods to be ready..."
	@kubectl wait --for=condition=ready pod -l component=backend -n $(NAMESPACE) --timeout=120s || true
	@echo "Running database migrations..."
	@kubectl exec -n $(NAMESPACE) $$(kubectl get pods -n $(NAMESPACE) -l component=backend -o jsonpath='{.items[0].metadata.name}') -- alembic upgrade head || echo "Migration failed, check logs"
	@echo ""
	@echo "Deployment complete!"
	@echo "Backend: http://localhost:8000 (use 'make port-forward-backend')"
	@echo "Frontend: http://localhost:3000 (use 'make port-forward-frontend')"

deploy: deploy-all

# Convenience target: build and deploy everything in one command
build-and-deploy: deploy-all

build-deploy: deploy-all

deploy-dev: build-all kind-load-all
	@echo "Deploying to development environment..."
	helm upgrade --install $(HELM_RELEASE) deploy/helm/ \
		-f deploy/helm/values-dev.yaml \
		--namespace $(NAMESPACE) \
		--create-namespace \
		--set secrets.openaiApiKey="$(OPENAI_API_KEY)" \
		--set secrets.authApiKey="$(AUTH_API_KEY)" \
		--set secrets.databasePassword="$(DB_PASSWORD)" \
		--wait --timeout=5m
	@echo "Running database migrations..."
	@kubectl wait --for=condition=ready pod -l component=backend -n $(NAMESPACE) --timeout=60s || true
	@kubectl exec -n $(NAMESPACE) $$(kubectl get pods -n $(NAMESPACE) -l component=backend -o jsonpath='{.items[0].metadata.name}') -- alembic upgrade head || echo "Migration failed, check logs"
	@echo "Development deployment complete!"

deploy-prod: build-all
	@echo "Deploying to production environment..."
	@echo "WARNING: This will deploy to production!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		helm upgrade --install $(HELM_RELEASE) deploy/helm/ \
			-f deploy/helm/values-prod.yaml \
			--namespace $(NAMESPACE) \
			--create-namespace \
			--set secrets.openaiApiKey="$(OPENAI_API_KEY)" \
			--set secrets.authApiKey="$(AUTH_API_KEY)" \
			--set secrets.databasePassword="$(DB_PASSWORD)" \
			--wait --timeout=10m; \
		echo "Production deployment complete!"; \
	else \
		echo "Deployment cancelled."; \
	fi

# Helm targets
helm-install:
	@echo "Installing Helm chart..."
	helm install $(HELM_RELEASE) deploy/helm/ \
		-f deploy/helm/values-dev.yaml \
		--namespace $(NAMESPACE) \
		--create-namespace

helm-upgrade:
	@echo "Upgrading Helm chart..."
	helm upgrade --install $(HELM_RELEASE) deploy/helm/ \
		-f deploy/helm/values-dev.yaml \
		--namespace $(NAMESPACE) \
		--create-namespace \
		--reuse-values

helm-uninstall:
	@echo "Uninstalling Helm chart..."
	helm uninstall $(HELM_RELEASE) --namespace $(NAMESPACE)

# Prerequisites check
check-prerequisites:
	@echo "Checking prerequisites..."
	@command -v docker >/dev/null 2>&1 || { echo "Error: docker is required but not installed."; exit 1; }
	@command -v kubectl >/dev/null 2>&1 || { echo "Error: kubectl is required but not installed."; exit 1; }
	@command -v helm >/dev/null 2>&1 || { echo "Error: helm is required but not installed."; exit 1; }
	@command -v kind >/dev/null 2>&1 || { echo "Warning: kind is not installed (required for local deployment)."; }
	@echo "All prerequisites met!"

# Docker Compose targets
docker-build:
	docker-compose -f docker-compose.dev.yaml build

docker-up:
	docker-compose -f docker-compose.dev.yaml up -d

docker-down:
	docker-compose -f docker-compose.dev.yaml down

port-forward-backend:
	@echo "Port-forwarding backend service to localhost:8000..."
	@kubectl port-forward -n chatops svc/chatops-backend 8000:8000

port-forward-frontend:
	@echo "Port-forwarding frontend service to localhost:3000..."
	@kubectl port-forward -n chatops svc/chatops-frontend 3000:80

port-forward-all:
	@echo "Port-forwarding both frontend and backend services..."
	@echo "Backend: http://localhost:8000"
	@echo "Frontend: http://localhost:3000"
	@echo "Press Ctrl+C to stop all port-forwards"
	@kubectl port-forward -n chatops svc/chatops-backend 8000:8000 & \
	BACKEND_PID=$$!; \
	kubectl port-forward -n chatops svc/chatops-frontend 3000:80 & \
	FRONTEND_PID=$$!; \
	trap 'kill $$BACKEND_PID $$FRONTEND_PID 2>/dev/null; exit' INT TERM; \
	wait

