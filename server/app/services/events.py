"""Live messages to a person's open apps (server-sent events)."""

import asyncio
import json
from collections import defaultdict

_listeners: dict[str, set[tuple[str, asyncio.Queue]]] = defaultdict(set)


def publish(user_id: str, kind: str, data: dict | None = None, sessions: set[str] | None = None) -> None:
    """Sends to all of the person's apps, or only to the given sessions."""
    message = json.dumps({"type": kind, "data": json.dumps(data or {})})
    for session_id, queue in list(_listeners.get(user_id, ())):
        if sessions is None or session_id in sessions:
            queue.put_nowait(message)
            if kind == "logout":
                queue.put_nowait(None)


async def stream(user_id: str, session_id: str):
    listener = (session_id, asyncio.Queue())
    _listeners[user_id].add(listener)
    try:
        yield ": connected\n\n"
        while True:
            try:
                message = await asyncio.wait_for(listener[1].get(), 20)
            except TimeoutError:
                yield ": still here\n\n"
                continue
            if message is None:
                return
            yield f"data: {message}\n\n"
    finally:
        _listeners[user_id].discard(listener)
        if not _listeners[user_id]:
            _listeners.pop(user_id, None)
