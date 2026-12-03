"""add items.done

Revision ID: cabace71a7cd
Revises: 0001
Create Date: 2026-12-03 10:30:45.908506
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "cabace71a7cd"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("items", sa.Column("done", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column("items", "done")
