import json

NOTE = "aaaaaaaaaaaaaaaaaaaaaa"


def publish(person, note_id, html="<p>Hi</p>", **extra):
    content = json.dumps({"type": "tiptap", "data": html})
    return person("POST", "/monographs/v2?deviceId=d", json={"id": note_id, "title": "<b>T</b>", "content": content, **extra})


def test_public_page_is_safe(client, person):
    bad = (
        '<p onclick="x()">ok</p><script>alert(1)</script><a href="javascript:x()">a</a><a href="data:text/html,x">b</a>'
        '<img src="data:image/png;base64,AA"><img src="data:text/html,x"><iframe src="javascript:x()"></iframe>'
        '<p style="position:fixed;color:red">s</p><form action="https://evil.example"><input name="password"></form>'
    )
    publish(person, NOTE + "01", bad)
    reply = client.get(f"/{NOTE}01")
    page = reply.text
    for text in ("onclick", "alert(1)", "javascript:", "data:text", "position", "<form", "<input", "<b>T"):
        assert text not in page, text
    assert "data:image/png" in page and "color:red" in page.replace(" ", "")
    assert "script-src 'self'" in reply.headers["content-security-policy"]


def test_only_the_owner_can_change_a_published_note(client, person, other):
    publish(person, NOTE + "02")
    assert publish(other, NOTE + "02").status_code == 403
    assert other("DELETE", f"/monographs/{NOTE}02").status_code == 404
    assert client.get(f"/{NOTE}02").status_code == 200


def test_read_once(client, person):
    publish(person, NOTE + "03", "<p>burn me</p>", selfDestruct=True)
    for _ in range(2):  # a link preview must not use it up
        assert "burn me" not in client.get(f"/{NOTE}03").text
    assert "burn me" in client.get(f"/monographs/{NOTE}03/view").json()["html"]
    assert client.get(f"/monographs/{NOTE}03/view").status_code == 404
    assert client.get(f"/{NOTE}03").status_code == 404


def test_inbox_needs_a_valid_key(client, person):
    note = {"title": "x", "type": "note", "source": "s", "version": 1}
    assert client.post("/inbox", json=note).status_code == 401
    person("POST", "/inbox/api-keys", json={"name": "old", "expiryDate": 1})
    person("POST", "/inbox/api-keys", json={"name": "new", "expiryDate": -1})
    old, new = (k["key"] for k in person("GET", "/inbox/api-keys").json())
    assert client.post("/inbox", json=note, headers={"Authorization": old}).status_code == 401
    assert client.post("/inbox", json=note, headers={"Authorization": new}).status_code == 403  # inbox is off


def test_sync_needs_a_session(client, person):
    import pytest
    from starlette.websockets import WebSocketDisconnect

    person("POST", "/account/logout")
    with pytest.raises(WebSocketDisconnect), client.websocket_connect(f"/hubs/sync/v2?access_token={person.token}"):
        pass


def test_logout_stops_an_open_sync_connection(client, person):
    end = "\x1e"
    with client.websocket_connect(f"/hubs/sync/v2?access_token={person.token}") as socket:
        socket.send_text(json.dumps({"protocol": "json", "version": 1}) + end)
        assert socket.receive_text() == "{}" + end
        person("POST", "/account/logout")
        socket.send_text(json.dumps({"type": 1, "invocationId": "0", "target": "RequestFetchV4", "arguments": ["d"]}) + end)
        assert "Invalid token." in socket.receive_text()
