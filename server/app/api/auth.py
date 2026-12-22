"""Logging in, sessions, email address and two-step verification."""

import re
import secrets

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import limits
from app.core.config import settings
from app.core.database import get_db
from app.core.errors import ApiError, Unauthorized
from app.core.security import (
    MFA_SCOPE, PASSWORD_SCOPE, Auth, authenticate, bearer, create_token, current, current_full, digest,
    hash_password, new_salt, read_token, verify_password,
)  # fmt: skip
from app.core.utils import now_ms
from app.models import Session, User
from app.services import codes, email as mail, events, mfa, users

router = APIRouter(tags=["Account"])
LOGIN_MINUTES = 15


def clean_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 320 or not re.fullmatch(r"[^@\s]+@[^@\s]+", value):
        raise ApiError("invalid_email", "Please enter a valid email address.")
    return value


def ip(request: Request) -> str:
    return request.client.host if request.client else ""


def agent(request: Request) -> str:
    return request.headers.get("user-agent", "")


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


async def login_user(request: Request, scope: str, db: AsyncSession) -> User | None:
    claims = read_token(bearer(request))
    if claims["scope"] != scope:
        raise Unauthorized
    return await db.get(User, claims["sub"])


async def send_confirmation(db: AsyncSession, user: User) -> None:
    code = await codes.create(db, user.id, "confirm", minutes=60 * 24 * 3, long=True)
    await db.commit()
    link = f"{settings.PUBLIC_URL.rstrip('/')}/account/confirm?userId={user.id}&code={code}"
    await mail.send(user.email, f"Confirm your {settings.INSTANCE_NAME} email", f"Open this link to confirm your email address:\n\n{link}\n")


