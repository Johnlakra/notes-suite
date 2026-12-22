import asyncio
import base64
import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.errors import ApiError, Unauthorized
from app.models import Session, User

FULL_SCOPE = "notesnook.sync offline_access IdentityServerApi"
MFA_SCOPE = "auth:grant_types:mfa"
PASSWORD_SCOPE = "auth:grant_types:mfa_password"

_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash(secrets.token_hex())


def _derive(purpose: str) -> bytes:
    return hmac.new(settings.SECRET_KEY.encode(), purpose.encode(), hashlib.sha256).digest()


_JWT_KEY = _derive("tokens")
_LINK_KEY = _derive("links")
_fernet = Fernet(base64.urlsafe_b64encode(_derive("secrets")))


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_hasher.hash, password)


async def verify_password(password: str, password_hash: str | None) -> bool:
    """Takes as long for an account that does not exist (None) as for one that does."""
    try:
        await asyncio.to_thread(_hasher.verify, password_hash or _DUMMY_HASH, password)
        return password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def new_salt() -> str:
    return base64.urlsafe_b64encode(secrets.token_bytes(16)).rstrip(b"=").decode()


def encrypt_secret(value: str) -> str:
    return _fernet.encrypt(value.encode()).decode()


def decrypt_secret(value: str) -> str | None:
    try:
        return _fernet.decrypt(value.encode()).decode()
    except InvalidToken:
        return None


def sign(*parts: object) -> str:
    return hmac.new(_LINK_KEY, "\n".join(map(str, parts)).encode(), hashlib.sha256).hexdigest()


def create_token(user_id: str, scope: str, minutes: int, session_id: str | None = None) -> str:
    claims = {"sub": user_id, "scope": scope, "exp": int(time.time()) + minutes * 60, "jti": secrets.token_hex(8)}
    if session_id:
        claims["sid"] = session_id
    return jwt.encode(claims, _JWT_KEY, "HS256")


def read_token(token: str) -> dict:
    try:
        return jwt.decode(token, _JWT_KEY, ["HS256"], options={"require": ["sub", "exp", "scope"]})
    except jwt.PyJWTError as error:
        raise Unauthorized from error


def bearer(request: Request) -> str:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise Unauthorized
    return token.strip()


@dataclass
class Auth:
    user: User
    session: Session


async def authenticate(token: str, db: AsyncSession) -> Auth:
    """Checks the session every time, so a signed-out token stops working at once."""
    claims = read_token(token)
    if claims["scope"] != FULL_SCOPE or not claims.get("sid"):
        raise Unauthorized
    session = await db.get(Session, claims["sid"])
    user = session and await db.get(User, session.user_id)
    if not session or not user or user.id != claims["sub"]:
        raise Unauthorized
    return Auth(user, session)


async def current(request: Request, db: AsyncSession = Depends(get_db)) -> Auth:
    return await authenticate(bearer(request), db)


async def current_full(auth: Auth = Depends(current)) -> Auth:
    """For account settings, which a session from a recovery link must not change."""
    if auth.session.is_recovery:
        raise ApiError("forbidden", "Please log in with your password to do this.", 403)
    return auth
