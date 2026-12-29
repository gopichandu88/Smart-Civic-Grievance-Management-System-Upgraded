import io
import os
import re
import tempfile
from pathlib import Path

from PIL import Image

import app as civic

civic.BASE = Path(tempfile.mkdtemp())
civic.UPLOADS = civic.BASE / "uploads"
civic.UPLOADS.mkdir(exist_ok=True)
os.environ["ADMIN_PASSWORD"] = "test-only"
os.environ["WORKER_PASSWORD"] = "worker-only"
client = civic.app.test_client()


def token(path="/"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="token" value="(\w+)"', html).group(1)


def fake_png():
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color=(37, 99, 235)).save(buf, format="PNG")
    buf.seek(0)
    return (buf, "test.png")


def test_register_and_admin():
    data = {
        "token": token("/"),
        "description": "Deep pothole on the road near school causing traffic hazard",
        "lat": "9.512",
        "lon": "77.634",
        "photo": fake_png(),
    }
    resp = client.post("/", data=data, content_type="multipart/form-data")
    body = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "tracking code" in body.lower()

    # Live preview endpoint
    prev = client.post("/preview", data={"token": token("/analyzer"), "text": "Garbage dustbin overflowing badly"}).get_json()
    assert prev["ready"] is True and prev["category"] == "Garbage" and len(prev["top_categories"]) == 3

    # Admin login and key pages
    client.post("/admin", data={"token": token("/admin"), "password": "test-only"})
    for route in ("/home", "/admin", "/dashboard", "/analytics", "/command", "/assign", "/workers", "/fraud", "/evidence", "/repeats", "/audit", "/search"):
        r = client.get(route)
        assert r.status_code == 200, f"Route {route} returned {r.status_code}"

    # Verify AI report page renders real diagnostics (no ModuleNotFoundError)
    ai_html = client.get("/ai/1").get_data(as_text=True)
    assert "Category Probabilities" in ai_html and "ModuleNotFoundError" not in ai_html

    # Verify citizen pages
    for route in ("/", "/analyzer", "/voice", "/my", "/community", "/timeline", "/notices", "/receipt", "/reopen", "/nearby", "/health", "/proof", "/feedback", "/help", "/route"):
        r = client.get(route)
        assert r.status_code == 200, f"Citizen route {route} returned {r.status_code}"

    # Verify admin logout
    assert client.get("/admin/logout").status_code == 302


if __name__ == "__main__":
    test_register_and_admin()
    print("All tests passed!")