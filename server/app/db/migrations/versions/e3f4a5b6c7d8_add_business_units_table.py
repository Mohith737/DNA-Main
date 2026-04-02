"""add business units table and client description

Revision ID: e3f4a5b6c7d8
Revises: d2e3f4a5b6c7
Create Date: 2026-03-10 18:20:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "e3f4a5b6c7d8"
down_revision = "d2e3f4a5b6c7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    default_true = sa.true() if op.get_bind().dialect.name == "postgresql" else sa.text("1")

    with op.batch_alter_table("clients") as batch_op:
        batch_op.add_column(sa.Column("description", sa.String(length=1000), nullable=True))

    op.create_table(
        "business_units",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tenant_id", sa.String(length=100), nullable=False),
        sa.Column("client_id", sa.Integer(), sa.ForeignKey("clients.id"), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.String(length=2000), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=default_true),
        sa.UniqueConstraint(
            "tenant_id",
            "client_id",
            "name",
            name="uq_business_units_tenant_client_name",
        ),
    )
    op.create_index("ix_business_units_tenant_id", "business_units", ["tenant_id"], unique=False)
    op.create_index("ix_business_units_client_id", "business_units", ["client_id"], unique=False)
    op.create_index("ix_business_units_name", "business_units", ["name"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_business_units_name", table_name="business_units")
    op.drop_index("ix_business_units_client_id", table_name="business_units")
    op.drop_index("ix_business_units_tenant_id", table_name="business_units")
    op.drop_table("business_units")

    with op.batch_alter_table("clients") as batch_op:
        batch_op.drop_column("description")
