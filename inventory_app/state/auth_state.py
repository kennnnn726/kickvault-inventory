from typing import Optional
import reflex as rx
from sqlmodel import select
from inventory_app.models import User
from inventory_app.security import verify_password


class AuthState(rx.State):
    is_authenticated: bool = False
    current_user_id: Optional[int] = None
    current_username: str = ""
    current_role: str = ""

    login_username: str = ""
    login_password: str = ""
    auth_error: str = ""

    def set_login_username(self, value: str) -> None:
        self.login_username = value

    def set_login_password(self, value: str) -> None:
        self.login_password = value

    def login(self):
        self.auth_error = ""
        username = self.login_username.strip()
        if not username or not self.login_password:
            self.auth_error = "Please enter both username and password."
            return

        with rx.session() as session:
            user = session.exec(
                select(User).where(User.username == username)
            ).first()

        if not user or not verify_password(self.login_password, user.password_hash):
            self.auth_error = "Invalid username or password."
            return

        self.is_authenticated = True
        self.current_user_id = user.id
        self.current_username = user.username
        self.current_role = user.role
        self.login_password = ""

        if user.role == "admin":
            return rx.redirect("/admin")
        return rx.redirect("/store")

    def logout(self):
        self.is_authenticated = False
        self.current_user_id = None
        self.current_username = ""
        self.current_role = ""
        self.login_username = ""
        self.login_password = ""
        self.auth_error = ""
        return rx.redirect("/")

    def redirect_if_authenticated(self):
        if self.is_authenticated:
            return rx.redirect("/admin" if self.current_role == "admin" else "/store")
