from __future__ import annotations

import asyncio
import json
from datetime import date
from pathlib import Path
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Client, Project, TimesheetEntry, User
from app.db.session import get_sessionmaker

DATA_DIR = Path(__file__).parent / "data"


def _load_json(name: str) -> list[dict[str, Any]]:
    data = json.loads((DATA_DIR / name).read_text())
    return cast(list[dict[str, Any]], data)


async def seed_users(session: AsyncSession) -> None:
    for row in _load_json("users.json"):
        result = await session.execute(select(User).where(User.email == row["email"]))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                email=row["email"],
                full_name=row["full_name"],
                oauth_sub=row.get("oauth_sub", row["email"]),
                auth_provider=row.get("auth_provider", "google"),
                is_active=row.get("is_active", True),
            )
            session.add(user)
    await session.commit()


async def seed_clients(session: AsyncSession) -> None:
    tenant_id = "tenant-seed"
    for row in _load_json("clients.json"):
        result = await session.execute(
            select(Client).where(Client.tenant_id == tenant_id, Client.name == row["name"])
        )
        client = result.scalar_one_or_none()
        if client is None:
            client = Client(
                tenant_id=tenant_id, name=row["name"], is_active=row.get("is_active", True)
            )
            session.add(client)
    await session.commit()


async def seed_projects(session: AsyncSession) -> None:
    tenant_id = "tenant-seed"
    for row in _load_json("projects.json"):
        result = await session.execute(
            select(Project).where(
                Project.tenant_id == tenant_id,
                Project.client_id == row["client_id"],
                Project.name == row["name"],
            )
        )
        project = result.scalar_one_or_none()
        if project is None:
            project = Project(
                tenant_id=tenant_id,
                client_id=row["client_id"],
                name=row["name"],
                is_active=row.get("is_active", True),
            )
            session.add(project)
    await session.commit()


async def seed_entries(session: AsyncSession) -> None:
    tenant_id = "tenant-seed"
    for row in _load_json("timesheet_entries.json"):
        work_date = date.fromisoformat(row["work_date"])
        result = await session.execute(
            select(TimesheetEntry).where(
                TimesheetEntry.tenant_id == tenant_id,
                TimesheetEntry.user_id == row["user_id"],
                TimesheetEntry.project_id == row["project_id"],
                TimesheetEntry.work_date == work_date,
                TimesheetEntry.minutes == row["minutes"],
                TimesheetEntry.description == row.get("description"),
            )
        )
        entry = result.scalar_one_or_none()
        if entry is None:
            entry = TimesheetEntry(
                tenant_id=tenant_id,
                user_id=row["user_id"],
                project_id=row["project_id"],
                work_date=work_date,
                minutes=row["minutes"],
                description=row.get("description"),
            )
            session.add(entry)
    await session.commit()


async def seed_all(session: AsyncSession) -> None:
    await seed_users(session)
    await seed_clients(session)
    await seed_projects(session)
    await seed_entries(session)


async def main() -> None:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        await seed_all(session)


if __name__ == "__main__":
    asyncio.run(main())
