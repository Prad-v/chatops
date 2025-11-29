# Tests

This directory contains all test suites for the ChatOps application.

## Structure

- `backend/` - Backend unit and integration tests
- `integration/` - End-to-end integration tests
- `mcp-server/` - MCP server tests

## Running Tests

### All Tests
```bash
pytest tests/ -v
```

### Backend Tests
```bash
pytest tests/backend/ -v
```

### Integration Tests
```bash
pytest tests/integration/ -v
```

### MCP Server Tests
```bash
pytest tests/mcp-server/ -v
```

## Test Requirements

Tests require:
- Python 3.11+
- pytest
- Test database (PostgreSQL)
- Mock Kubernetes cluster for MCP tests

## CI Integration

Tests are automatically run in CI/CD pipeline on every commit.

