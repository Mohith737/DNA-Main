"""add tenant columns for accounts and timesheets

Revision ID: d2e3f4a5b6c7
Revises: c1d2e3f4a5b6
Create Date: 2026-03-10 18:05:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "d2e3f4a5b6c7"
down_revision = "c1d2e3f4a5b6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("clients") as batch_op:
        batch_op.add_column(sa.Column("tenant_id", sa.String(length=100), nullable=True))
    op.execute("UPDATE clients SET tenant_id = 'tenant-test' WHERE tenant_id IS NULL")
    with op.batch_alter_table("clients") as batch_op:
        batch_op.alter_column("tenant_id", nullable=False)
        batch_op.drop_index("ix_clients_name")
        batch_op.create_index("ix_clients_tenant_id", ["tenant_id"], unique=False)
        batch_op.create_index("ix_clients_name", ["name"], unique=False)
        batch_op.create_unique_constraint("uq_clients_tenant_name", ["tenant_id", "name"])

    with op.batch_alter_table("projects") as batch_op:
        batch_op.add_column(sa.Column("tenant_id", sa.String(length=100), nullable=True))
    op.execute("UPDATE projects SET tenant_id = 'tenant-test' WHERE tenant_id IS NULL")
    with op.batch_alter_table("projects") as batch_op:
        batch_op.alter_column("tenant_id", nullable=False)
        batch_op.create_index("ix_projects_tenant_id", ["tenant_id"], unique=False)
        batch_op.drop_constraint("uq_projects_client_name", type_="unique")
        batch_op.create_unique_constraint(
            "uq_projects_tenant_client_name", ["tenant_id", "client_id", "name"]
        )

    with op.batch_alter_table("timesheet_entries") as batch_op:
        batch_op.add_column(sa.Column("tenant_id", sa.String(length=100), nullable=True))
    op.execute("UPDATE timesheet_entries SET tenant_id = 'tenant-test' WHERE tenant_id IS NULL")
    with op.batch_alter_table("timesheet_entries") as batch_op:
        batch_op.alter_column("tenant_id", nullable=False)
        batch_op.create_index("ix_timesheet_entries_tenant_id", ["tenant_id"], unique=False)

    with op.batch_alter_table("timesheet_weeks") as batch_op:
        batch_op.add_column(sa.Column("tenant_id", sa.String(length=100), nullable=True))
    op.execute("UPDATE timesheet_weeks SET tenant_id = 'tenant-test' WHERE tenant_id IS NULL")
    with op.batch_alter_table("timesheet_weeks") as batch_op:
        batch_op.alter_column("tenant_id", nullable=False)
        batch_op.create_index("ix_timesheet_weeks_tenant_id", ["tenant_id"], unique=False)
        batch_op.drop_constraint("uq_timesheet_weeks_user", type_="unique")
        batch_op.create_unique_constraint(
            "uq_timesheet_weeks_tenant_user", ["tenant_id", "user_id", "week_start"]
        )

    # Recreate time read-contract views so they use real tenant columns after this migration.
    dialect = op.get_bind().dialect.name
    if dialect == "postgresql":
        week_end_expr = "tw.week_start + INTERVAL '6 day'"
        week_start_expr = "date_trunc('week', te.work_date)::date"
    else:
        week_end_expr = "date(tw.week_start, '+6 day')"
        week_start_expr = (
            "date(te.work_date, '-' || ((strftime('%w', te.work_date) + 6) % 7) || ' day')"
        )

    op.execute("DROP VIEW IF EXISTS vw_time_timesheet_entry_rollup_v1")
    op.execute("DROP VIEW IF EXISTS vw_time_timesheet_status_v1")
    op.execute(
        f"""
        CREATE VIEW vw_time_timesheet_status_v1 AS
        SELECT
            tw.tenant_id AS tenant_id,
            tw.user_id AS user_id,
            tw.week_start AS week_start,
            tw.status AS status,
            COALESCE(SUM(te.minutes), 0) AS total_minutes,
            COUNT(te.id) AS entry_count
        FROM timesheet_weeks tw
        LEFT JOIN timesheet_entries te
            ON te.tenant_id = tw.tenant_id
           AND te.user_id = tw.user_id
           AND te.work_date >= tw.week_start
           AND te.work_date <= {week_end_expr}
        GROUP BY tw.tenant_id, tw.user_id, tw.week_start, tw.status
        """
    )
    op.execute(
        f"""
        CREATE VIEW vw_time_timesheet_entry_rollup_v1 AS
        SELECT
            te.tenant_id AS tenant_id,
            te.user_id AS user_id,
            {week_start_expr} AS week_start,
            te.project_id AS project_id,
            SUM(te.minutes) AS total_minutes,
            COUNT(te.id) AS entry_count
        FROM timesheet_entries te
        GROUP BY te.tenant_id, te.user_id, week_start, te.project_id
        """
    )


def downgrade() -> None:
    with op.batch_alter_table("timesheet_weeks") as batch_op:
        batch_op.drop_constraint("uq_timesheet_weeks_tenant_user", type_="unique")
        batch_op.create_unique_constraint("uq_timesheet_weeks_user", ["user_id", "week_start"])
        batch_op.drop_index("ix_timesheet_weeks_tenant_id")
        batch_op.drop_column("tenant_id")

    with op.batch_alter_table("timesheet_entries") as batch_op:
        batch_op.drop_index("ix_timesheet_entries_tenant_id")
        batch_op.drop_column("tenant_id")

    with op.batch_alter_table("projects") as batch_op:
        batch_op.drop_constraint("uq_projects_tenant_client_name", type_="unique")
        batch_op.create_unique_constraint("uq_projects_client_name", ["client_id", "name"])
        batch_op.drop_index("ix_projects_tenant_id")
        batch_op.drop_column("tenant_id")

    with op.batch_alter_table("clients") as batch_op:
        batch_op.drop_constraint("uq_clients_tenant_name", type_="unique")
        batch_op.drop_index("ix_clients_tenant_id")
        batch_op.drop_index("ix_clients_name")
        batch_op.create_index("ix_clients_name", ["name"], unique=True)
        batch_op.drop_column("tenant_id")
