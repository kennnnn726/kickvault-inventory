"""Dependency readiness and application logging."""
import asyncio
import logging

import reflex as rx
from reflex.utils.prerequisites import get_redis
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from redis.exceptions import RedisError
from starlette.responses import JSONResponse

from inventory_app.services.changes import changes

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    logging.getLogger("inventory_app").setLevel(logging.INFO)
    app_logger = logging.getLogger("inventory_app")
    if not app_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        app_logger.addHandler(handler)
        app_logger.propagate = False


def database_ready() -> bool:
    with rx.session() as session:
        return session.execute(
            text("SELECT version_num = '0002_payment' FROM alembic_version")
        ).scalar_one_or_none() is True


async def readiness(_request):
    try:
        async with asyncio.timeout(3):
            db_ready = await asyncio.to_thread(database_ready)
            redis = get_redis()
            redis_ready = bool(await redis.ping()) if redis is not None else None
    except (SQLAlchemyError, RedisError, TimeoutError):
        logger.warning("readiness_dependency_unavailable")
        return JSONResponse({"status": "unavailable"}, status_code=503)
    ready = db_ready and redis_ready is not False and changes.connected
    return JSONResponse(
        {"status": "ready" if ready else "unavailable", "postgres": db_ready,
         "redis": redis_ready, "change_stream": changes.connected},
        status_code=200 if ready else 503,
    )
