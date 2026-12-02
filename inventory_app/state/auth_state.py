from typing import Optional
import reflex as rx
from sqlmodel import select
from inventory_app.models import User
from inventory_app.security import hash_password, verify_password


class AuthState(rx.State):
    is_authenticated: bool = False
    current_user_id: Optional[int] = None
    current_username: str = ""
    current_role: str = ""

    auth_mode: str = "login"  # "login" | "register"
    login_username: str = ""
    login_password: str = ""
    auth_error: str = ""

    def set_login_username(self, value: str) -> None:
        self.login_username = value

    def set_login_password(self, value: str) -> None:
        self.login_password = value

    def switch_to_login(self) -> None:
        self.auth_mode = "login"
        self.auth_error = ""

    def switch_to_register(self) -> None:
        self.auth_mode = "register"
        self.auth_error = ""

    def go_to_login(self):
        self.auth_mode = "login"
        self.auth_error = ""
        return rx.redirect("/login")

    def go_to_register(self):
        self.auth_mode = "register"
        self.auth_error = ""
        return rx.redirect("/login")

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
        return rx.redirect("/")

    def register(self):
        self.auth_error = ""
        username = self.login_username.strip()
        if len(username) < 3:
            self.auth_error = "Username must be at least 3 characters."
            return
        if len(self.login_password) < 4:
            self.auth_error = "Password must be at least 4 characters."
            return

        with rx.session() as session:
            existing = session.exec(
                select(User).where(User.username == username)
            ).first()
            if existing:
                self.auth_error = "That username is already taken."
                return

            new_user = User(
                username=username,
                password_hash=hash_password(self.login_password),
                role="user",
            )
            session.add(new_user)
            session.commit()
            session.refresh(new_user)

            self.is_authenticated = True
            self.current_user_id = new_user.id
            self.current_username = new_user.username
            self.current_role = new_user.role
            self.login_password = ""

        return rx.redirect("/")

    def logout(self):
        self.is_authenticated = False
        self.current_user_id = None
        self.current_username = ""
        self.current_role = ""
        self.auth_mode = "login"
        self.login_username = ""
        self.login_password = ""
        self.auth_error = ""
        return rx.redirect("/login")

    def redirect_if_authenticated(self):
        if self.is_authenticated:
            return rx.redirect("/admin" if self.current_role == "admin" else "/")
