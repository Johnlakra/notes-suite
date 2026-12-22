import json

from fastapi import APIRouter, Depends, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import SessionLocal, get_db
from app.core.errors import Unauthorized
from app.core.security import Auth, authenticate, bearer, current
from app.models import Device
from app.services import events, sync

router = APIRouter(tags=["Sync"])
DeviceId = Query(alias="deviceId", min_length=1, max_length=64)


@router.post("/devices")
async def add_device(device_id: str = DeviceId, auth: Auth = Depends(current), db: AsyncSession = Depends(get_db)):
    await sync.register(db, auth.user.id, device_id)
    return {}


@router.delete("/devices")
async def remove_device(device_id: str = DeviceId, auth: Auth = Depends(current), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(Device).where(Device.user_id == auth.user.id, Device.id == device_id))
    await db.commit()
    return {}


@router.websocket("/hubs/sync/v2")
async def hub(socket: WebSocket, access_token: str = ""):
    # Browsers can't set headers on a WebSocket. Other clients send the token as a header.
    access_token = access_token or socket.headers.get("authorization", "").removeprefix("Bearer ")
    try:
        async with SessionLocal() as db:
            auth = await authenticate(access_token, db)
    except Unauthorized:
        await socket.close(1008)
        return
    await socket.accept()
    try:
        await sync.Connection(socket, access_token, auth.user.id).run()
    except WebSocketDisconnect:
        pass
    except (json.JSONDecodeError, KeyError, TypeError, AttributeError):
        await socket.close(1007)


@router.get("/sse")
async def live_events(request: Request):
    async with SessionLocal() as db:
        auth = await authenticate(bearer(request), db)
    return StreamingResponse(
        events.stream(auth.user.id, auth.session.id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
