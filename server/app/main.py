import asyncio
import contextlib
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import auth, files, inbox, monographs, sync, system, users
from app.core import errors
from app.core.config import settings
from app.core.database import SessionLocal, engine
from app.services.users import clean_up

log = logging.getLogger("likhta")


async def clean_up_daily() -> None:
    while True:
        try:
            async with SessionLocal() as db:
                await clean_up(db)
            await asyncio.to_thread(files.clean_uploads)
        except Exception:
            log.exception("Cleaning up failed")
        await asyncio.sleep(86_400)


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(clean_up_daily())
    yield
    task.cancel()
    await engine.dispose()


app = FastAPI(title=f"{settings.INSTANCE_NAME} server", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.CORS_ORIGINS.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["ETag", "X-Object-Size", "Content-Length", "Retry-After"],
    max_age=86_400,
)
app.add_exception_handler(errors.ApiError, errors.on_api_error)
app.add_exception_handler(errors.Unauthorized, errors.on_unauthorized)
app.add_exception_handler(RequestValidationError, errors.on_invalid)
app.add_exception_handler(files.S3Error, files.on_s3_error)

app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"))
for module in (system, auth, users, sync, files, inbox, monographs):  # monographs last: it answers /{note_id}
    app.include_router(module.router)
