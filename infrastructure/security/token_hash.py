import hashlib
import hmac

from infrastructure.security.config import JWT_SECRET


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_identifier(value: str) -> str:
    return hmac.new(
        JWT_SECRET.encode("utf-8"), value.strip().lower().encode("utf-8"), hashlib.sha256
    ).hexdigest()
