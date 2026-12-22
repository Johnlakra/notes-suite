"""The inbox: other apps send notes here with an API key."""

import asyncio
import json
import secrets
from typing import Literal

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError
from pysequoia import Cert, encrypt
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import limits
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import Auth, current_full
from app.core.utils import now_ms
from app.models import InboxItem, InboxKey, User
from app.services import events, sync

router = APIRouter(tags=["Inbox"])
MAX_KEYS = 10
MAX_BODY = 10 * 1024 * 1024


class NewKey(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    expiryDate: int = -1


@router.get("/inbox/api-keys")
async def list_keys(auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    rows = await db.scalars(select(InboxKey).where(InboxKey.user_id == auth.user.id).order_by(InboxKey.created_at))
    return [
        {"key": k.key, "name": k.name, "dateCreated": k.created_at, "expiryDate": k.expires_at, "lastUsedAt": k.last_used_at}
        for k in rows
    ]


@router.post("/inbox/api-keys")
async def create_key(new: NewKey, auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    if await db.scalar(select(func.count()).select_from(InboxKey).where(InboxKey.user_id == auth.user.id)) >= MAX_KEYS:
        raise ApiError("too_many_keys", f"You can have up to {MAX_KEYS} keys. Delete one first.")
    db.add(InboxKey(key=f"lk_{secrets.token_urlsafe(32)}", user_id=auth.user.id, name=new.name, expires_at=new.expiryDate))
    await db.commit()
    return {}


@router.delete("/inbox/api-keys/{key}")
async def delete_key(key: str, auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(InboxKey).where(InboxKey.user_id == auth.user.id, InboxKey.key == key))
    await db.commit()
    return {}


class Content(BaseModel):
    type: Literal["html"]
    data: str


class Item(BaseModel):
    title: str = Field(min_length=1)
    type: Literal["note"]
    source: str
    version: Literal[1]
    content: Content | None = None
    pinned: bool | None = None
    favorite: bool | None = None
    readonly: bool | None = None
    archived: bool | None = None
    notebookIds: list[str] | None = None
    tagIds: list[str] | None = None


@router.post("/inbox")
async def receive(request: Request, db: AsyncSession = Depends(get_db)):
    limits.limit(f"inbox:{request.client.host if request.client else ''}", 60, 60)
    value = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    key = await db.get(InboxKey, value) if value else None
    if not key or 0 < key.expires_at < now_ms():
        return JSONResponse({"error": "unauthorized"}, 401)
    user = await db.get(User, key.user_id)
    public = user.keys.get("inboxKeys", {}).get("public")
    if not public:
        return JSONResponse({"error": "inbox public key not found"}, 403)
    await db.commit()  # the body can be slow to arrive
    body = bytearray()
    async for part in request.stream():
        body += part
        if len(body) > MAX_BODY:
            raise ApiError("too_large", "The note is larger than 10 MB.", 413)
    try:
        item = Item.model_validate_json(bytes(body))
    except ValidationError as error:
        return JSONResponse({"error": "invalid item", "details": json.loads(error.json(include_url=False, include_context=False))}, 400)
    # From here on only the account's own devices can read it.
    text = item.model_dump_json(exclude_none=True).encode()
    cipher = await asyncio.to_thread(lambda: encrypt(text, recipients=[Cert.from_bytes(public.encode())]))
    seq = await sync.next_seq(db, user.id)
    db.add(InboxItem(user_id=user.id, seq=seq, alg="pgp-aes256", cipher=cipher.decode()))
    key.last_used_at = now_ms()
    await db.commit()
    events.publish(user.id, "triggerSync")
    return {"success": True}
