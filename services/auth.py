"""Password hashing and verification utilities.

Stored format:
    pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>

The algorithm and iteration count are embedded in the string so the
scheme can be upgraded later without a data migration.
"""

import hashlib
import hmac
import os
import secrets

ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 260_000          # OWASP 2023 guidance for PBKDF2-HMAC-SHA256
SALT_BYTES = 16


def hash_password(password: str) -> str:
    """Return a salted, iterated hash string for the given plaintext password."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string.")
    salt = secrets.token_bytes(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, ITERATIONS
    )
    return f"{ALGORITHM}${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Constant-time check that `password` matches the stored hash string.

    Also accepts a legacy plaintext value so existing CSV rows keep working;
    callers should re-hash and re-save those rows (see is_hashed()).
    """
    if stored is None:
        return False
    if not is_hashed(stored):
        # Legacy plaintext row: fall back to a constant-time compare.
        return hmac.compare_digest(str(password), str(stored))

    try:
        algorithm, iterations_text, salt_hex, digest_hex = stored.split("$")
        if algorithm != ALGORITHM:
            return False
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, AttributeError):
        return False

    actual = hashlib.pbkdf2_hmac(
        "sha256", str(password).encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(actual, expected)


def is_hashed(stored: str) -> bool:
    """True when `stored` already looks like one of our hash strings."""
    return isinstance(stored, str) and stored.count("$") == 3 and \
        stored.startswith(ALGORITHM + "$")