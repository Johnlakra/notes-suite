"""The account's data and encryption keys."""

import json

from fastapi import APIRouter, Body, Depends, Form
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import limits
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import Auth, current, current_full, hash_password, verify_password
from app.models import InboxItem, SyncItem
from app.services import events, users

router = APIRouter(prefix="/users", tags=["Account"])


@router.get("")
async def get_user(auth: Auth = Depends(current), db: AsyncSession = Depends(get_db)):
    return await users.to_json(db, auth.user)


@router.post("/keys")
async def add_keys(keys: dict = Body(), revision: int | None = None, auth: Auth = Depends(current), db: AsyncSession = Depends(get_db)):
    """Adds the keys the account doesn't have. Existing keys are never replaced."""
    keys = users.check_keys(keys)
    await users.lock(db, auth.user)
    users.check_revision(auth.user, revision)
    if new := {name: value for name, value in keys.items() if name not in auth.user.keys}:
        auth.user.keys = {**auth.user.keys, **new}
        auth.user.revision += 1
        await db.commit()
    return await users.to_json(db, auth.user)


@router.post("/keys/pending/commit")
@router.post("/keys/pending/discard")
async def pending_keys(auth: Auth = Depends(current), db: AsyncSession = Depends(get_db)):
    """Here a password and its keys change in one step, so nothing is ever pending."""
    return await users.to_json(db, auth.user)


class InboxKeys(BaseModel):
    public: str = Field(max_length=50_000)
    private: dict


@router.put("/keys/inbox")
async def set_inbox_keys(keys: InboxKeys, revision: int | None = None, auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    await users.lock(db, auth.user)
    users.check_revision(auth.user, revision)
    auth.user.keys = {**auth.user.keys, **users.check_keys({"inboxKeys": keys.model_dump()})}
    auth.user.revision += 1
    await db.commit()
    events.publish(auth.user.id, "inboxUpdated")
    return await users.to_json(db, auth.user)


@router.delete("/keys/inbox")
async def remove_inbox_keys(auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    await users.lock(db, auth.user)
    auth.user.keys = {name: value for name, value in auth.user.keys.items() if name != "inboxKeys"}
    auth.user.revision += 1
    # Nothing can read these without the key.
    await db.execute(delete(InboxItem).where(InboxItem.user_id == auth.user.id))
    await db.commit()
    events.publish(auth.user.id, "inboxUpdated")
    return await users.to_json(db, auth.user)


@router.get("/verifier")
async def verifier(auth: Auth = Depends(current), db: AsyncSession = Depends(get_db)):
    """Something encrypted, for checking a recovery key when the account has no other keys."""
    data = await db.scalar(select(SyncItem.data).where(SyncItem.user_id == auth.user.id).limit(1))
    return json.loads(data) if data else None


class PasswordChange(BaseModel):
    oldPassword: str | None = Field(None, max_length=1024)
    newPassword: str = Field(min_length=1, max_length=1024)
    userKeys: dict = {}
    revision: int | None = None


@router.patch("/password/change")
async def change_password(change: PasswordChange, auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    limits.check(f"password:{auth.user.id}", 20, 900)
    if not await verify_password(change.oldPassword or "", auth.user.password_hash):
        limits.hit(f"password:{auth.user.id}")
        raise ApiError("invalid_password", "Incorrect old password.")
    return await replace_password(change, auth, db)


@router.patch("/password/reset")
async def reset_password(change: PasswordChange, auth: Auth = Depends(current), db: AsyncSession = Depends(get_db)):
    if not auth.session.is_recovery:
        raise ApiError("forbidden", "Please use the link in the recovery email.", 403)
    return await replace_password(change, auth, db)


async def replace_password(change: PasswordChange, auth: Auth, db: AsyncSession) -> dict:
    keys, password_hash = users.check_keys(change.userKeys), await hash_password(change.newPassword)
    old_hash = auth.user.password_hash
    await users.lock(db, auth.user)
    if auth.user.password_hash != old_hash:
        raise ApiError("password_changed", "Your password was changed on another device. Please log in again.", 409)
    users.check_replacement(auth.user, keys, change.revision)
    users.set_password(auth.user, password_hash, keys)
    await users.stop_renewal(db, auth.user.id, auth.session.id)
    await db.commit()
    return await users.to_json(db, auth.user)


@router.post("/reset")
async def reset(attachments: bool = Form(False, alias="removeAttachments"), auth: Auth = Depends(current), db: AsyncSession = Depends(get_db)):
    # The apps leave out values that are false.
    await users.lock(db, auth.user)
    await users.erase(db, auth.user, attachments)
    await db.commit()
    if attachments:
        await users.remove_files(auth.user.id)
    return {}


@router.post("/delete")
async def delete_account(password: str = Form(max_length=1024), auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    user = auth.user
    limits.check(f"password:{user.id}", 20, 900)
    if not await verify_password(password, user.password_hash):
        limits.hit(f"password:{user.id}")
        raise ApiError("invalid_password", "Password is incorrect.")
    await db.delete(user)
    await db.commit()
    await users.remove_files(user.id)
    events.publish(user.id, "logout", {"reason": "Account deleted."})
    return {}
