.PHONY: help backend-dev frontend-dev mcp-dev test lint migrate helm-install helm-uninstall docker-build docker-up docker-down port-forward-backend port-forward-frontend port-forward-all

help:
	@echo "Available targets:"
	@echo "  backend-dev          - Run backend in development mode"
	@echo "  frontend-dev         - Run frontend in development mode"
	@echo "  mcp-dev              - Run MCP server in development mode"
	@echo "  test                 - Run all tests"
	@echo "  lint                 - Run linters"
	@echo "  migrate              - Run database migrations"
	@echo "  helm-install         - Install Helm chart"
	@echo "  helm-uninstall       - Uninstall Helm chart"
	@echo "  docker-build         - Build Docker images"
	@echo "  docker-up            - Start services with docker-compose"
	@echo "  docker-down          - Stop services with docker-compose"
	@echo "  port-forward-backend - Port-forward backend service (port 8000)"
	@echo "  port-forward-frontend - Port-forward frontend service (port 3000)"
	@echo "  port-forward-all     - Port-forward both frontend and backend"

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
	cd backend && alembic upgrade head

migrate-create:
	cd backend && alembic revision --autogenerate -m "$(msg)"

helm-install:
	helm install chatops deploy/helm/ -f deploy/helm/values-dev.yaml

helm-uninstall:
	helm uninstall chatops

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

