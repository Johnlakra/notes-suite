import os
import tempfile

folder = tempfile.mkdtemp()
os.environ.update(
    SECRET_KEY="test" * 10,
    DATA_DIR=folder,
    DATABASE_URL=os.environ.get("TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{folder}/test.db",
    PUBLIC_URL="http://testserver",
    SMTP_HOST="",
    STORAGE_LIMIT_MB="1",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core import limits  # noqa: E402
from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services import email  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as client:

        async def create():
            async with engine.begin() as connection:
                await connection.run_sync(Base.metadata.drop_all)
                await connection.run_sync(Base.metadata.create_all)

        client.portal.call(create)
        yield client


@pytest.fixture(autouse=True)
def no_old_limits():
    limits._hits.clear()


@pytest.fixture
def outbox(monkeypatch):
    sent = []

    async def send(to, subject, text):
        sent.append((to, text))

    monkeypatch.setattr(email, "send", send)
    return sent


class Person:
    count = 0

    def __init__(self, client):
        Person.count += 1
        self.client, self.email = client, f"person{Person.count}@example.com"
        reply = client.post("/users", data={"email": self.email, "password": "secret"})
        assert reply.status_code == 200, reply.text
        self.token, self.refresh = reply.json()["access_token"], reply.json()["refresh_token"]

    def __call__(self, method, url, token=None, **kwargs):
        headers = {"Authorization": f"Bearer {token or self.token}", **kwargs.pop("headers", {})}
        return self.client.request(method, url, headers=headers, **kwargs)

    def start_login(self):
        return self.client.post("/connect/token", data={"grant_type": "email", "email": self.email}).json()

    def password(self, password, token):
        return self("POST", "/connect/token", token, data={"grant_type": "mfa_password", "password": password})


@pytest.fixture
def person(client):
    return Person(client)


@pytest.fixture
def other(client):
    return Person(client)
