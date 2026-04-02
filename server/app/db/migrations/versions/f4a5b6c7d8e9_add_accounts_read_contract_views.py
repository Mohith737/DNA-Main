"""add accounts read contract views

Revision ID: f4a5b6c7d8e9
Revises: e3f4a5b6c7d8
Create Date: 2026-03-10 18:35:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "f4a5b6c7d8e9"
down_revision = "e3f4a5b6c7d8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE VIEW vw_accounts_client_v1 AS
        SELECT
            c.tenant_id AS tenant_id,
            c.id AS client_id,
            c.name AS name,
            c.description AS description,
            c.is_active AS is_active
        FROM clients c
        """
    )

    op.execute(
        """
        CREATE VIEW vw_accounts_business_unit_v1 AS
        SELECT
            bu.tenant_id AS tenant_id,
            bu.id AS business_unit_id,
            bu.client_id AS client_id,
            bu.name AS name,
            bu.description AS description,
            bu.is_active AS is_active
        FROM business_units bu
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS vw_accounts_business_unit_v1")
    op.execute("DROP VIEW IF EXISTS vw_accounts_client_v1")
