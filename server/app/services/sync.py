"""Sync.

Every change to a person's data gets the next number from `User.sync_seq`. The
person's row stays locked until the change is saved, so numbers appear in order.
A device remembers the number it has reached and asks for what came after it.
"""

import asyncio
import json
import logging
from collections import defaultdict

from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy import select, update
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import IS_SQLITE, SessionLocal
from app.core.errors import Unauthorized
from app.core.security import authenticate
from app.core.utils import now_ms
from app.models import Device, InboxItem, Monograph, SyncItem, User

log = logging.getLogger("likhta.sync")

# The order they are sent in.
TYPES = (
    "settingitem", "vault", "attachment", "notebook", "tag", "color", "note",
    "content", "shortcut", "reminder", "relation", "inboxitemhistory",
)  # fmt: skip
PAGE = 100
MAX_ITEMS = 1000
END = "\x1e"  # ends every SignalR message


class HubError(Exception):
    """An error whose text is sent to the app."""


async def next_seq(db: AsyncSession, user_id: str) -> int:
    """Locks the person's row until the caller commits."""
    await db.execute(update(User).where(User.id == user_id).values(sync_seq=User.sync_seq + 1))
    return await db.scalar(select(User.sync_seq).where(User.id == user_id))


async def register(db: AsyncSession, user_id: str, device_id: str) -> None:
    if not await db.get(Device, (user_id, device_id)):
        db.add(Device(user_id=user_id, id=device_id))
        await db.commit()


async def save_items(db: AsyncSession, user_id: str, device_id: str, kind: str, items: list[dict]) -> None:
    seq = await next_seq(db, user_id)
    rows = [
        {"user_id": user_id, "type": kind, "id": item["id"], "seq": seq, "device_id": device_id, "data": json.dumps(item)}
        for item in items
    ]
    if rows and IS_SQLITE:
        query = sqlite_insert(SyncItem)
        new = {name: query.excluded[name] for name in ("seq", "device_id", "data")}
        await db.execute(query.on_conflict_do_update(index_elements=["user_id", "type", "id"], set_=new), rows)
    elif rows:
        query = mysql_insert(SyncItem)
        new = {name: query.inserted[name] for name in ("seq", "device_id", "data")}
        await db.execute(query.on_duplicate_key_update(new), rows)
    await db.commit()


def monograph_json(item: Monograph) -> dict:
    if item.deleted:
        return {"id": item.id, "deleted": True, "dateModified": now_ms()}
    return {
        "id": item.id,
        "title": item.title,
        "selfDestruct": item.self_destruct,
        "datePublished": item.published_at,
        "publishUrl": f"{settings.PUBLIC_URL.rstrip('/')}/{item.id}",
        **({"password": item.password} if item.password else {}),
    }


_connections: dict[str, set["Connection"]] = defaultdict(set)


