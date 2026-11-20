
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bcrypt
import jwt
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=False)

JWT_ALGORITHM = "HS256"


class AuthenticationConfigurationError(Exception):
    pass


def get_auth_settings():
    secret_key = os.getenv("AUTH_SECRET_KEY", "").strip()

    if len(secret_key) < 32:
        raise AuthenticationConfigurationError(
            "AUTH_SECRET_KEY is missing or too short. "
            "Configure a secure key in the project root .env file."
        )

    try:
        expire_minutes = int(
            os.getenv("AUTH_TOKEN_EXPIRE_MINUTES", "60")
        )
    except ValueError as exc:
        raise AuthenticationConfigurationError(
            "AUTH_TOKEN_EXPIRE_MINUTES must be an integer."
        ) from exc

    if not 5 <= expire_minutes <= 1440:
        raise AuthenticationConfigurationError(
            "Token expiry must be between 5 and 1440 minutes."
        )

    return secret_key, expire_minutes


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError(
            "Password must not exceed 72 UTF-8 bytes."
        )

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt(rounds=12),
    )

    return hashed.decode("utf-8")


def verify_password(
    plain_password: str,
    password_hash: str,
) -> bool:
    password_bytes = plain_password.encode("utf-8")

    if len(password_bytes) > 72:
        return False

    try:
        return bcrypt.checkpw(
            password_bytes,
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


def create_access_token(
    username: str,
    role: str,
) -> tuple[str, int]:
    secret_key, expire_minutes = get_auth_settings()

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=expire_minutes)

    payload = {
        "sub": username,
        "role": role,
        "iat": now,
        "exp": expires_at,
    }

    token = jwt.encode(
        payload,
        secret_key,
        algorithm=JWT_ALGORITHM,
    )

    return token, expire_minutes * 60


def decode_access_token(token: str) -> dict:
    secret_key, _ = get_auth_settings()

    return jwt.decode(
        token,
        secret_key,
        algorithms=[JWT_ALGORITHM],
        options={
            "require": ["sub", "role", "iat", "exp"],
        },
    )
