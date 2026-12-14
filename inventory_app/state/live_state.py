import asyncio
import logging
import time
from uuid import uuid4

import reflex as rx
from sqlalchemy.exc import SQLAlchemyError

from inventory_app.services.changes import changes
from inventory_app.services.inventory import InventoryError, SessionExpired, read_snapshot
from inventory_app.state.auth_state import AuthState

logger = logging.getLogger(__name__)


class LiveState(AuthState):
    loading: bool = True
    sync_error: str = ""
    _stream_id: str = ""
    _stream_sid: str = ""
    _view_revision: int = 0

    async def _expire_session(self):
        (await self.get_state(AuthState)).reset()
        return [rx.toast.warning("Your session expired. Please sign in again."), rx.redirect("/login")]

    async def _transaction(self, operation, *args, **kwargs):
        try:
            result = await asyncio.to_thread(operation, self._identity, *args, **kwargs)
        except SessionExpired:
            return None, await self._expire_session()
        except InventoryError as error:
            changes.publish()
            return None, rx.toast.error(str(error))
        except SQLAlchemyError:
            logger.exception("inventory_transaction_failed operation=%s", operation.__name__)
            return None, rx.toast.error("The database is temporarily unavailable. Please try again.")
        self._view_revision += 1
        changes.publish()
        return result, None

    @rx.event(background=True)
    async def stream_updates(self):
        from inventory_app.inventory_app import app
        from inventory_app.state.cart_state import CartState
        from inventory_app.state.inventory_state import InventoryState

        namespace = app.event_namespace
        if namespace is None:
            return
        run_id = uuid4().hex
        async with self:
            identity = self._identity
            token = self.router.session.client_token
            sid = namespace.token_to_sid.get(token)
            if sid is None or (self._stream_id and self._stream_sid == sid):
                return
            self._stream_id = run_id
            self._stream_sid = sid

        last_read = 0.0
        observed = -1
        try:
            while namespace.token_to_sid.get(token) == sid:
                version = changes.version
                now = time.monotonic()
                interval = 30 if changes.connected else 5
                if observed == version and now - last_read < interval:
                    await changes.wait(version, timeout=5)
                    continue

                async with self:
                    if self._stream_id != run_id or self._identity != identity:
                        return
                    expired = identity is not None and not self._authorized(identity.role)
                    revision = self._view_revision
                if expired:
                    async with self:
                        if self._stream_id != run_id:
                            return
                        events = await self._expire_session()
                    yield events
                    return

                try:
                    snapshot = await asyncio.to_thread(read_snapshot, identity)
                except SessionExpired:
                    async with self:
                        if self._stream_id != run_id:
                            return
                        events = await self._expire_session()
                    yield events
                    return
                except SQLAlchemyError:
                    logger.warning("inventory_snapshot_unavailable", exc_info=True)
                    async with self:
                        if self._stream_id != run_id:
                            return
                        self.loading = False
                        self.sync_error = "Live data is temporarily unavailable. Reconnecting…"
                    await asyncio.sleep(5)
                    continue

                async with self:
                    if self._stream_id != run_id or self._identity != identity:
                        return
                    if self._view_revision != revision:
                        continue
                    view = await self.get_state(InventoryState if identity and identity.role == "admin" else CartState)
                    view._apply_snapshot(snapshot)
                    self.loading = False
                    self.sync_error = ""
                observed = version
                last_read = now
        finally:
            async with self:
                if self._stream_id == run_id:
                    self._stream_id = ""
                    self._stream_sid = ""
