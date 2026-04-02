from __future__ import annotations

# APIs need the database session to call services. Apart from this, APIs must not import
# anything from the db layer. To enforce this, we re-export get_db_session
# so APIs only depend on services and not directly on db.session
from app.db.session import get_db_session  # noqa: F401  # re-export for API layer

__all__ = ["get_db_session"]
