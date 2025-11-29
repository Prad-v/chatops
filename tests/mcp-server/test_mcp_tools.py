"""Tests for MCP server tools."""
import pytest
from unittest.mock import Mock, patch
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../mcp-k8s-server'))

from mcp_tools import MCPTools
from k8s_client import K8sClient


def test_list_namespaces():
    """Test list_namespaces tool."""
    # Mock Kubernetes client
    mock_k8s_client = Mock(spec=K8sClient)
    mock_k8s_client.list_namespaces.return_value = [
        {"name": "default", "status": "Active"},
    ]
    
    tools = MCPTools(mock_k8s_client)
    result = tools.list_namespaces("test-cluster")
    
    assert result["success"] is True
    assert "namespaces" in result


def test_dry_run_manifest():
    """Test dry_run_manifest tool."""
    mock_k8s_client = Mock(spec=K8sClient)
    mock_k8s_client.dry_run_apply.return_value = {
        "success": True,
        "results": [],
    }
    
    tools = MCPTools(mock_k8s_client)
    result = tools.dry_run_manifest("test-cluster", "apiVersion: v1\nkind: ServiceAccount")
    
    assert result["success"] is True

