# API Documentation

## Base URL

- Local: `http://localhost:8000`
- Production: Configured via Helm values

## Authentication

All API endpoints require the `X-API-Key` header:

```
X-API-Key: your-api-key-here
```

## Endpoints

### Health Checks

#### GET /healthz
Basic health check.

**Response:**
```json
{
  "status": "healthy"
}
```

#### GET /readyz
Readiness check (verifies database and MCP server connectivity).

**Response:**
```json
{
  "status": "ready"
}
```

### Service Account Requests

#### POST /api/service-accounts/request
Create a new service account request.

**Request Body:**
```json
{
  "requester_id": 1,
  "cluster_id": 1,
  "environment": "dev",
  "namespace": "default",
  "service_account_name": "my-sa",
  "ticket_id": "TICKET-123",
  "justification": "Need access for CI/CD pipeline"
}
```

**Response:**
```json
{
  "id": 1,
  "requester_id": 1,
  "cluster_id": 1,
  "environment": "dev",
  "namespace": "default",
  "service_account_name": "my-sa",
  "status": "in_progress",
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### GET /api/service-accounts/{request_id}
Get a service account request by ID.

#### GET /api/service-accounts
List service account requests with optional filters.

**Query Parameters:**
- `status`: Filter by status
- `cluster_id`: Filter by cluster
- `environment`: Filter by environment

#### POST /api/service-accounts/{request_id}/chat
Send a chat message to the workflow.

**Request Body:**
```json
{
  "message": "I need read access to pods in the default namespace"
}
```

**Response:**
```json
{
  "message": "I understand you need read access to pods...",
  "state": "collect_requirements",
  "request_id": 1
}
```

#### POST /api/service-accounts/{request_id}/confirm
Confirm request and generate manifests.

**Response:**
```json
{
  "sa_yaml": "apiVersion: v1\nkind: ServiceAccount\n...",
  "role_yaml": "apiVersion: rbac.authorization.k8s.io/v1\n...",
  "rolebinding_yaml": "..."
}
```

#### POST /api/service-accounts/{request_id}/apply
Apply manifests to cluster via MCP.

**Request Body:**
```json
{
  "cluster_id": "default",
  "dry_run": true
}
```

### Audit

#### GET /api/audit
List audit records with filtering.

**Query Parameters:**
- `request_id`: Filter by request ID
- `event_type`: Filter by event type
- `page`: Page number (default: 1)
- `page_size`: Page size (default: 50, max: 100)

### Policies

#### GET /api/policies
List all policy rules.

#### POST /api/policies
Create a new policy rule.

#### GET /api/policies/{policy_id}
Get a policy rule by ID.

#### PUT /api/policies/{policy_id}
Update a policy rule.

#### DELETE /api/policies/{policy_id}
Delete a policy rule.

### Clusters

#### GET /api/clusters
List all cluster configurations.

#### POST /api/clusters
Create a new cluster configuration.

#### GET /api/clusters/{cluster_id}
Get a cluster configuration by ID.

#### PUT /api/clusters/{cluster_id}
Update a cluster configuration.

#### DELETE /api/clusters/{cluster_id}
Delete a cluster configuration.

## Error Responses

All errors follow this format:

```json
{
  "detail": "Error message"
}
```

**Status Codes:**
- `200`: Success
- `201`: Created
- `400`: Bad Request
- `401`: Unauthorized
- `403`: Forbidden
- `404`: Not Found
- `500`: Internal Server Error
- `503`: Service Unavailable

