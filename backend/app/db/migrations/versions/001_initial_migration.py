"""Initial migration

Revision ID: 001
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
    op.create_index(op.f('ix_users_name'), 'users', ['name'], unique=False)
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=False)

    # Create cluster_configs table
    op.create_table(
        'cluster_configs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('environment', sa.String(length=50), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('kube_context_name', sa.String(length=255), nullable=True),
        sa.Column('kubeconfig_ref', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    op.create_index(op.f('ix_cluster_configs_id'), 'cluster_configs', ['id'], unique=False)
    op.create_index(op.f('ix_cluster_configs_name'), 'cluster_configs', ['name'], unique=False)
    op.create_index(op.f('ix_cluster_configs_environment'), 'cluster_configs', ['environment'], unique=False)

    # Create policy_rules table
    op.create_table(
        'policy_rules',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('scope', sa.String(length=50), nullable=False),
        sa.Column('env_restrictions', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('sensitive_resources', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('enforcement_mode', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    op.create_index(op.f('ix_policy_rules_id'), 'policy_rules', ['id'], unique=False)
    op.create_index(op.f('ix_policy_rules_name'), 'policy_rules', ['name'], unique=False)

    # Create service_account_requests table
    op.create_table(
        'service_account_requests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('requester_id', sa.Integer(), nullable=False),
        sa.Column('cluster_id', sa.Integer(), nullable=False),
        sa.Column('environment', sa.String(length=50), nullable=False),
        sa.Column('namespace', sa.String(length=255), nullable=False),
        sa.Column('service_account_name', sa.String(length=255), nullable=False),
        sa.Column('requested_permissions', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('final_permissions', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('ticket_id', sa.String(length=255), nullable=True),
        sa.Column('change_id', sa.String(length=255), nullable=True),
        sa.Column('justification', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['cluster_id'], ['cluster_configs.id'], ),
        sa.ForeignKeyConstraint(['requester_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_service_account_requests_id'), 'service_account_requests', ['id'], unique=False)
    op.create_index(op.f('ix_service_account_requests_requester_id'), 'service_account_requests', ['requester_id'], unique=False)
    op.create_index(op.f('ix_service_account_requests_cluster_id'), 'service_account_requests', ['cluster_id'], unique=False)
    op.create_index(op.f('ix_service_account_requests_environment'), 'service_account_requests', ['environment'], unique=False)
    op.create_index(op.f('ix_service_account_requests_namespace'), 'service_account_requests', ['namespace'], unique=False)
    op.create_index(op.f('ix_service_account_requests_status'), 'service_account_requests', ['status'], unique=False)
    op.create_index(op.f('ix_service_account_requests_ticket_id'), 'service_account_requests', ['ticket_id'], unique=False)

    # Create audit_records table
    op.create_table(
        'audit_records',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('service_account_request_id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('payload', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['service_account_request_id'], ['service_account_requests.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_audit_records_id'), 'audit_records', ['id'], unique=False)
    op.create_index(op.f('ix_audit_records_service_account_request_id'), 'audit_records', ['service_account_request_id'], unique=False)
    op.create_index(op.f('ix_audit_records_event_type'), 'audit_records', ['event_type'], unique=False)
    op.create_index(op.f('ix_audit_records_created_at'), 'audit_records', ['created_at'], unique=False)

    # Create generated_manifests table
    op.create_table(
        'generated_manifests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('service_account_request_id', sa.Integer(), nullable=False),
        sa.Column('sa_yaml', sa.Text(), nullable=False),
        sa.Column('role_yaml', sa.Text(), nullable=True),
        sa.Column('rolebinding_yaml', sa.Text(), nullable=True),
        sa.Column('clusterrole_yaml', sa.Text(), nullable=True),
        sa.Column('clusterrolebinding_yaml', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['service_account_request_id'], ['service_account_requests.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('service_account_request_id')
    )
    op.create_index(op.f('ix_generated_manifests_id'), 'generated_manifests', ['id'], unique=False)
    op.create_index(op.f('ix_generated_manifests_service_account_request_id'), 'generated_manifests', ['service_account_request_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_generated_manifests_service_account_request_id'), table_name='generated_manifests')
    op.drop_index(op.f('ix_generated_manifests_id'), table_name='generated_manifests')
    op.drop_table('generated_manifests')
    op.drop_index(op.f('ix_audit_records_created_at'), table_name='audit_records')
    op.drop_index(op.f('ix_audit_records_event_type'), table_name='audit_records')
    op.drop_index(op.f('ix_audit_records_service_account_request_id'), table_name='audit_records')
    op.drop_index(op.f('ix_audit_records_id'), table_name='audit_records')
    op.drop_table('audit_records')
    op.drop_index(op.f('ix_service_account_requests_ticket_id'), table_name='service_account_requests')
    op.drop_index(op.f('ix_service_account_requests_status'), table_name='service_account_requests')
    op.drop_index(op.f('ix_service_account_requests_namespace'), table_name='service_account_requests')
    op.drop_index(op.f('ix_service_account_requests_environment'), table_name='service_account_requests')
    op.drop_index(op.f('ix_service_account_requests_cluster_id'), table_name='service_account_requests')
    op.drop_index(op.f('ix_service_account_requests_requester_id'), table_name='service_account_requests')
    op.drop_index(op.f('ix_service_account_requests_id'), table_name='service_account_requests')
    op.drop_table('service_account_requests')
    op.drop_index(op.f('ix_policy_rules_name'), table_name='policy_rules')
    op.drop_index(op.f('ix_policy_rules_id'), table_name='policy_rules')
    op.drop_table('policy_rules')
    op.drop_index(op.f('ix_cluster_configs_environment'), table_name='cluster_configs')
    op.drop_index(op.f('ix_cluster_configs_name'), table_name='cluster_configs')
    op.drop_index(op.f('ix_cluster_configs_id'), table_name='cluster_configs')
    op.drop_table('cluster_configs')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_index(op.f('ix_users_name'), table_name='users')
    op.drop_index(op.f('ix_users_id'), table_name='users')
    op.drop_table('users')

