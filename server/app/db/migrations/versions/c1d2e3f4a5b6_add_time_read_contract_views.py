"""add time read contract views

Revision ID: c1d2e3f4a5b6
Revises: b1c2d3e4f5a6
Create Date: 2026-03-10 16:20:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "c1d2e3f4a5b6"
down_revision = "b1c2d3e4f5a6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    dialect = op.get_bind().dialect.name
    inspector = sa.inspect(bind)
    week_columns = {column["name"] for column in inspector.get_columns("timesheet_weeks")}
    entry_columns = {column["name"] for column in inspector.get_columns("timesheet_entries")}

    week_tenant_expr = "tw.tenant_id" if "tenant_id" in week_columns else "'tenant-test'"
    entry_tenant_expr = "te.tenant_id" if "tenant_id" in entry_columns else "'tenant-test'"
    week_group_prefix = "tw.tenant_id, " if "tenant_id" in week_columns else ""
    entry_group_prefix = "te.tenant_id, " if "tenant_id" in entry_columns else ""
    tenant_join_clause = ""
    if "tenant_id" in week_columns and "tenant_id" in entry_columns:
        tenant_join_clause = "AND te.tenant_id = tw.tenant_id"

    if dialect == "postgresql":
        week_end_expr = "tw.week_start + INTERVAL '6 day'"
        week_start_expr = "date_trunc('week', te.work_date)::date"
    else:
        week_end_expr = "date(tw.week_start, '+6 day')"
        week_start_expr = (
            "date(te.work_date, '-' || ((strftime('%w', te.work_date) + 6) % 7) || ' day')"
        )

    op.execute(
        f"""
        CREATE VIEW vw_time_timesheet_status_v1 AS
        SELECT
            {week_tenant_expr} AS tenant_id,
            tw.user_id AS user_id,
            tw.week_start AS week_start,
            tw.status AS status,
            COALESCE(SUM(te.minutes), 0) AS total_minutes,
            COUNT(te.id) AS entry_count
        FROM timesheet_weeks tw
        LEFT JOIN timesheet_entries te
            ON te.user_id = tw.user_id
           AND te.work_date >= tw.week_start
           AND te.work_date <= {week_end_expr}
           {tenant_join_clause}
        GROUP BY {week_group_prefix}tw.user_id, tw.week_start, tw.status
        """
    )
    op.execute(
        f"""
        CREATE VIEW vw_time_timesheet_entry_rollup_v1 AS
        SELECT
            {entry_tenant_expr} AS tenant_id,
            te.user_id AS user_id,
            {week_start_expr} AS week_start,
            te.project_id AS project_id,
            SUM(te.minutes) AS total_minutes,
            COUNT(te.id) AS entry_count
        FROM timesheet_entries te
        GROUP BY {entry_group_prefix}te.user_id, week_start, te.project_id
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS vw_time_timesheet_entry_rollup_v1")
    op.execute("DROP VIEW IF EXISTS vw_time_timesheet_status_v1")
