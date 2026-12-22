"""Updates the database, then starts the server: python -m app"""

import argparse
import logging
import re
import sys
from pathlib import Path

import uvicorn
from alembic import command
from alembic.config import Config
from pydantic import ValidationError

ROOT = Path(__file__).parent.parent


class HideSecrets(logging.Filter):
    """Sync tokens and file signatures are part of the address. Keeps them out of the log."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = re.sub(r"(access_token|signature|code)=[^&\s\"]+", r"\1=hidden", record.getMessage())
        record.args = ()
        return True


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5264)
    parser.add_argument("--trusted-proxy", default="127.0.0.1", help="address of the proxy in front of the server, for real client addresses")
    options = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        from app.core.config import settings
    except ValidationError as error:
        problems = "\n".join(f"  {e['loc'][0]}: {e['msg']}" for e in error.errors())  # without the values
        sys.exit(f"Check your .env file:\n{problems}\n\nMake a SECRET_KEY with: openssl rand -hex 32")
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config = Config(ROOT / "alembic.ini")
    config.set_main_option("script_location", str(ROOT / "alembic"))
    command.upgrade(config, "head")

    log_config = uvicorn.config.LOGGING_CONFIG
    log_config["filters"] = {"secrets": {"()": HideSecrets}}
    for handler in log_config["handlers"].values():
        handler["filters"] = ["secrets"]
    for formatter in log_config["formatters"].values():
        formatter.update({"()": "logging.Formatter", "fmt": "%(levelname)s %(message)s"})
        formatter.pop("use_colors", None)
    # One process only: open connections and rate limits are kept in memory.
    uvicorn.run(
        "app.main:app", host=options.host, port=options.port, workers=1, log_config=log_config,
        proxy_headers=True, forwarded_allow_ips=options.trusted_proxy, ws_max_size=128 * 1024 * 1024,
        timeout_graceful_shutdown=5,
    )  # fmt: skip


if __name__ == "__main__":
    main()
