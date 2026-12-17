import hashlib
import hmac
import secrets

DUMMY_HASH = "00" * 16 + ":" + "00" * 64


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=2**15, r=8, p=3, maxmem=64 * 1024 * 1024
    )


def hash_password(password: str) -> str:
    if not 12 <= len(password) <= 256:
        raise ValueError("Password must be between 12 and 256 characters.")
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}:{_derive(password, salt).hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    salt, expected = stored_hash.split(":")
    return hmac.compare_digest(_derive(password, bytes.fromhex(salt)), bytes.fromhex(expected))
