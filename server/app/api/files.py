"""Attachments. They arrive encrypted. The paths and errors follow Amazon S3, as the apps expect.

Uploads can take minutes, so nothing here keeps a database session open during one.
"""

import asyncio
import hashlib
import hmac
import json
import re
import shutil
import time
from pathlib import Path
from xml.sax.saxutils import escape

from fastapi import APIRouter, Request, Response
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel
from sqlalchemy import delete, func, select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import authenticate, bearer, sign
from app.core.utils import new_id
from app.models import Attachment

router = APIRouter(tags=["Attachments"])
LINK_SECONDS = 24 * 3600
MB = 1024 * 1024


class S3Error(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        self.code, self.message, self.status = code, message, status


async def on_s3_error(_: Request, error: S3Error) -> Response:
    xml = f"<Error><Code>{error.code}</Code><Message>{escape(error.message)}</Message></Error>"
    return Response(xml, error.status, media_type="application/xml")


async def user_of(request: Request) -> str:
    async with SessionLocal() as db:
        return (await authenticate(bearer(request), db)).user.id


def check_name(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", name):
        raise S3Error("InvalidArgument", "The file name is not valid.")
    return name


def file_path(user_id: str, name: str) -> Path:
    return settings.DATA_DIR / "attachments" / user_id / check_name(name)


def upload_path(user_id: str, upload_id: str) -> Path:
    return settings.DATA_DIR / "uploads" / user_id / check_name(upload_id)


def link(action: str, user_id: str, name: str, part: str = "0") -> str:
    expires = int(time.time()) + LINK_SECONDS
    signature = sign(action, user_id, name, part, expires)
    return f"{settings.PUBLIC_URL.rstrip('/')}/files/{action}/{user_id}/{name}/{part}?expires={expires}&signature={signature}"


def check_link(action: str, user_id: str, name: str, part: str, expires: int, signature: str) -> None:
    if expires < time.time() or not hmac.compare_digest(sign(action, user_id, name, part, expires), signature):
        raise S3Error("AccessDenied", "This link has expired.", 403)


async def space_left(user_id: str, name: str) -> int:
    """How large the file may be, in bytes."""
    allowed = settings.MAX_FILE_MB * MB
    if settings.STORAGE_LIMIT_MB:
        async with SessionLocal() as db:
            used = await db.scalar(select(func.sum(Attachment.size)).where(Attachment.user_id == user_id, Attachment.name != name))
        allowed = min(allowed, settings.STORAGE_LIMIT_MB * MB - int(used or 0))
    return allowed


def too_large() -> S3Error:
    return S3Error("EntityTooLarge", "The file is too large or your storage is full.", 413)


async def receive(request: Request, target: Path, allowed: int) -> tuple[int, str]:
    """Writes the request's body to `target`. The file appears only when it is complete."""
    if int(request.headers.get("content-length") or 0) > allowed:
        raise too_large()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.{new_id()}")
    size, digest = 0, hashlib.md5(usedforsecurity=False)
    try:
        with temporary.open("wb") as file:
            async for data in request.stream():
                size += len(data)
                if size > allowed:
                    raise too_large()
                digest.update(data)
                await asyncio.to_thread(file.write, data)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return size, digest.hexdigest()


async def remember(user_id: str, name: str, size: int) -> None:
    async with SessionLocal() as db:
        await db.merge(Attachment(user_id=user_id, name=name, size=size))
        await db.commit()


async def store(request: Request, user_id: str, name: str) -> Response:
    size, etag = await receive(request, file_path(user_id, name), await space_left(user_id, name))
    await remember(user_id, name, size)
    return Response(headers={"ETag": f'"{etag}"'})


@router.get("/s3")
async def download_link(request: Request, name: str):
    user_id = await user_of(request)
    if not file_path(user_id, name).is_file():
        raise S3Error("NoSuchKey", "This file is not on the server.", 404)
    return PlainTextResponse(link("get", user_id, name))


@router.head("/s3")
async def file_size(request: Request, name: str):
    path = file_path(await user_of(request), name)
    # The apps read 0 as "not uploaded yet".
    return Response(headers={"X-Object-Size": str(path.stat().st_size if path.is_file() else 0)})


@router.put("/s3")
async def upload(request: Request, name: str):
    """Stores the body. Without a body, answers with a link to upload to."""
    user_id = await user_of(request)
    check_name(name)
    if request.headers.get("content-length", "0") == "0" and "transfer-encoding" not in request.headers:
        return PlainTextResponse(link("put", user_id, name))
    return await store(request, user_id, name)


async def remove(user_id: str, names: list[str]) -> None:
    paths = [file_path(user_id, name) for name in names]
    async with SessionLocal() as db:
        await db.execute(delete(Attachment).where(Attachment.user_id == user_id, Attachment.name.in_(names)))
        await db.commit()
    for path in paths:
        path.unlink(missing_ok=True)


@router.delete("/s3")
async def delete_file(request: Request, name: str):
    await remove(await user_of(request), [name])
    return {}


class Names(BaseModel):
    names: list[str]


@router.post("/s3/bulk-delete")
async def delete_files(request: Request, body: Names):
    await remove(await user_of(request), body.names)
    return {}


# Large files arrive in parts.


@router.get("/s3/multipart")
async def start_parts(request: Request, name: str, parts: int, uploadId: str = ""):
    user_id = await user_of(request)
    check_name(name)
    if not 1 <= parts <= 10_000:
        raise S3Error("InvalidArgument", "The number of parts is not valid.")
    upload_id = uploadId or new_id()
    folder = upload_path(user_id, upload_id)
    if uploadId:
        if not folder.is_dir() or (folder / "name").read_text() != name:
            raise S3Error("NoSuchUpload", "This upload has expired. Please try again.", 404)
    else:
        folder.mkdir(parents=True)
        (folder / "name").write_text(name)
    return {"uploadId": upload_id, "parts": [link("part", user_id, upload_id, str(n)) for n in range(1, parts + 1)]}


class PartETag(BaseModel):
    PartNumber: int
    ETag: str


class Parts(BaseModel):
    Key: str
    UploadId: str
    PartETags: list[PartETag]


def join(folder: Path, parts: list[PartETag], target: Path, allowed: int) -> int:
    paths = []
    for number, part in enumerate(parts, 1):
        path, etag = folder / str(number), folder / f"{number}.etag"
        if part.PartNumber != number or not etag.is_file() or etag.read_text() != part.ETag.strip('"'):
            raise S3Error("InvalidPart", "A part of the file is missing. Please try again.")
        paths.append(path)
    size = sum(path.stat().st_size for path in paths)
    if size > allowed:
        raise too_large()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = folder / "joined"
    with temporary.open("wb") as output:
        for path in paths:
            with path.open("rb") as file:
                shutil.copyfileobj(file, output, MB)
    temporary.replace(target)
    shutil.rmtree(folder, ignore_errors=True)
    return size


@router.post("/s3/multipart")
async def finish_parts(request: Request, body: Parts):
    user_id = await user_of(request)
    folder, target = upload_path(user_id, body.UploadId), file_path(user_id, body.Key)
    if not folder.is_dir() or (folder / "name").read_text() != body.Key:
        raise S3Error("NoSuchUpload", "This upload has expired. Please try again.", 404)
    if not body.PartETags:
        raise S3Error("InvalidPart", "The file has no parts.")
    size = await asyncio.to_thread(join, folder, body.PartETags, target, await space_left(user_id, body.Key))
    await remember(user_id, body.Key, size)
    return {}


# Links that work without logging in


@router.get("/files/get/{user_id}/{name}/{part}", include_in_schema=False)
async def read_link(user_id: str, name: str, part: str, expires: int, signature: str):
    check_link("get", user_id, name, part, expires, signature)
    path = file_path(user_id, name)
    if not path.is_file():
        raise S3Error("NoSuchKey", "This file is not on the server.", 404)
    return FileResponse(path, media_type="application/octet-stream", filename=name, headers={"Cache-Control": "private, no-store"})


@router.put("/files/put/{user_id}/{name}/{part}", include_in_schema=False)
async def write_link(request: Request, user_id: str, name: str, part: str, expires: int, signature: str):
    check_link("put", user_id, name, part, expires, signature)
    return await store(request, user_id, name)


@router.put("/files/part/{user_id}/{upload_id}/{part}", include_in_schema=False)
async def write_part(request: Request, user_id: str, upload_id: str, part: str, expires: int, signature: str):
    check_link("part", user_id, upload_id, part, expires, signature)
    folder = upload_path(user_id, upload_id)
    if not folder.is_dir():
        raise S3Error("NoSuchUpload", "This upload has expired. Please try again.", 404)
    _, etag = await receive(request, folder / part, 100 * MB)
    (folder / f"{part}.etag").write_text(etag)
    return Response(headers={"ETag": json.dumps(etag)})


def clean_uploads() -> None:
    """Removes uploads that were not finished within a week."""
    for folder in (settings.DATA_DIR / "uploads").glob("*/*"):
        if folder.stat().st_mtime < time.time() - 7 * 86_400:
            shutil.rmtree(folder, ignore_errors=True)
