"""Provision or reset an account after applying migrations."""
import argparse
from getpass import getpass

import reflex as rx
from sqlmodel import select

from inventory_app.models import User
from inventory_app.security import hash_password
from inventory_app.services.accounts import ROLES


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("role", choices=ROLES)
    args = parser.parse_args()
    username = args.username.strip()
    if not username or len(username) > 100:
        parser.error("Username must have 1 to 100 characters.")
    password = getpass("New password: ")
    if not 12 <= len(password) <= 256:
        parser.error("Password must have 12 to 256 characters.")
    if password != getpass("Confirm password: "):
        parser.error("Passwords did not match.")
    with rx.session() as session:
        user = session.exec(select(User).where(User.username == username).with_for_update()).first()
        if user is None:
            user = User(username=username, role=args.role, password_hash=hash_password(password))
        else:
            user.role = args.role
            user.password_hash = hash_password(password)
        session.add(user)
        session.commit()
    print(f"Account saved for {username} ({args.role}).")


if __name__ == "__main__":
    main()
