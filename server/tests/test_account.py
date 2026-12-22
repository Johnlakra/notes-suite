import re
import time

import pyotp


def test_same_email_twice(client, person):
    reply = client.post("/users", data={"email": person.email.upper(), "password": "x"})
    assert reply.json()["error"] == "email_taken"


def test_unknown_email_looks_like_a_known_one(client, person):
    known = person.start_login()
    unknown = client.post("/connect/token", data={"grant_type": "email", "email": "nobody@example.com"}).json()
    assert known.keys() == unknown.keys() and known["scope"] == unknown["scope"]
    assert person.password("secret", unknown["access_token"]).json()["error_description"] == "Password is incorrect."


def test_guessing_a_password_is_stopped(person):
    token = person.start_login()["access_token"]
    replies = [person.password("wrong", token).status_code for _ in range(21)]
    assert replies[:20] == [400] * 20 and replies[20] == 429
    assert person.password("secret", token).status_code == 429


def test_login_token_is_not_a_session(person):
    token = person.start_login()["access_token"]
    reply = person("GET", "/users", token)
    assert reply.status_code == 401 and "json" not in reply.headers["content-type"]


def test_refresh_until_logout(client, person):
    refresh = {"grant_type": "refresh_token", "refresh_token": person.refresh}
    assert client.post("/connect/token", data=refresh).status_code == 200
    person("POST", "/account/logout")
    assert client.post("/connect/token", data=refresh).json() == {"error": "invalid_grant"}
    assert person("GET", "/users").status_code == 401


def test_two_step_login(person):
    secret = person("POST", "/mfa", data={"type": "app"}).json()["sharedKey"]
    totp = pyotp.TOTP(secret)
    assert person("PATCH", "/mfa", data={"type": "app", "code": "000000"}).status_code == 400
    assert person("PATCH", "/mfa", data={"type": "app", "code": totp.now()}).status_code == 200
    codes = person("GET", "/mfa/codes").json()

    login = person.start_login()
    assert login["additional_data"] == {"primaryMethod": "app"}
    assert person.password("secret", login["access_token"]).status_code == 401  # the code can't be skipped

    def send(method, code):
        data = {"grant_type": "mfa", "mfa:method": method, "mfa:code": code}
        return person("POST", "/connect/token", login["access_token"], data=data)

    code = totp.at(time.time())
    assert send("app", code).status_code == 200
    assert send("app", code).status_code == 400  # each code works once
    assert send("recoveryCode", codes[0]).status_code == 200
    assert send("recoveryCode", codes[0]).status_code == 400
    for _ in range(10):
        send("app", "000000")
    assert send("recoveryCode", codes[1]).status_code == 429


def test_recovery_link(client, person, outbox):
    person("POST", "/users/keys", json={"dataEncryptionKey": {"cipher": "old"}})
    assert client.post("/account/recover", data={"email": "nobody@example.com"}).status_code == 200
    assert outbox == []
    client.post("/account/recover", data={"email": person.email})
    user_id, code = re.search(r"userId=(\w+)&code=(\S+)", outbox[0][1]).groups()

    data = {"authorization_code": code, "user_id": user_id}
    token = client.post("/account/token", data=data).json()["access_token"]
    assert client.post("/account/token", data=data).status_code == 400  # works once

    # A link from an email must not be enough to change other account settings.
    assert person("DELETE", "/mfa", token).status_code == 403
    assert person("POST", "/account/sessions/clear", token).status_code == 403

    change = {"newPassword": "new", "userKeys": {}}
    assert person("PATCH", "/users/password/reset", token, json=change).json()["error"] == "keys_changed"
    change["userKeys"] = {"dataEncryptionKey": {"cipher": "new"}}
    assert person("PATCH", "/users/password/reset", token, json=change).status_code == 200
    login = person.start_login()["access_token"]
    assert person.password("secret", login).status_code == 400
    assert person.password("new", login).status_code == 200


def test_reset_needs_a_recovery_link(person):
    assert person("PATCH", "/users/password/reset", json={"newPassword": "x"}).status_code == 403


def test_change_password_needs_the_old_one(person):
    assert person("PATCH", "/users/password/change", json={"oldPassword": "x", "newPassword": "y"}).status_code == 400


def test_change_email(person, other, outbox):
    person("POST", "/account/verify", data={"newEmail": "moved@example.com"})
    to, text = outbox[0]
    code = re.search(r"\d{6}", text)[0]
    data = {"type": "change_email", "password": "rehashed", "verification_code": code}
    assert to == "moved@example.com"
    # The code belongs to one address.
    assert person("PATCH", "/account", data={**data, "new_email": other.email}).json()["error_description"] == "Invalid token."
    assert person("PATCH", "/account", data={**data, "new_email": to}).status_code == 200
    person.email = to
    assert person.password("rehashed", person.start_login()["access_token"]).status_code == 200


def test_email_code_guesses_run_out(person, outbox):
    person("POST", "/account/verify", data={"newEmail": "guess@example.com"})
    code = re.search(r"\d{6}", outbox[0][1])[0]
    data = {"type": "change_email", "new_email": "guess@example.com", "password": "x"}
    for _ in range(5):
        person("PATCH", "/account", data={**data, "verification_code": "wrong"})
    assert person("PATCH", "/account", data={**data, "verification_code": code}).status_code == 400


def test_delete_account(person):
    person("PUT", "/s3?name=abc", content=b"file")
    assert person("POST", "/users/delete", data={"password": "wrong"}).status_code == 400
    assert person("POST", "/users/delete", data={"password": "secret"}).status_code == 200
    assert person("GET", "/users").status_code == 401
