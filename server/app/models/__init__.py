"""Database tables. Times are Unix milliseconds, as in the apps."""

from sqlalchemy import JSON, BigInteger, Boolean, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.utils import new_id, now_ms

LongText = Text().with_variant(mysql.LONGTEXT(), "mysql")


def Key(length: int = 64):
    """An id. Upper and lower case count as different."""
    return String(length).with_variant(mysql.VARCHAR(length, charset="utf8mb4", collation="utf8mb4_bin"), "mysql")


def owner(**kwargs):
    return mapped_column(Key(), ForeignKey("users.id", ondelete="CASCADE"), **kwargs)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(Key(), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    email_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    password_hash: Mapped[str] = mapped_column(String(255))
    # The app turns the password and this salt into the key that unlocks `keys`.
    salt: Mapped[str] = mapped_column(String(64))
    # Encryption keys, each locked with a key the server never sees.
    keys: Mapped[dict] = mapped_column(JSON, default=dict)
    # Goes up when `keys` changes. `password_revision` is its value at the last
    # password change: keys locked before that are out of date.
    revision: Mapped[int] = mapped_column(Integer, default=1)
    password_revision: Mapped[int] = mapped_column(Integer, default=1)
    # Two-step verification: primary, secondary, secret, pending, last_step, codes
    mfa: Mapped[dict] = mapped_column(JSON, default=dict)
    # The number of the latest change. See services/sync.py.
    sync_seq: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[int] = mapped_column(BigInteger, default=now_ms)


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(Key(), primary_key=True, default=new_id)
    user_id: Mapped[str] = owner(index=True)
    # Empty once the session can no longer be renewed.
    refresh_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    # Opened from an account recovery link. May set a new password.
    is_recovery: Mapped[bool] = mapped_column(Boolean, default=False)
    user_agent: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[int] = mapped_column(BigInteger, default=now_ms)
    last_used_at: Mapped[int] = mapped_column(BigInteger, default=now_ms)


class Code(Base):
    """A one-time code or link sent by email."""

    __tablename__ = "codes"
    __table_args__ = (UniqueConstraint("user_id", "purpose"),)

    id: Mapped[str] = mapped_column(Key(), primary_key=True, default=new_id)
    user_id: Mapped[str] = owner()
    purpose: Mapped[str] = mapped_column(String(32))
    code_hash: Mapped[str] = mapped_column(String(64))
    target: Mapped[str] = mapped_column(String(320), default="")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[int] = mapped_column(BigInteger, default=now_ms)
    expires_at: Mapped[int] = mapped_column(BigInteger)


class Device(Base):
    __tablename__ = "devices"

    user_id: Mapped[str] = owner(primary_key=True)
    id: Mapped[str] = mapped_column(Key(), primary_key=True)
    # The device has every change up to this number.
    cursor: Mapped[int] = mapped_column(BigInteger, default=0)
    last_sync_at: Mapped[int] = mapped_column(BigInteger, default=now_ms)


class SyncItem(Base):
    """One encrypted note, notebook, tag and so on."""

    __tablename__ = "sync_items"
    __table_args__ = (Index("ix_sync_items_fetch", "user_id", "type", "seq"),)

    user_id: Mapped[str] = owner(primary_key=True)
    type: Mapped[str] = mapped_column(String(32), primary_key=True)
    id: Mapped[str] = mapped_column(Key(128), primary_key=True)
    seq: Mapped[int] = mapped_column(BigInteger)
    device_id: Mapped[str] = mapped_column(Key(), default="")
    data: Mapped[str] = mapped_column(LongText)


class Attachment(Base):
    __tablename__ = "attachments"

    user_id: Mapped[str] = owner(primary_key=True)
    name: Mapped[str] = mapped_column(Key(128), primary_key=True)
    size: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[int] = mapped_column(BigInteger, default=now_ms)


class Monograph(Base):
    """A published note."""

    __tablename__ = "monographs"
    __table_args__ = (Index("ix_monographs_fetch", "user_id", "seq"),)

    id: Mapped[str] = mapped_column(Key(), primary_key=True)
    user_id: Mapped[str] = owner()
    title: Mapped[str] = mapped_column(Text)
    content: Mapped[str | None] = mapped_column(LongText)
    encrypted_content: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    password: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    self_destruct: Mapped[bool] = mapped_column(Boolean, default=False)
    deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    views: Mapped[int] = mapped_column(Integer, default=0)
    published_at: Mapped[int] = mapped_column(BigInteger, default=now_ms)
    seq: Mapped[int] = mapped_column(BigInteger)
    device_id: Mapped[str] = mapped_column(Key(), default="")


class InboxKey(Base):
    __tablename__ = "inbox_keys"

    key: Mapped[str] = mapped_column(Key(), primary_key=True)
    user_id: Mapped[str] = owner(index=True)
    name: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[int] = mapped_column(BigInteger, default=now_ms)
    expires_at: Mapped[int] = mapped_column(BigInteger, default=-1)
    last_used_at: Mapped[int] = mapped_column(BigInteger, default=0)


class InboxItem(Base):
    __tablename__ = "inbox_items"
    __table_args__ = (Index("ix_inbox_items_fetch", "user_id", "seq"),)

    id: Mapped[str] = mapped_column(Key(), primary_key=True, default=new_id)
    user_id: Mapped[str] = owner()
    seq: Mapped[int] = mapped_column(BigInteger)
    version: Mapped[int] = mapped_column(Integer, default=1)
    alg: Mapped[str] = mapped_column(String(64))
    cipher: Mapped[str] = mapped_column(LongText)


class Report(Base):
    """A problem report sent from the app."""

    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(Key(), primary_key=True, default=new_id)
    title: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(LongText)
    email: Mapped[str] = mapped_column(String(320), default="")
    created_at: Mapped[int] = mapped_column(BigInteger, default=now_ms)
