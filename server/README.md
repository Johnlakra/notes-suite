# Likhta server

Accounts and encrypted sync for the Likhta apps. It replaces every Notesnook
service with one program: login, sync, attachments, live updates, published
notes and the inbox.

Notes are encrypted before they leave a device. The server can't read them.

## Run it on your computer

Needs Python 3.12 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # then set SECRET_KEY
.venv/bin/python -m app
```

The server is now at http://localhost:5264, which is where the apps look by
default. It creates its database on the first start and updates it on later ones.

## Run it for real

1. Copy `.env.example` to `.env`. Set `SECRET_KEY`, `MYSQL_PASSWORD`,
   `PUBLIC_URL` (this server) and `APP_URL` (the web app).
2. `docker compose up -d --build`
3. Put an HTTPS proxy in front of port 5264. With Caddy, this is all of it:

   ```
   notes.example.com {
     reverse_proxy 127.0.0.1:5264
   }
   ```

   With nginx, also pass WebSocket upgrades, set `client_max_body_size` to your
   largest attachment and turn off buffering for `/sse`.
4. In the app, open Settings > Servers and enter `https://notes.example.com`.
   Or build the app with that address, see [the main README](../README.md).

When everyone has an account, set `ALLOW_SIGNUPS=false`.

**Run one copy only.** Open connections and login limits are kept in memory, so
a second process would miss updates.

**Back up** the database, the `data` folder and `SECRET_KEY` together.

## What the server can see

| It can see | It can't see |
| --- | --- |
| Email addresses, when and from which app people log in | Notes, titles, tags, notebooks, reminders |
| How many items there are, their size and when they changed | Attachments and their names |
| Notes published without a password, and titles of all published notes | Notes published with a password |
| Inbox notes while they arrive, before it encrypts them | Passwords. It gets a hash made from them, and hashes that again |

If someone forgets their password and has no recovery key, their notes can't be
recovered. The app then offers to start again with an empty account.

## How it works

```
app/
  api/        addresses the apps call: auth, users, sync, files, monographs, inbox
  services/   the work behind them. sync.py explains how syncing works
  models/     database tables
  core/       settings, database, security, limits
alembic/      database updates
tests/        security tests
```

With the server running, http://localhost:5264/docs lists every address.
The apps are forks of Notesnook's, so names such as `/s3` and
`/create/notesnook` stay as those apps expect.

After changing a table: `.venv/bin/alembic revision --autogenerate -m "what changed"`

## Tests

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

These test the server alone. Set `TEST_DATABASE_URL` to use MySQL; **the tests
delete everything in that database.** To test it with the apps' own code, start
the server and run this in `app/packages/core`:

```bash
IS_E2E=true npx vitest run __e2e__/likhta-server.test.ts
```

## Differences from Notesnook's service

- Every account has every feature. Nothing is sold.
- Two-step login uses an authenticator app or email. There are no text messages.
- Two-step login is optional. Notesnook always asks for a code.
- A problem report from the app is saved in the `reports` table.

License: GPL-3.0-or-later, like the apps.
