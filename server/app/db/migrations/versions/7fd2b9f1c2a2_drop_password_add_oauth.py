"""drop password add oauth

Revision ID: 7fd2b9f1c2a2
Revises: 480c45c153f6
Create Date: 2026-02-03 23:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "7fd2b9f1c2a2"
down_revision = "480c45c153f6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("password_hash")
        batch_op.add_column(
            sa.Column(
                "auth_provider", sa.String(length=50), nullable=False, server_default="google"
            )
        )
        batch_op.add_column(sa.Column("oauth_sub", sa.String(length=255), nullable=True))
        batch_op.create_unique_constraint("uq_users_oauth_sub", ["oauth_sub"])


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("uq_users_oauth_sub", type_="unique")
        batch_op.drop_column("oauth_sub")
        batch_op.drop_column("auth_provider")
        batch_op.add_column(
            sa.Column("password_hash", sa.String(length=255), nullable=False, server_default="")
        )
