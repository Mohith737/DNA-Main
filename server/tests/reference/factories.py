from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Client, Project, User


@dataclass(frozen=True)
class MinimalTimesheetContext:
    tenant_slug: str
    user_id: int
    user_email: str
    client_id: int
    client_name: str
    project_id: int
    project_name: str


class TenantFixtureFactory:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def seed_minimal_timesheet_context(self, *, tenant_slug: str) -> MinimalTimesheetContext:
        user = await self._get_or_create_user(tenant_slug)
        client = await self._get_or_create_client(tenant_slug)
        project = await self._get_or_create_project(tenant_slug, client_id=client.id)
        await self._session.commit()

        return MinimalTimesheetContext(
            tenant_slug=tenant_slug,
            user_id=user.id,
            user_email=user.email,
            client_id=client.id,
            client_name=client.name,
            project_id=project.id,
            project_name=project.name,
        )

    async def _get_or_create_user(self, tenant_slug: str) -> User:
        email = f"intern+{tenant_slug}@dna.example.com"
        result = await self._session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is not None:
            return user

        user = User(
            email=email,
            full_name=f"Intern {tenant_slug}",
            auth_provider="google",
            is_active=True,
        )
        self._session.add(user)
        await self._session.flush()
        return user

    async def _get_or_create_client(self, tenant_slug: str) -> Client:
        name = f"{tenant_slug.title()} Client"
        tenant_id = f"tenant-{tenant_slug}"
        result = await self._session.execute(
            select(Client).where(Client.tenant_id == tenant_id, Client.name == name)
        )
        client = result.scalar_one_or_none()
        if client is not None:
            return client

        client = Client(tenant_id=tenant_id, name=name, is_active=True)
        self._session.add(client)
        await self._session.flush()
        return client

    async def _get_or_create_project(self, tenant_slug: str, *, client_id: int) -> Project:
        name = f"{tenant_slug.title()} Implementation"
        tenant_id = f"tenant-{tenant_slug}"
        result = await self._session.execute(
            select(Project).where(
                Project.tenant_id == tenant_id,
                Project.client_id == client_id,
                Project.name == name,
            )
        )
        project = result.scalar_one_or_none()
        if project is not None:
            return project

        project = Project(tenant_id=tenant_id, client_id=client_id, name=name, is_active=True)
        self._session.add(project)
        await self._session.flush()
        return project
