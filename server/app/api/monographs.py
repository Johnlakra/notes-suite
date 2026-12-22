"""Published notes, and the public pages that show them."""

import html
import json
from datetime import UTC, datetime

import nh3
from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import limits
from app.core.config import settings
from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import Auth, current_full
from app.core.utils import now_ms
from app.models import Monograph
from app.services import events, sync

router = APIRouter(tags=["Published notes"])
NoteId = Path(pattern="^[a-zA-Z0-9]{8,64}$")
DeviceId = Query("", alias="deviceId", max_length=64)


class Publish(BaseModel):
    id: str = Field(pattern="^[a-zA-Z0-9]{8,64}$")
    title: str = Field(min_length=1, max_length=2000)
    content: str | None = None
    encryptedContent: dict | None = None
    password: dict | None = None
    selfDestruct: bool = False


@router.post("/monographs/v2")
@router.patch("/monographs")
async def publish(note: Publish, device_id: str = DeviceId, auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    if bool(note.content) == bool(note.encryptedContent):
        raise ApiError("invalid_request", "A published note needs content.")
    item = await db.get(Monograph, note.id)
    if item and item.user_id != auth.user.id:
        raise ApiError("forbidden", "This note belongs to someone else.", 403)
    if not item or item.deleted:
        if item:
            await db.delete(item)
            await db.flush()
        item = Monograph(id=note.id, user_id=auth.user.id, views=0)
        db.add(item)
    item.seq = 0
    item.title, item.content, item.encrypted_content = note.title, note.content, note.encryptedContent
    item.password, item.self_destruct, item.deleted = note.password, note.selfDestruct, False
    item.published_at, item.device_id = now_ms(), device_id
    item.seq = await sync.next_seq(db, auth.user.id)
    await db.commit()
    return sync.monograph_json(item)


async def withdraw(db: AsyncSession, item: Monograph, device_id: str) -> None:
    item.deleted, item.content, item.encrypted_content, item.password = True, None, None, None
    item.title, item.device_id = "", device_id
    item.seq = await sync.next_seq(db, item.user_id)


async def owned(note_id: str, auth: Auth, db: AsyncSession) -> Monograph:
    item = await db.get(Monograph, note_id)
    if not item or item.deleted or item.user_id != auth.user.id:
        raise ApiError("not_found", "This note is not published.", 404)
    return item


@router.delete("/monographs/{note_id}")
async def unpublish(note_id: str = NoteId, device_id: str = DeviceId, auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    await withdraw(db, await owned(note_id, auth, db), device_id)
    await db.commit()
    return {}


@router.get("/monographs/{note_id}/metadata")
async def metadata(note_id: str = NoteId, auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    item = await owned(note_id, auth, db)
    return {"publishUrl": sync.monograph_json(item)["publishUrl"], "analytics": {"totalViews": item.views}}


# Public pages

TAGS = nh3.ALLOWED_TAGS | {"iframe"}
ATTRIBUTES = {tag: set(names) for tag, names in nh3.ALLOWED_ATTRIBUTES.items()}
ATTRIBUTES["*"] = {"class", "dir", "align", "data-filename", "data-callout-type"}
ATTRIBUTES["iframe"] = {"src", "width", "height", "title"}
ATTRIBUTES["img"] = {"src", "alt", "title", "width", "height"}
STYLES = {"color", "background-color", "font-size", "font-family", "text-align", "width"}


def _attribute(tag: str, name: str, value: str) -> str | None:
    if value.strip().lower().startswith("data:") and not (tag == "img" and value.startswith("data:image/")):
        return None
    if tag == "iframe" and name == "src" and not value.startswith("https://"):
        return None
    return value


def clean(content: str) -> str:
    return nh3.clean(
        json.loads(content).get("data", ""),
        tags=TAGS,
        attributes={**ATTRIBUTES, "*": ATTRIBUTES["*"] | {"style"}},
        attribute_filter=_attribute,
        filter_style_properties=STYLES,
        url_schemes={"http", "https", "mailto", "tel", "data"},
        link_rel="noopener noreferrer nofollow",
    )


# Even if something slipped past the cleaning, the page could only run our own scripts.
POLICY = (
    "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src https: data:; "
    "frame-src https:; connect-src 'self' data:; form-action 'none'; base-uri 'none'; frame-ancestors 'none'"
)
HEADERS = {"Content-Security-Policy": POLICY, "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex", "Cache-Control": "no-store"}


def page(title: str, body: str, scripts: str = "", status: int = 200) -> HTMLResponse:
    return HTMLResponse(
        f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><link rel="stylesheet" href="/static/note.css"></head>
<body><main><h1 class="title">{html.escape(title)}</h1>{body}
<footer>Published with {html.escape(settings.INSTANCE_NAME)}</footer></main>{scripts}</body></html>""",
        status,
        HEADERS,
    )


@router.get("/monographs/{note_id}/view")
async def view_note(request: Request, note_id: str = NoteId, db: AsyncSession = Depends(get_db)):
    limits.limit(f"view:{request.client.host if request.client else ''}", 60, 60)
    item = await db.get(Monograph, note_id, with_for_update=True)
    if not item or item.deleted:
        raise ApiError("not_found", "This note is no longer available.", 404)
    result = {"encrypted": item.encrypted_content} if item.encrypted_content else {"html": clean(item.content)}
    if item.self_destruct:
        await withdraw(db, item, "")
    else:
        item.views += 1
    await db.commit()
    if item.self_destruct:
        events.publish(item.user_id, "triggerSync")
    return result


@router.get("/{note_id}", include_in_schema=False)
async def show_note(note_id: str = NoteId, db: AsyncSession = Depends(get_db)):
    item = await db.get(Monograph, note_id)
    if not item or item.deleted:
        return page("Note not found", "<p>This note doesn't exist or is no longer published.</p>", status=404)
    date = f'<div class="date">{datetime.fromtimestamp(item.published_at / 1000, UTC):%d %B %Y}</div>'
    if not item.encrypted_content and not item.self_destruct:
        await db.execute(update(Monograph).where(Monograph.id == note_id).values(views=Monograph.views + 1))
        await db.commit()
        return page(item.title, f'{date}<article id="note">{clean(item.content)}</article>')
    # Shown only after a click, so that link previews don't use up a note that can be read once.
    once = "<p>This note can be opened only once. It is deleted when you open it.</p>" if item.self_destruct else ""
    field = '<input id="password" type="password" placeholder="Password" required autofocus>' if item.encrypted_content else ""
    gate = f'<form id="gate" data-id="{item.id}">{once}{field}<button>Open note</button><p id="error" role="alert"></p></form>'
    names = (["purify.min", "libsodium-sumo", "libsodium-wrappers"] if item.encrypted_content else []) + ["note"]
    scripts = "".join(f'<script src="/static/{name}.js"></script>' for name in names)
    return page(item.title, f'{date}{gate}<article id="note"></article>', scripts)
