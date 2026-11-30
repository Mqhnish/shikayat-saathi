import io

from botocore.exceptions import ClientError

from app import static_site


class FakeS3:
    def __init__(self, files):
        self.files = files

    def get_object(self, Bucket, Key):
        if Key not in self.files:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        return {"Body": io.BytesIO(self.files[Key])}


def _serve(path, files):
    static_site._s3 = FakeS3(files)
    try:
        return static_site.handler({"rawPath": path})
    finally:
        static_site._s3 = None


def test_root_serves_index_without_cache():
    r = _serve("/", {"index.html": b"<html>ok</html>"})
    assert r["statusCode"] == 200 and r["body"] == "<html>ok</html>"
    assert r["headers"]["content-type"].startswith("text/html")
    assert r["headers"]["cache-control"] == "no-cache"


def test_assets_get_their_type():
    r = _serve("/app.js", {"index.html": b"x", "app.js": b"let a=1"})
    assert r["headers"]["content-type"].startswith("application/javascript")
    assert r["headers"]["cache-control"] == "max-age=300"


def test_unknown_and_traversal_paths_fall_back_to_index():
    files = {"index.html": b"shell"}
    assert _serve("/nope", files)["body"] == "shell"
    assert _serve("/../secret", files)["body"] == "shell"
