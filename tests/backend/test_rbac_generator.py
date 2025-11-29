"""Unit tests for RBAC generator service."""
import pytest
from app.services.rbac_generator import RBACGenerator


def test_generate_service_account():
    """Test ServiceAccount YAML generation."""
    sa_yaml = RBACGenerator.generate_service_account(
        name="test-sa",
        namespace="default",
        owner="test-team",
        environment="dev",
    )
    
    assert "kind: ServiceAccount" in sa_yaml
    assert "name: test-sa" in sa_yaml
    assert "namespace: default" in sa_yaml


def test_generate_role():
    """Test Role YAML generation."""
    rules = [
        {
            "apiGroups": [""],
            "resources": ["pods"],
            "verbs": ["get", "list", "watch"],
        }
    ]
    
    role_yaml = RBACGenerator.generate_role(
        name="test-role",
        namespace="default",
        rules=rules,
    )
    
    assert "kind: Role" in role_yaml
    assert "name: test-role" in role_yaml


def test_generate_all_manifests():
    """Test generating all manifests."""
    permissions = [
        {
            "apiGroups": [""],
            "resources": ["pods"],
            "verbs": ["get", "list"],
        }
    ]
    
    manifests = RBACGenerator.generate_all_manifests(
        service_account_name="test-sa",
        namespace="default",
        permissions=permissions,
        is_cluster_scoped=False,
    )
    
    assert "sa_yaml" in manifests
    assert "role_yaml" in manifests
    assert "rolebinding_yaml" in manifests

