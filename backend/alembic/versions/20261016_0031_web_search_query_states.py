"""新增 Web 搜尋狀態與執行紀錄

Revision ID: 20261016_0031
Revises: 20261013_0030
Create Date: 2026-10-16 16:30:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = '20261016_0031'
down_revision: str | None = '20261013_0030'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _table_exists(table_name: str) -> bool:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return table_name in inspector.get_table_names()


def _id_type() -> sa.types.TypeEngine:
    bind = op.get_bind()
    if str(bind.dialect.name or '').lower() == 'postgresql':
        return postgresql.UUID(as_uuid=False)
    return sa.String(length=36)


def upgrade() -> None:
    id_type = _id_type()

    if not _table_exists('web_search_query_states'):
        op.create_table(
            'web_search_query_states',
            sa.Column('id', id_type, nullable=False),
            sa.Column('user_id', id_type, nullable=True),
            sa.Column('fingerprint', sa.String(length=128), nullable=False),
            sa.Column('query_payload', sa.JSON(), nullable=True),
            sa.Column('keywords', sa.JSON(), nullable=True),
            sa.Column('operator', sa.String(length=8), nullable=False, server_default=sa.text("'AND'")),
            sa.Column('sort', sa.String(length=20), nullable=False, server_default=sa.text("'relevance'")),
            sa.Column('time_range', sa.String(length=20), nullable=False, server_default=sa.text("'30d'")),
            sa.Column('include_domains', sa.JSON(), nullable=True),
            sa.Column('page_size', sa.Integer(), nullable=False, server_default=sa.text('5')),
            sa.Column('offset_next', sa.Integer(), nullable=False, server_default=sa.text('0')),
            sa.Column('cursor', sa.String(length=1024), nullable=True),
            sa.Column('has_more', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('version', sa.Integer(), nullable=False, server_default=sa.text('1')),
            sa.Column('expires_at', sa.DateTime(), nullable=True),
            sa.Column('last_executed_at', sa.DateTime(), nullable=True),
            sa.Column('last_success_at', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('user_id', 'fingerprint', name='uq_web_search_query_state_user_fingerprint'),
        )
        op.create_index('ix_web_search_query_states_user_id', 'web_search_query_states', ['user_id'])
        op.create_index('ix_web_search_query_states_expires_at', 'web_search_query_states', ['expires_at'])

    if not _table_exists('web_search_execution_logs'):
        op.create_table(
            'web_search_execution_logs',
            sa.Column('id', id_type, nullable=False),
            sa.Column('query_state_id', id_type, nullable=True),
            sa.Column('user_id', id_type, nullable=True),
            sa.Column('source_name', sa.String(length=120), nullable=False),
            sa.Column('mcp_tool_name', sa.String(length=120), nullable=False),
            sa.Column('request_payload', sa.JSON(), nullable=True),
            sa.Column('result_summary', sa.JSON(), nullable=True),
            sa.Column('success', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('error_code', sa.String(length=80), nullable=True),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('duration_ms', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['query_state_id'], ['web_search_query_states.id']),
            sa.ForeignKeyConstraint(['user_id'], ['users.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_web_search_execution_logs_query_state_id', 'web_search_execution_logs', ['query_state_id'])
        op.create_index('ix_web_search_execution_logs_created_at', 'web_search_execution_logs', ['created_at'])


def downgrade() -> None:
    if _table_exists('web_search_execution_logs'):
        op.drop_index('ix_web_search_execution_logs_created_at', table_name='web_search_execution_logs')
        op.drop_index('ix_web_search_execution_logs_query_state_id', table_name='web_search_execution_logs')
        op.drop_table('web_search_execution_logs')

    if _table_exists('web_search_query_states'):
        op.drop_index('ix_web_search_query_states_expires_at', table_name='web_search_query_states')
        op.drop_index('ix_web_search_query_states_user_id', table_name='web_search_query_states')
        op.drop_table('web_search_query_states')
