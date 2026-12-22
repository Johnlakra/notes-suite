import asyncio
import shutil

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import ApiError
from app.core.security import FULL_SCOPE, create_token, digest
from app.core.utils import now_ms
from app.models import Attachment, Code, Device, InboxItem, InboxKey, Monograph, Session, SyncItem, User
from app.services import mfa

KEY_NAMES = {"attachmentsKey", "monographPasswordsKey", "inboxKeys", "dataEncryptionKey", "legacyDataEncryptionKey"}


async def to_json(db: AsyncSession, user: User) -> dict:
    used = await db.scalar(select(func.sum(Attachment.size)).where(Attachment.user_id == user.id))
    return {
        **user.keys,
        "id": user.id,
        "email": user.email,
        "isEmailConfirmed": user.email_confirmed,
        "salt": user.salt,
        "revision": user.revision,
        "marketingConsent": False,
        "storageUsed": int(used or 0),
        "totalStorage": settings.STORAGE_LIMIT_MB * 1024 * 1024 or -1,
        "mfa": mfa.info(user),
        # There is nothing to buy. The apps expect these fields, so everyone has
        # the plan with every feature.
        "subscription": {
            "appId": 0,
            "cancelURL": None,
            "updateURL": None,
            "productId": None,
            "googlePurchaseToken": None,
            "provider": 0,
            "plan": 5,
            "status": 0,
            "start": user.created_at,
            "expiry": 4102444800000,
        },
    }


def check_keys(keys: dict) -> dict:
    keys = {name: value for name, value in keys.items() if value is not None}
    if not keys.keys() <= KEY_NAMES or not all(isinstance(value, dict) for value in keys.values()):
        raise ApiError("invalid_request", "Unknown key.")
    if len(str(keys)) > 100_000:
        raise ApiError("invalid_request", "The keys are too large.")
    return keys


async def lock(db: AsyncSession, user: User) -> None:
    await db.refresh(user, with_for_update=True)


def check_revision(user: User, revision: int | None) -> None:
    """Refuses keys that were locked with a password that has since changed."""
    if revision is not None and revision < user.password_revision:
        raise ApiError("password_changed", "Your password was changed on another device. Please log in again.", 409)


def check_replacement(user: User, keys: dict, revision: int | None) -> None:
    """A new password needs every existing key locked again with it, or data is lost."""
    if (revision is not None and revision != user.revision) or not user.keys.keys() <= keys.keys():
        raise ApiError("keys_changed", "Your keys changed on another device. Please try again.", 409)


def set_password(user: User, password_hash: str, keys: dict) -> None:
    user.password_hash = password_hash
    user.keys = keys
    user.revision += 1
    user.password_revision = user.revision


async def open_session(db: AsyncSession, user: User, user_agent: str, refresh_token: str | None, is_recovery: bool = False) -> dict:
    session = Session(
        user_id=user.id,
        refresh_hash=digest(refresh_token) if refresh_token else None,
        user_agent=user_agent[:255],
        is_recovery=is_recovery,
    )
    db.add(session)
    await db.commit()
    return token_response(user.id, session.id, refresh_token)


def token_response(user_id: str, session_id: str, refresh_token: str | None) -> dict:
    result = {
        "access_token": create_token(user_id, FULL_SCOPE, settings.ACCESS_TOKEN_MINUTES, session_id),
        "expires_in": settings.ACCESS_TOKEN_MINUTES * 60,
        "token_type": "Bearer",
        "scope": FULL_SCOPE if refresh_token else FULL_SCOPE.replace("offline_access ", ""),
    }
    if refresh_token:
        result["refresh_token"] = refresh_token
    return result


async def stop_renewal(db: AsyncSession, user_id: str, except_session: str) -> None:
    """After a password change, other devices must log in again within an hour.

    They are not signed out at once, because the apps erase notes that have not
    been synced when that happens.
    """
    await db.execute(update(Session).where(Session.user_id == user_id, Session.id != except_session).values(refresh_hash=None))


async def erase(db: AsyncSession, user: User, attachments: bool) -> None:
    """Deletes everything the person stored, but not the account. The caller commits.

    Files need their key, so keys are only removed together with the files.
    """
    for model in (SyncItem, Monograph, InboxItem, InboxKey, Device):
        await db.execute(delete(model).where(model.user_id == user.id))
    if attachments:
        await db.execute(delete(Attachment).where(Attachment.user_id == user.id))
        user.keys = {}
        user.revision += 1


async def remove_files(user_id: str) -> None:
    for folder in ("attachments", "uploads"):
        await asyncio.to_thread(shutil.rmtree, settings.DATA_DIR / folder / user_id, True)


async def clean_up(db: AsyncSession) -> None:
    """Removes what has expired. Runs when the server starts and then every day."""
    oldest = now_ms() - settings.SESSION_DAYS * 86_400_000
    hour_ago = now_ms() - (settings.ACCESS_TOKEN_MINUTES + 5) * 60_000
    await db.execute(delete(Session).where(Session.last_used_at < oldest))
    await db.execute(delete(Session).where(Session.refresh_hash.is_(None), Session.last_used_at < hour_ago))
    await db.execute(delete(Code).where(Code.expires_at < now_ms()))
    month_ago = now_ms() - 30 * 86_400_000
    # Ids start with the time in seconds, so older ids sort first.
    await db.execute(delete(InboxItem).where(InboxItem.id < f"{month_ago // 1000:08x}"))
    await db.commit()
