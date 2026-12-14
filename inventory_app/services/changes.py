"""Fan out PostgreSQL commit notifications over one listener per backend process."""
import asyncio
import logging
import time

import psycopg
from reflex.model import get_engine

logger = logging.getLogger(__name__)


class ChangeStream:
    def __init__(self) -> None:
        self.version = 0
        self.changed = asyncio.Event()
        self.connected = False

    def publish(self) -> None:
        self.version += 1
        previous = self.changed
        self.changed = asyncio.Event()
        previous.set()

    async def wait(self, version: int, timeout: float) -> None:
        if version == self.version:
            try:
                await asyncio.wait_for(self.changed.wait(), timeout=timeout)
            except TimeoutError:
                pass

    async def listen(self) -> None:
        url = get_engine().url.set(drivername="postgresql").render_as_string(hide_password=False)
        delay = 1
        next_cleanup = 0.0
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(
                    url, autocommit=True, connect_timeout=5, application_name="kickvault_stream"
                ) as connection:
                    await connection.execute("LISTEN kickvault_changes")
                    self.connected = True
                    self.publish()
                    delay = 1
                    logger.info("database_change_stream_connected")
                    while True:
                        async for _ in connection.notifies(timeout=30, stop_after=1):
                            self.publish()
                        await connection.execute("SELECT 1")
                        if time.monotonic() >= next_cleanup:
                            await connection.execute(
                                "DELETE FROM login_limits WHERE window_started < now() - interval '1 day'"
                            )
                            next_cleanup = time.monotonic() + 3600
            except psycopg.Error:
                self.connected = False
                self.publish()
                logger.warning("database_change_stream_disconnected", exc_info=True)
                await asyncio.sleep(delay)
                delay = min(15, delay * 2)
            finally:
                self.connected = False


changes = ChangeStream()
