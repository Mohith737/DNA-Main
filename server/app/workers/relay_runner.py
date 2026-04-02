from __future__ import annotations

import asyncio

from loguru import logger

from app.core.config import get_settings
from app.db import models as _db_models  # noqa: F401
from app.db.session import get_sessionmaker
from app.domains.timesheets.notifications import relay_notification_intents
from app.domains.timesheets.runtime.notifications import (
    AllowAllNotificationPreferenceResolver,
    HttpNotificationDispatcher,
    LoggingNotificationDispatcher,
)
from app.domains.timesheets.tasks import relay_outbox_to_temporal
from app.integrations.temporal import TemporalSDKClient


async def run_relay_forever() -> None:
    settings = get_settings()
    sessionmaker = get_sessionmaker()

    preference_resolver = AllowAllNotificationPreferenceResolver()
    if settings.notifications_dispatcher == "http" and settings.notifications_http_base_url:
        dispatcher = HttpNotificationDispatcher(
            base_url=settings.notifications_http_base_url,
            timeout_seconds=settings.notifications_http_timeout_seconds,
        )
    else:
        dispatcher = LoggingNotificationDispatcher()
    temporal_client: TemporalSDKClient | None = None

    while True:
        try:
            if settings.temporal_enabled and temporal_client is None:
                temporal_client = await TemporalSDKClient.connect(
                    address=settings.temporal_address,
                    namespace=settings.temporal_namespace,
                )
            async with sessionmaker() as session:
                temporal_started = 0
                if temporal_client is not None:
                    temporal_started = await relay_outbox_to_temporal(
                        session,
                        temporal_client,
                    )
                notifications_delivered = 0
                if settings.notifications_relay_enabled:
                    notifications_delivered = await relay_notification_intents(
                        session,
                        preference_resolver,
                        dispatcher,
                    )

                if temporal_started or notifications_delivered:
                    logger.bind(
                        temporal_started=temporal_started,
                        notifications_delivered=notifications_delivered,
                    ).info("workers.relay.progress")
        except Exception:
            temporal_client = None
            logger.exception("workers.relay.loop_failed")

        await asyncio.sleep(
            min(
                settings.temporal_relay_poll_interval_seconds,
                settings.notifications_relay_poll_interval_seconds,
            )
        )


def main() -> None:
    asyncio.run(run_relay_forever())


if __name__ == "__main__":
    main()
