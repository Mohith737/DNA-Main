from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Client, Project, User


async def seed_user(session: AsyncSession) -> User:
    result = await session.execute(select(User).where(User.email == "intern@dna.example.com"))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(
            email="intern@dna.example.com",
            full_name="Intern User",
            auth_provider="google",
            is_active=True,
        )
        session.add(user)
        await session.flush()
    return user


async def seed_client(
    session: AsyncSession, name: str = "Acme", tenant_id: str = "tenant-test"
) -> Client:
    result = await session.execute(
        select(Client).where(Client.tenant_id == tenant_id, Client.name == name)
    )
    client = result.scalar_one_or_none()
    if client is None:
        client = Client(tenant_id=tenant_id, name=name, is_active=True)
        session.add(client)
        await session.flush()
    return client


async def seed_project(
    session: AsyncSession, client: Client, tenant_id: str = "tenant-test"
) -> Project:
    result = await session.execute(
        select(Project).where(
            Project.tenant_id == tenant_id,
            Project.client_id == client.id,
            Project.name == "Acme Implementation",
        )
    )
    project = result.scalar_one_or_none()
    if project is None:
        project = Project(
            tenant_id=tenant_id,
            client_id=client.id,
            name="Acme Implementation",
            is_active=True,
        )
        session.add(project)
        await session.flush()
    return project
