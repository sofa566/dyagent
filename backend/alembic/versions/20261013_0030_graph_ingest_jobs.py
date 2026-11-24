"""新增 graph_ingest_jobs 資料表

Revision ID: 20261013_0030
Revises: 20260917_0029
Create Date: 2026-10-13 17:20:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = '20261013_0030'
down_revision: str | None = '20260917_0029'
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
    if _table_exists('graph_ingest_jobs'):
        return

    id_type = _id_type()
    op.create_table(
        'graph_ingest_jobs',
        sa.Column('id', id_type, nullable=False),
        sa.Column('source_type', sa.String(length=64), nullable=False),
        sa.Column('source_id', sa.String(length=64), nullable=False),
        sa.Column(
            'status',
            sa.Enum('queued', 'success', 'review_required', 'failed', name='graph_ingest_job_status_enum'),
            nullable=False,
            server_default=sa.text("'queued'"),
        ),
        sa.Column('error_code', sa.String(length=80), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('source_snapshot', sa.JSON(), nullable=True),
        sa.Column('extracted_payload', sa.JSON(), nullable=True),
        sa.Column('validated_payload', sa.JSON(), nullable=True),
        sa.Column('cypher_statements', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    if _table_exists('graph_ingest_jobs'):
        op.drop_table('graph_ingest_jobs')

    bind = op.get_bind()
    if str(bind.dialect.name or '').lower() == 'postgresql':
        op.execute('DROP TYPE IF EXISTS graph_ingest_job_status_enum')
