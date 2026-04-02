from __future__ import annotations

import os
import subprocess
import time
from collections.abc import Generator
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from tests.admin_jwt import TEST_ADMIN_KID, TEST_ADMIN_PRIVATE_KEY, admin_public_key_b64
from tests.utils import seed_user

ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = ROOT.parent


@dataclass(frozen=True)
class RuntimeContext:
    api_base_url: str
    fake_email_base_url: str
    tenant_id: str
    token: str
    database_url: str


def _wait_http(url: str, *, timeout_seconds: float = 30.0) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            response = httpx.get(url, timeout=1.0)
            if response.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}")


def _wait_temporal(compose_cmd: list[str], *, timeout_seconds: float = 45.0) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            subprocess.run(
                [
                    *compose_cmd,
                    "exec",
                    "-T",
                    "temporal",
                    "temporal",
                    "operator",
                    "namespace",
                    "describe",
                    "--address",
                    "temporal:7233",
                    "default",
                ],
                cwd=REPO_ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("Timed out waiting for Temporal namespace readiness")


def _run(cmd: list[str], env: dict[str, str]) -> None:
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


def _ensure_docker_available() -> None:
    colima_sock = Path.home() / ".colima" / "default" / "docker.sock"
    if "DOCKER_HOST" not in os.environ and colima_sock.exists():
        os.environ["DOCKER_HOST"] = f"unix://{colima_sock}"
    try:
        subprocess.run(["docker", "version"], check=True, capture_output=True, text=True)
    except Exception as exc:
        pytest.skip(f"Docker daemon is not reachable for blackbox runtime: {exc}")


def _seed_runtime_user(database_url: str) -> None:
    import asyncio

    async def _seed() -> None:
        engine = create_async_engine(database_url, echo=False)
        sessionmaker = async_sessionmaker(engine, expire_on_commit=False)
        async with sessionmaker() as session:
            await session.execute(text("delete from users"))
            await seed_user(session)
            await session.commit()
        await engine.dispose()

    asyncio.run(_seed())


@pytest.fixture(scope="session")
def blackbox_runtime() -> Generator[RuntimeContext, None, None]:
    _ensure_docker_available()

    compose_cmd = [
        "docker",
        "compose",
        "-f",
        "docker-compose.yml",
        "-f",
        "server/tests/blackbox/docker-compose.test.yml",
    ]
    subprocess.run([*compose_cmd, "down", "-v"], cwd=REPO_ROOT, check=False)
    subprocess.run([*compose_cmd, "up", "-d", "db", "temporal"], cwd=REPO_ROOT, check=True)

    database_url = "postgresql+asyncpg://dna:dna@127.0.0.1:55432/dna"
    temporal_address = "127.0.0.1:17233"
    _wait_temporal(compose_cmd)

    api_port = 18000
    fake_email_port = 18081
    jwt_keys_json = f'[{{"kid":"{TEST_ADMIN_KID}","key":"{admin_public_key_b64()}"}}]'
    env = os.environ.copy()
    env.update(
        {
            "ENV": "development",
            "ALLOW_IMPERSONATE": "true",
            "TEST_USER_DOMAIN": "dna.example.com",
            "DATABASE_URL": database_url,
            "TEMPORAL_ENABLED": "true",
            "TEMPORAL_ADDRESS": temporal_address,
            "TEMPORAL_NAMESPACE": "default",
            "TEMPORAL_TASK_QUEUE": "timesheets",
            "TEMPORAL_RELAY_POLL_INTERVAL_SECONDS": "0.5",
            "TEMPORAL_SUBMISSION_REMINDER_DELAY_SECONDS": "1",
            "NOTIFICATIONS_RELAY_ENABLED": "true",
            "NOTIFICATIONS_RELAY_POLL_INTERVAL_SECONDS": "0.5",
            "NOTIFICATIONS_DISPATCHER": "http",
            "NOTIFICATIONS_HTTP_BASE_URL": f"http://127.0.0.1:{fake_email_port}",
            "ADMIN_JWT_PUBLIC_KEYS": jwt_keys_json,
            "API_JWT_PUBLIC_KEYS": jwt_keys_json,
            "API_JWT_PRIVATE_KEY_KID": TEST_ADMIN_KID,
            "API_JWT_PRIVATE_KEY": TEST_ADMIN_PRIVATE_KEY,
        }
    )

    _run(["uv", "run", "alembic", "upgrade", "heads"], env)
    _seed_runtime_user(database_url)

    fake_email = subprocess.Popen(
        [
            "uv",
            "run",
            "uvicorn",
            "tests.blackbox.fake_email_service:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(fake_email_port),
        ],
        cwd=ROOT,
        env=env,
    )
    api = subprocess.Popen(
        [
            "uv",
            "run",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(api_port),
        ],
        cwd=ROOT,
        env=env,
    )
    worker = subprocess.Popen(
        ["uv", "run", "python", "-m", "app.workers.temporal_worker"], cwd=ROOT, env=env
    )
    relay = subprocess.Popen(
        ["uv", "run", "python", "-m", "app.workers.relay_runner"], cwd=ROOT, env=env
    )

    api_base_url = f"http://127.0.0.1:{api_port}"
    fake_email_base_url = f"http://127.0.0.1:{fake_email_port}"
    _wait_http(f"{api_base_url}/health")
    _wait_http(f"{fake_email_base_url}/events")

    from tests.admin_jwt import make_api_jwt

    context = RuntimeContext(
        api_base_url=api_base_url,
        fake_email_base_url=fake_email_base_url,
        tenant_id="tenant-test",
        token=make_api_jwt(user_id=1, tenant_id="tenant-test", email="intern@dna.example.com"),
        database_url=database_url,
    )
    try:
        yield context
    finally:
        for proc in (relay, worker, api, fake_email):
            proc.terminate()
        for proc in (relay, worker, api, fake_email):
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
        subprocess.run([*compose_cmd, "down", "-v"], cwd=REPO_ROOT, check=False)
