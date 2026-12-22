"""Two-step verification."""

import hmac
import secrets
import time

import pyotp
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decrypt_secret, digest, encrypt_secret
from app.models import User
from app.services import codes


def methods(user: User) -> list[str]:
    return [m for m in (user.mfa.get("primary"), user.mfa.get("secondary")) if m]


def info(user: User) -> dict:
    result = {
        "isEnabled": bool(user.mfa.get("primary")),
        "primaryMethod": user.mfa.get("primary") or "app",
        "remainingValidCodes": len(user.mfa.get("codes", [])),
    }
    if user.mfa.get("secondary"):
        result["secondaryMethod"] = user.mfa["secondary"]
    return result


def start_app(user: User) -> dict:
    secret = pyotp.random_base32()
    user.mfa = {**user.mfa, "pending": encrypt_secret(secret)}
    uri = pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=settings.INSTANCE_NAME)
    return {"sharedKey": secret, "authenticatorUri": uri}


def _check_app(encrypted: str | None, code: str, last_step: int) -> int | None:
    """The time step the code belongs to, or None. A step works only once."""
    secret = decrypt_secret(encrypted) if encrypted else None
    if not secret:
        return None
    step = int(time.time()) // 30
    totp = pyotp.TOTP(secret)
    for candidate in (step, step - 1, step + 1):
        if candidate > last_step and hmac.compare_digest(totp.generate_otp(candidate), code):
            return candidate
    return None


async def enable(db: AsyncSession, user: User, method: str, code: str, fallback: bool) -> bool:
    code = code.replace(" ", "")
    if method == "app":
        step = _check_app(user.mfa.get("pending"), code, 0)
        if step is None:
            return False
        user.mfa = {**user.mfa, "secret": user.mfa["pending"], "pending": None}
    elif method != "email" or not await codes.use(db, user.id, "mfa", code):
        return False
    user.mfa = {**user.mfa, "secondary" if fallback else "primary": method}
    if not fallback and user.mfa.get("secondary") == method:
        user.mfa = {**user.mfa, "secondary": None}
    await db.commit()
    return True


async def verify(db: AsyncSession, user: User, method: str, code: str) -> bool:
    code = code.replace(" ", "")
    # Locks the account's row, so one code can't be used twice at the same time.
    await db.refresh(user, with_for_update=True)
    if method == "recoveryCode":
        hashes = user.mfa.get("codes", [])
        if digest(code.lower()) not in hashes:
            return False
        user.mfa = {**user.mfa, "codes": [h for h in hashes if h != digest(code.lower())]}
    elif method not in methods(user):
        return False
    elif method == "app":
        step = _check_app(user.mfa.get("secret"), code, user.mfa.get("last_step", 0))
        if step is None:
            return False
        user.mfa = {**user.mfa, "last_step": step}
    else:
        return await codes.use(db, user.id, "mfa", code)
    await db.commit()
    return True


def new_recovery_codes(user: User) -> list[str]:
    result = [secrets.token_hex(5) for _ in range(16)]
    user.mfa = {**user.mfa, "codes": [digest(code) for code in result]}
    return result
