import json

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse


class ApiError(Exception):
    """An error in the format the apps read. `code` is for the app, `message` for people."""

    def __init__(self, code: str, message: str | None = None, status: int = 400, data: dict | None = None):
        self.code, self.message, self.status, self.data = code, message, status, data


class Unauthorized(Exception):
    pass


async def on_api_error(_: Request, error: ApiError) -> JSONResponse:
    body = {"error": error.code}
    if error.message:
        body["error_description"] = error.message
    if error.data:
        body["data"] = json.dumps(error.data)
    return JSONResponse(body, error.status)


async def on_unauthorized(_: Request, __: Unauthorized) -> PlainTextResponse:
    # Plain text on purpose: the apps renew their token only for a 401 that is not JSON.
    return PlainTextResponse("Unauthorized", 401)


async def on_invalid(_: Request, error: RequestValidationError) -> JSONResponse:
    messages = [f"{'.'.join(map(str, e['loc'][1:]))}: {e['msg']}" for e in error.errors()]
    return JSONResponse({"error": "invalid_request", "errors": messages}, 400)
