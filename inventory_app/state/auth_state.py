import asyncio
import logging
from datetime import datetime, timezone

import reflex as rx
from sqlalchemy.exc import SQLAlchemyError

from inventory_app.services.accounts import Identity, authenticate, register_customer

logger = logging.getLogger(__name__)


class AuthState(rx.State):
    _identity: Identity | None = None
    auth_error: str = ""
    auth_mode: str = "login"

    @rx.var(cache=True)
    def is_authenticated(self) -> bool:
        return self._identity is not None

    @rx.var(cache=True)
    def current_role(self) -> str:
        return self._identity.role if self._identity else ""

    @rx.var(cache=True)
    def current_username(self) -> str:
        return self._identity.username if self._identity else ""

    def _authorized(self, role: str) -> bool:
        return bool(
            self._identity
            and self._identity.role == role
            and self._identity.expires_at > datetime.now(timezone.utc)
        )

    def _home(self):
        if self._authorized("admin"):
            return rx.redirect("/admin")
        if self._authorized("user"):
            return rx.redirect("/")
        return rx.redirect("/login")

    def switch_to_login(self):
        self.auth_mode = "login"
        self.auth_error = ""

    def switch_to_register(self):
        self.auth_mode = "register"
        self.auth_error = ""

    def go_to_login(self):
        self.switch_to_login()
        return rx.redirect("/login")

    def go_to_register(self):
        self.switch_to_register()
        return rx.redirect("/login")

    async def submit_credentials(self, form: dict[str, str]):
        if self.auth_mode != "register":
            return await self._login(form)
        if self.is_authenticated:
            return self._home()

        self.auth_error = ""
        username = form.get("username", "").strip()
        password = form.get("password", "")
        if not 3 <= len(username) <= 100 or not 12 <= len(password) <= 256:
            self.auth_error = "Use a username of 3–100 characters and a password of 12–256 characters."
            return
        try:
            identity = await asyncio.to_thread(
                register_customer, username, password, self.router.session.client_ip or "unknown"
            )
        except SQLAlchemyError:
            logger.exception("registration_database_unavailable")
            self.auth_error = "Registration is temporarily unavailable. Please try again."
            return
        if identity is None:
            self.auth_error = "Account unavailable. Try another username or wait a minute."
            return
        self.reset()
        self._identity = identity
        return self._home()

    async def _login(self, form: dict[str, str]):
        if self._authorized("admin") or self._authorized("user"):
            return self._home()
        self.auth_error = ""
        username = form.get("username", "").strip()
        password = form.get("password", "")
        if not username or not password:
            self.auth_error = "Please enter both username and password."
            return
        if len(username) > 100 or len(password) > 256:
            self.auth_error = "Invalid username or password."
            return

        try:
            identity = await asyncio.to_thread(
                authenticate, username, password, self.router.session.client_ip or "unknown"
            )
        except SQLAlchemyError:
            logger.exception("login_database_unavailable")
            self.auth_error = "Sign-in is temporarily unavailable. Please try again."
            return

        if identity is None:
            self.auth_error = "Invalid username or password. Wait a minute if you tried several times."
            return

        self.reset()
        self._identity = identity
        logger.info("login_succeeded user_id=%s role=%s", identity.user_id, identity.role)
        return self._home()

    def logout(self):
        self.reset()
        return rx.redirect("/login")

    def redirect_if_authenticated(self):
        if self._authorized("admin") or self._authorized("user"):
            return self._home()
        if self._identity is not None:
            self.reset()
