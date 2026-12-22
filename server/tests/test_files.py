import hashlib


def size(person, name):
    return int(person("HEAD", f"/s3?name={name}").headers["x-object-size"])


def test_upload_and_download(client, person):
    assert size(person, "abc") == 0
    assert person("PUT", "/s3?name=abc", content=b"hello").status_code == 200
    assert size(person, "abc") == 5
    assert client.get(person("GET", "/s3?name=abc").text).content == b"hello"
    assert person("GET", "/users").json()["storageUsed"] == 5
    person("POST", "/s3/bulk-delete", json={"names": ["abc"]})
    assert size(person, "abc") == 0
    assert "<Code>NoSuchKey</Code>" in person("GET", "/s3?name=abc").text


def test_upload_with_a_link(client, person):
    link = person("PUT", "/s3?name=linked").text
    assert client.put(link, content=b"12345").status_code == 200
    assert size(person, "linked") == 5


def test_people_cannot_reach_each_others_files(client, person, other):
    person("PUT", "/s3?name=private", content=b"mine")
    assert other("GET", "/s3?name=private").status_code == 404
    link = person("GET", "/s3?name=private").text
    assert client.get(link.replace("private", "another")).status_code == 403
    assert client.get(link.replace("signature=", "signature=0")).status_code == 403
    assert client.put(link.replace("/get/", "/put/"), content=b"x").status_code == 403


def test_file_names_cannot_leave_the_folder(person):
    for name in ("../x", "a/b", "..", "", "a%00b"):
        assert person("PUT", f"/s3?name={name}", content=b"x").status_code == 400


def test_storage_limit(person):  # 1 MB in these tests
    assert person("PUT", "/s3?name=a", content=b"x" * 700_000).status_code == 200
    assert "EntityTooLarge" in person("PUT", "/s3?name=b", content=b"x" * 700_000).text
    assert "EntityTooLarge" in person("PUT", "/s3?name=b", content=iter([b"x" * 700_000])).text  # size not announced
    assert size(person, "b") == 0
    assert person("PUT", "/s3?name=a", content=b"x" * 800_000).status_code == 200  # replaces the first


def test_parts(client, person):
    start = person("GET", "/s3/multipart?name=big&parts=2&uploadId=").json()
    tags = []
    for number, (link, data) in enumerate(zip(start["parts"], (b"first ", b"second")), 1):
        etag = client.put(link, content=data).headers["etag"]
        assert etag == f'"{hashlib.md5(data).hexdigest()}"'
        tags.append({"PartNumber": number, "ETag": etag.strip('"')})
    finish = {"Key": "big", "UploadId": start["uploadId"], "PartETags": tags}
    wrong = {**finish, "PartETags": [tags[0], {"PartNumber": 2, "ETag": "0"}]}
    assert "InvalidPart" in person("POST", "/s3/multipart", json=wrong).text
    again = person("GET", f"/s3/multipart?name=big&parts=2&uploadId={start['uploadId']}")
    assert again.json()["uploadId"] == start["uploadId"]
    assert person("POST", "/s3/multipart", json=finish).status_code == 200
    assert client.get(person("GET", "/s3?name=big").text).content == b"first second"
    assert "NoSuchUpload" in person("POST", "/s3/multipart", json=finish).text
