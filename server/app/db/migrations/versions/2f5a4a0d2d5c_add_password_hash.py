"""add password hash

Revision ID: 2f5a4a0d2d5c
Revises: 7fd2b9f1c2a2
Create Date: 2026-02-09 00:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "2f5a4a0d2d5c"
down_revision = "7fd2b9f1c2a2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("password_hash", sa.String(length=255), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("password_hash")
