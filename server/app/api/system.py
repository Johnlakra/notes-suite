import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import limits
from app.core.config import settings
from app.core.database import get_db
from app.models import Report

router = APIRouter(tags=["Server"])


@router.get("/health", response_class=PlainTextResponse)
async def health():
    return "Healthy"


@router.get("/version")
@router.get("/api/version")
async def version():
    """`version` is the version of the protocol. The apps accept only 1."""
    return {"version": 1, "id": "likhta", "instance": settings.INSTANCE_NAME}


@router.get("/announcements/active")
async def announcements():
    return []


class NewReport(BaseModel):
    title: str = Field(min_length=1, max_length=1000)
    body: str = Field(max_length=200_000)
    email: str | None = Field(None, max_length=320)


@router.post("/create/notesnook")
async def report(request: Request, new: NewReport, db: AsyncSession = Depends(get_db)):
    """A problem report from the app. Read them in the `reports` table."""
    limits.limit(f"report:{request.client.host if request.client else ''}", 5, 3600)
    db.add(Report(title=new.title, body=new.body, email=new.email or ""))
    await db.commit()
    logging.getLogger("likhta").warning("New problem report: %s", new.title)
    return {"type": "email"}
