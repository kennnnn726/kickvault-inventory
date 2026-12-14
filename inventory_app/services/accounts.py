import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import reflex as rx
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import select

from inventory_app.models import User
from inventory_app.security import hash_password, password_needs_upgrade, verify_credentials

logger = logging.getLogger(__name__)
ROLES = ("admin", "user")
SESSION_LIFETIME = timedelta(hours=8)


@dataclass(frozen=True)
class Identity:
    user_id: int
    username: str
    role: str
    credential_stamp: str
    expires_at: datetime


def credential_stamp(user: User) -> str:
    return hashlib.sha256(user.password_hash.encode()).hexdigest()


def identity_is_current(session, identity: Identity, *, lock: bool = False) -> bool:
    if identity.expires_at <= datetime.now(timezone.utc):
        return False
    query = select(User).where(User.id == identity.user_id)
    user = session.exec(query.with_for_update(read=True) if lock else query).first()
    return bool(user and user.role == identity.role and credential_stamp(user) == identity.credential_stamp)


def _allow_attempt(source: str) -> bool:
    source_key = hashlib.sha256(source.encode()).hexdigest()
    with rx.session() as session:
        attempts = session.execute(
            text("""
                INSERT INTO login_limits (source_key, window_started, attempts)
                VALUES (:key, now(), 1)
                ON CONFLICT (source_key) DO UPDATE SET
                    attempts = CASE
                        WHEN login_limits.window_started < now() - interval '1 minute' THEN 1
                        ELSE least(login_limits.attempts + 1, 13)
                    END,
                    window_started = CASE
                        WHEN login_limits.window_started < now() - interval '1 minute' THEN now()
                        ELSE login_limits.window_started
                    END
                RETURNING attempts
            """),
            {"key": source_key},
        ).scalar_one()
        session.commit()
        return attempts <= 12


def authenticate(username: str, password: str, source: str) -> Identity | None:
    if not _allow_attempt(source):
        return None
    with rx.session() as session:
        user = session.exec(select(User).where(User.username == username)).first()
        valid = verify_credentials(password, user.password_hash if user else None)
        if not valid or not user or user.role not in ROLES:
            return None
        if (user.username, password) in {("admin", "admin123"), ("customer", "user123")}:
            logger.warning("legacy_default_credentials_rejected user_id=%s", user.id)
            return None
        if password_needs_upgrade(user.password_hash):
            old_hash = user.password_hash
            upgraded_hash = hash_password(password)
            changed = session.execute(
                text("UPDATE users SET password_hash = :new WHERE id = :id AND password_hash = :old"),
                {"new": upgraded_hash, "id": user.id, "old": old_hash},
            ).rowcount
            if not changed:
                return None
            session.commit()
            session.refresh(user)
            if user.password_hash != upgraded_hash or user.role not in ROLES:
                return None
        return Identity(
            user.id, user.username, user.role, credential_stamp(user),
            datetime.now(timezone.utc) + SESSION_LIFETIME,
        )


def register_customer(username: str, password: str, source: str) -> Identity | None:
    if not _allow_attempt(source):
        return None
    password_hash = hash_password(password)
    with rx.session() as session:
        user_id = session.execute(
            insert(User).values(
                username=username, password_hash=password_hash, role="user",
                created_at=datetime.now(timezone.utc),
            ).on_conflict_do_nothing(index_elements=[User.username]).returning(User.id)
        ).scalar_one_or_none()
        if user_id is None:
            return None
        user = session.get(User, user_id)
        identity = Identity(
            user_id, username, "user", credential_stamp(user),
            datetime.now(timezone.utc) + SESSION_LIFETIME,
        )
        session.commit()
        return identity