class Connection:
    """One app connected with SignalR's JSON protocol."""

    def __init__(self, socket: WebSocket, token: str, user_id: str):
        self.socket, self.token, self.user_id = socket, token, user_id
        self.waiting: dict[str, asyncio.Future] = {}
        self.tasks: set[asyncio.Task] = set()
        self.last_id = 0
        self.sending = asyncio.Lock()

    async def send(self, message: dict) -> None:
        async with self.sending:
            await self.socket.send_text(json.dumps(message) + END)

    async def call(self, target: str, argument) -> None:
        """Calls a method in the app and waits until the app has saved the data."""
        self.last_id += 1
        key = str(self.last_id)
        self.waiting[key] = asyncio.get_running_loop().create_future()
        try:
            await self.send({"type": 1, "invocationId": key, "target": target, "arguments": [argument]})
            result = await asyncio.wait_for(self.waiting[key], 300)
        except TimeoutError as error:
            raise HubError("The app took too long to answer.") from error
        finally:
            del self.waiting[key]
        if not result:
            raise HubError("The app could not save the data it received.")

    # Methods the app can call

    async def fetch(self, device_id: str) -> bool:
        async with SessionLocal() as db:
            await register(db, self.user_id, device_id)
            start = await db.scalar(select(Device.cursor).where(Device.user_id == self.user_id, Device.id == device_id)) or 0
            end = await db.scalar(select(User.sync_seq).where(User.id == self.user_id))

        for kind in TYPES:
            async for rows in self._pages(SyncItem, start, end, device_id, SyncItem.type == kind):
                items = [json.loads(row.data) for row in rows]
                await self.call("SendItems", {"type": kind, "items": items, "count": len(items)})
        async for rows in self._pages(Monograph, start, end, device_id):
            # A new device doesn't need to hear about notes that are no longer published.
            if items := [monograph_json(row) for row in rows if start or not row.deleted]:
                await self.call("SendMonographs", items)
        async for rows in self._pages(InboxItem, start, end):
            await self.call("SendInboxItems", [{"id": r.id, "v": r.version, "cipher": r.cipher, "alg": r.alg} for r in rows])

        async with SessionLocal() as db:
            mine = (Device.user_id == self.user_id, Device.id == device_id)
            await db.execute(update(Device).where(*mine, Device.cursor <= end).values(cursor=end, last_sync_at=now_ms()))
            await db.commit()
        return True

    async def _pages(self, model, start: int, end: int, device_id: str | None = None, *where):
        """Rows changed after `start`, up to `end`, by other devices."""
        where = (model.user_id == self.user_id, model.seq > start, model.seq <= end, *where)
        if device_id:
            where = (*where, model.device_id != device_id)
        last = None
        while True:
            query = select(model).where(*where).order_by(model.seq, model.id).limit(PAGE)
            if last:
                query = query.where((model.seq > last[0]) | ((model.seq == last[0]) & (model.id > last[1])))
            async with SessionLocal() as db:
                rows = (await db.scalars(query)).all()
            if rows:
                yield rows
            if len(rows) < PAGE:
                return
            last = (rows[-1].seq, rows[-1].id)

    async def push(self, device_id: str, chunk: dict) -> int:
        kind, items = chunk.get("type"), chunk.get("items")
        if kind not in TYPES or not isinstance(items, list) or len(items) > MAX_ITEMS:
            raise HubError("Unknown data.")
        if not all(isinstance(i, dict) and isinstance(i.get("id"), str) and 0 < len(i["id"]) <= 128 for i in items):
            raise HubError("Unknown data.")
        async with SessionLocal() as db:
            await register(db, self.user_id, device_id)
            await save_items(db, self.user_id, device_id, kind, items)
        return 1

    async def push_completed(self, device_id: str) -> None:
        for other in list(_connections.get(self.user_id, ())):
            if other is not self:
                try:
                    await other.send({"type": 1, "target": "PushCompletedV2", "arguments": [device_id]})
                except (RuntimeError, WebSocketDisconnect):
                    pass  # it has just disconnected

    METHODS = {
        "RequestFetchV4": (fetch, (str,)),
        "PushItems": (push, (str, dict)),
        "PushCompletedV2": (push_completed, (str,)),
    }

    async def answer(self, message: dict) -> None:
        key, name, arguments = message.get("invocationId"), message.get("target"), message.get("arguments") or []
        reply = {"type": 3, "invocationId": key}
        try:
            if name not in self.METHODS:
                raise HubError("Method does not exist.")
            method, types = self.METHODS[name]
            if len(arguments) != len(types) or not all(map(isinstance, arguments, types)):
                raise HubError("Wrong arguments.")
            if not 0 < len(arguments[0]) <= 64:
                raise HubError("Wrong device id.")
            async with SessionLocal() as db:
                await authenticate(self.token, db)
            reply["result"] = await method(self, *arguments)
        except (WebSocketDisconnect, RuntimeError):
            if self.socket.client_state.name != "CONNECTED":
                return
            raise
        except Unauthorized:
            reply["error"] = "HubException: Invalid token."
        except HubError as error:
            reply["error"] = f"HubException: {error}"
        except Exception:
            log.exception("%s failed", name)
            reply["error"] = "HubException: Something went wrong on the server."
        if key:
            await self.send(reply)

    async def ping(self) -> None:
        while True:
            await asyncio.sleep(15)
            await self.send({"type": 6})

    def start(self, work) -> None:
        task = asyncio.create_task(work)
        self.tasks.add(task)
        task.add_done_callback(self._done)

    def _done(self, task: asyncio.Task) -> None:
        self.tasks.discard(task)
        if not task.cancelled() and (error := task.exception()):
            log.info("Connection ended: %s", type(error).__name__)

    async def run(self) -> None:
        handshake = json.loads((await self.socket.receive_text()).split(END)[0])
        if handshake.get("protocol") != "json":
            await self.socket.send_text(json.dumps({"error": "Only the JSON protocol is supported."}) + END)
            return
        await self.socket.send_text("{}" + END)
        _connections[self.user_id].add(self)
        self.start(self.ping())
        try:
            while True:
                for part in (await self.socket.receive_text()).split(END):
                    if not part:
                        continue
                    message = json.loads(part)
                    if message["type"] == 1:
                        # Not awaited: while this runs, the app's answers arrive here.
                        self.start(self.answer(message))
                    elif message["type"] == 3:
                        future = self.waiting.get(message.get("invocationId"))
                        if future and not future.done():
                            future.set_result(None if message.get("error") else message.get("result"))
                    elif message["type"] == 7:
                        return
        finally:
            _connections[self.user_id].discard(self)
            if not _connections[self.user_id]:
                _connections.pop(self.user_id, None)
            for task in self.tasks:
                task.cancel()
