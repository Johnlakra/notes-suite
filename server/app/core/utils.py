import secrets
import time


def now_ms() -> int:
    return int(time.time() * 1000)


def new_id() -> str:
    """24 hex characters starting with the time. The apps read an account's age from it."""
    return f"{int(time.time()):08x}{secrets.token_hex(8)}"
