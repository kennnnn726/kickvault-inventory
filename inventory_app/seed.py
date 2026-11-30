import reflex as rx
from sqlmodel import SQLModel, select
from inventory_app.models import User
from inventory_app.security import hash_password


def init_db() -> None:
    """Create PostgreSQL tables if missing and ensure default login accounts exist.
    Products are never hardcoded; Admins add them dynamically via the dashboard.
    """
    engine = rx.model.get_engine()
    SQLModel.metadata.create_all(engine)

    with rx.session() as session:
        if not session.exec(select(User)).first():
            session.add_all(
                [
                    User(
                        username="admin",
                        password_hash=hash_password("admin123"),
                        role="admin",
                    ),
                    User(
                        username="customer",
                        password_hash=hash_password("user123"),
                        role="user",
                    ),
                ]
            )
            session.commit()