@router.post("/users")
async def sign_up(request: Request, email: str = Form(), password: str = Form(max_length=1024), db: AsyncSession = Depends(get_db)):
    limits.limit(f"signup:{ip(request)}", 10, 3600)
    if not settings.ALLOW_SIGNUPS:
        raise ApiError("signups_disabled", "This server does not accept new accounts.", 403)
    email = clean_email(email)
    user = User(
        email=email,
        password_hash=await hash_password(password),
        salt=new_salt(),
        email_confirmed=not settings.has_email,
        keys={},
        mfa={},
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as error:
        raise ApiError("email_taken", "An account with this email already exists.") from error
    result = await users.open_session(db, user, agent(request), new_refresh_token())
    if settings.has_email:
        try:
            await send_confirmation(db, user)
        except ApiError:
            pass  # The account works. The app can send the email again.
    return result


@router.post("/connect/token")
async def token(
    request: Request,
    grant_type: str = Form(),
    email: str = Form(""),
    password: str = Form("", max_length=1024),
    refresh_token: str = Form(""),
    code: str = Form("", alias="mfa:code", max_length=64),
    method: str = Form("", alias="mfa:method"),
    db: AsyncSession = Depends(get_db),
):
    if grant_type == "email":
        limits.limit(f"login:{ip(request)}", 60, 900)
        user = await db.scalar(select(User).where(User.email == clean_email(email)))
        methods = mfa.methods(user) if user else []
        scope = MFA_SCOPE if methods else PASSWORD_SCOPE
        # An unknown address gets the same answer as a known one.
        result = login_token(user.id if user else "unknown", scope)
        if methods:
            result["additional_data"] = {"primaryMethod": methods[0], **({"secondaryMethod": methods[1]} if methods[1:] else {})}
        return result

    if grant_type == "mfa":
        user = await login_user(request, MFA_SCOPE, db)
        if not user:
            raise Unauthorized
        limits.check(f"mfa:{user.id}", 10, 900)
        if not await mfa.verify(db, user, method, code):
            limits.hit(f"mfa:{user.id}")
            raise ApiError("invalid_mfa", "Please provide a valid multi-factor authentication code.")
        return login_token(user.id, PASSWORD_SCOPE)

    if grant_type == "mfa_password":
        user = await login_user(request, PASSWORD_SCOPE, db)
        key = f"password:{user.id if user else 'unknown'}:{ip(request)}"
        limits.check(key, 20, 900)
        if not await verify_password(password, user.password_hash if user else None):
            limits.hit(key)
            raise ApiError("invalid_password", "Password is incorrect.")
        return await users.open_session(db, user, agent(request), new_refresh_token())

    if grant_type == "refresh_token":
        session = await db.scalar(select(Session).where(Session.refresh_hash == digest(refresh_token)))
        if not session or session.last_used_at < now_ms() - settings.SESSION_DAYS * 86_400_000:
            raise ApiError("invalid_grant")
        session.last_used_at = now_ms()
        await db.commit()
        # The refresh token stays the same: a lost reply must not sign anyone out.
        return users.token_response(session.user_id, session.id, refresh_token)

    raise ApiError("unsupported_grant_type")


def login_token(user_id: str, scope: str) -> dict:
    return {
        "access_token": create_token(user_id, scope, LOGIN_MINUTES),
        "expires_in": LOGIN_MINUTES * 60,
        "token_type": "Bearer",
        "scope": scope,
    }


@router.post("/account/logout")
async def log_out(auth: Auth = Depends(current), db: AsyncSession = Depends(get_db)):
    await db.delete(auth.session)
    await db.commit()
    return {}


@router.get("/account/sessions")
async def list_sessions(auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    rows = await db.scalars(select(Session).where(Session.user_id == auth.user.id).order_by(Session.last_used_at.desc()))
    return [
        {"id": s.id, "userAgent": s.user_agent, "createdAt": s.created_at, "lastUsedAt": s.last_used_at, "current": s.id == auth.session.id}
        for s in rows
    ]


@router.post("/account/sessions/clear")
async def clear_sessions(everything: bool = Query(False, alias="all"), auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    query = select(Session.id).where(Session.user_id == auth.user.id)
    if not everything:
        query = query.where(Session.id != auth.session.id)
    ids = set((await db.scalars(query)).all())
    await db.execute(delete(Session).where(Session.id.in_(ids)))
    await db.commit()
    events.publish(auth.user.id, "logout", {"reason": "You were logged out from another device."}, ids)
    return {}


# Email address


@router.post("/account/verify")
async def send_email_code(new_email: str = Form("", alias="newEmail"), auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    limits.limit(f"email:{auth.user.id}", 5, 900)
    if not new_email or new_email == "undefined":
        await send_confirmation(db, auth.user)
        return {}
    new_email = clean_email(new_email)
    code = await codes.create(db, auth.user.id, "change_email", new_email)
    await db.commit()
    await mail.send(new_email, f"{settings.INSTANCE_NAME} code: {code}", f"Your code to change your email address is {code}.\nIt works for 15 minutes.\n")
    return {}


@router.get("/account/confirm", include_in_schema=False)
async def confirm_email(user_id: str = Query(alias="userId"), code: str = Query(), db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if not user or not await codes.use(db, user.id, "confirm", code):
        return HTMLResponse("<!doctype html><title>Link expired</title><p>This link has expired or was already used.</p>", 400)
    user.email_confirmed = True
    await db.commit()
    events.publish(user.id, "emailConfirmed")
    return RedirectResponse(f"{settings.APP_URL.rstrip('/')}/account/verified")


@router.patch("/account")
async def change_account(
    kind: str = Form(alias="type"),
    new_email: str = Form(""),
    password: str = Form("", max_length=1024),
    verification_code: str = Form(""),
    auth: Auth = Depends(current_full),
    db: AsyncSession = Depends(get_db),
):
    if kind == "change_marketing_consent":
        return {}  # This server sends no marketing.
    if kind != "change_email" or not password:
        raise ApiError("invalid_request")
    user, new_email = auth.user, clean_email(new_email)
    if not await codes.use(db, user.id, "change_email", verification_code, new_email):
        raise ApiError("invalid_token", "Invalid token.")
    # The app mixes the email into the password before sending it, so a new
    # address needs a new password hash.
    user.email, user.password_hash, user.email_confirmed = new_email, await hash_password(password), True
    try:
        await db.commit()
    except IntegrityError as error:
        raise ApiError("email_taken", "An account with this email already exists.") from error
    return {}


# Forgotten password


@router.post("/account/recover")
async def recover(request: Request, email: str = Form(), db: AsyncSession = Depends(get_db)):
    limits.limit(f"recover:{ip(request)}", 10, 3600)
    email = clean_email(email)
    limits.limit(f"recover:{email}", 3, 3600)
    user = await db.scalar(select(User).where(User.email == email))
    if user:
        code = await codes.create(db, user.id, "recover", minutes=60, long=True)
        await db.commit()
        link = f"{settings.APP_URL.rstrip('/')}/account/recovery?userId={user.id}&code={code}"
        await mail.send(email, f"Recover your {settings.INSTANCE_NAME} account", f"Open this link to set a new password:\n\n{link}\n\nIt works once, for 1 hour. If you didn't ask for this, ignore this email.\n")
    return {}


@router.post("/account/token")
async def recovery_token(request: Request, authorization_code: str = Form(), user_id: str = Form(), db: AsyncSession = Depends(get_db)):
    limits.limit(f"recovery:{ip(request)}", 20, 3600)
    user = await db.get(User, user_id)
    if not user or not await codes.use(db, user.id, "recover", authorization_code):
        raise ApiError("invalid_code", "This link has expired or was already used.")
    return await users.open_session(db, user, agent(request), None, is_recovery=True)


# Two-step verification


async def send_mfa_code(db: AsyncSession, user: User) -> None:
    if not settings.has_email:
        raise ApiError("email_not_set_up", "This server can't send emails. Please use an authenticator app.")
    limits.limit(f"email:{user.id}", 5, 900)
    code = await codes.create(db, user.id, "mfa")
    await db.commit()
    await mail.send(user.email, f"{settings.INSTANCE_NAME} code: {code}", f"Your login code is {code}.\nIt works for 15 minutes.\n")


@router.post("/mfa")
async def set_up_mfa(kind: str = Form(alias="type"), auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    if kind == "app":
        result = mfa.start_app(auth.user)
        await db.commit()
        return result
    if kind == "email":
        await send_mfa_code(db, auth.user)
        return {}
    raise ApiError("unsupported_method", "This server can't send text messages. Please use an authenticator app.")


@router.patch("/mfa")
async def enable_mfa(
    kind: str = Form(alias="type"),
    code: str = Form(max_length=64),
    fallback: bool = Form(False, alias="isFallback"),
    auth: Auth = Depends(current_full),
    db: AsyncSession = Depends(get_db),
):
    limits.check(f"mfa:{auth.user.id}", 10, 900)
    if not await mfa.enable(db, auth.user, kind, code, fallback):
        limits.hit(f"mfa:{auth.user.id}")
        raise ApiError("invalid_mfa", "Please provide a valid multi-factor authentication code.")
    return {}


@router.delete("/mfa")
async def disable_mfa(auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    auth.user.mfa = {}
    await db.commit()
    return {}


@router.get("/mfa/codes")
async def recovery_codes(auth: Auth = Depends(current_full), db: AsyncSession = Depends(get_db)):
    """Makes new codes. The old ones stop working."""
    result = mfa.new_recovery_codes(auth.user)
    await db.commit()
    return result


@router.post("/mfa/send")
async def send_login_code(request: Request, kind: str = Form(alias="type"), db: AsyncSession = Depends(get_db)):
    raw = bearer(request)
    if read_token(raw)["scope"] == MFA_SCOPE:
        user = await login_user(request, MFA_SCOPE, db)
    else:
        user = (await authenticate(raw, db)).user
    if not user or kind != "email" or kind not in mfa.methods(user):
        raise ApiError("unsupported_method", "This login method is not turned on.")
    await send_mfa_code(db, user)
    return {}
