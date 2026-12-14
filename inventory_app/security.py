import hashlib
import hmac

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()
_dummy_hash = _hasher.hash("unused login sentinel")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def password_needs_upgrade(stored_hash: str) -> bool:
    return not stored_hash.startswith("$argon2") or _hasher.check_needs_rehash(stored_hash)


def verify_password(password: str, stored_hash: str) -> bool:
    if stored_hash.startswith("$argon2"):
        try:
            return _hasher.verify(stored_hash, password)
        except (InvalidHashError, VerificationError):
            return False

    # Upgrade the original KickVault PBKDF2 hashes on successful login.
    try:
        salt, expected = stored_hash.split("$", 1)
    except ValueError:
        return False
    computed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000)
    return hmac.compare_digest(computed.hex(), expected)


def verify_credentials(password: str, stored_hash: str | None) -> bool:
    valid = verify_password(password, stored_hash or _dummy_hash)
    return bool(stored_hash and valid)
