"""End-to-end check on the notebook's test collage: 6 enrolled people + 2 strangers."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

ART = Path(__file__).resolve().parents[1] / "artifacts"


def test_collage():
    truth = json.loads((ART / "collage_truth.json").read_text())["truth_row_major"]
    enrolled = {t for t in truth if t != "UNKNOWN"}
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        r = client.post("/attendance", files={"photo": ("collage.jpg", (ART / "collage.jpg").read_bytes(), "image/jpeg")})
        assert r.status_code == 200
        body = r.json()
        print(json.dumps({k: body[k] for k in ("present", "unknown_faces", "elapsed_ms")}, indent=2))
        named = set(body["present"])
        assert named <= enrolled, f"stranger or wrong person named: {named - enrolled}"
        assert len(named) >= 4, f"too few enrolled people recognised: {named}"


def test_enroll_then_recognise():
    with TestClient(app) as client:
        img = (ART / "collage.jpg").read_bytes()
        r = client.post("/enroll", data={"name": "Test Person"}, files=[("photos", ("a.jpg", img, "image/jpeg"))])
        assert r.status_code == 200 and r.json()["enrolled"] == "Test Person"
        assert "Test Person" in client.get("/people").json()["enrolled"]


def test_rejects_non_image():
    with TestClient(app) as client:
        r = client.post("/attendance", files={"photo": ("x.txt", b"not an image", "text/plain")})
        assert r.status_code == 400


def test_home_page_and_sample():
    with TestClient(app) as client:
        r = client.get("/")
        assert r.status_code == 200 and "Class photo attendance" in r.text
        assert client.get("/sample.jpg").headers["content-type"] == "image/jpeg"


def test_enroll_rejects_placeholder_name():
    with TestClient(app) as client:
        img = (ART / "collage.jpg").read_bytes()
        r = client.post("/enroll", data={"name": "string"}, files=[("photos", ("a.jpg", img, "image/jpeg"))])
        assert r.status_code == 400
