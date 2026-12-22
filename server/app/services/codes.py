"""One-time codes sent by email."""

import hmac
import secrets

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import digest
from app.core.utils import now_ms
from app.models import Code

MAX_ATTEMPTS = 5


async def create(db: AsyncSession, user_id: str, purpose: str, target: str = "", minutes: int = 15, long: bool = False) -> str:
    """Replaces any earlier code for the same purpose. The caller commits."""
    code = secrets.token_urlsafe(32) if long else f"{secrets.randbelow(10**6):06d}"
    await db.execute(delete(Code).where(Code.user_id == user_id, Code.purpose == purpose))
    db.add(Code(user_id=user_id, purpose=purpose, code_hash=digest(code), target=target, expires_at=now_ms() + minutes * 60_000))
    return code


async def use(db: AsyncSession, user_id: str, purpose: str, code: str, target: str = "") -> bool:
    """Checks a code and uses it up. Commits, so that wrong guesses are counted."""
    row = await db.scalar(select(Code).where(Code.user_id == user_id, Code.purpose == purpose).with_for_update())
    if not row:
        return False
    valid = row.expires_at > now_ms() and row.target == target and hmac.compare_digest(row.code_hash, digest(code.strip()))
    row.attempts += 1
    if valid or row.attempts >= MAX_ATTEMPTS:
        await db.delete(row)
    await db.commit()
    return valid
