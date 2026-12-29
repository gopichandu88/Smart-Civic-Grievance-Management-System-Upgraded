"""Required citizen photo, and a geotagged worker photo before work is Resolved."""
import secrets
from datetime import datetime
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from flask import abort, render_template, request, session
from PIL import Image, ImageDraw

import ai

UPLOADS = Path(__file__).parent / "uploads"
MAX_METRES = 200


def metres_between(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return round(12_742_000 * asin(sqrt(h)))


def register(app, db):
    def setup():
        db().execute("CREATE TABLE IF NOT EXISTS work_photos(complaint_id INTEGER, worker TEXT, photo TEXT,"
                     " lat REAL, lon REAL, metres INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP)")

    def refuse(message):
        return render_template("geotag_error.html", message=message), 400

    @app.before_request
    def require_photos():
        if request.method != "POST":
            return None
        file = request.files.get("photo")
        if request.path == "/" and not (file and file.filename):
            return render_template(
                "index.html",
                error="Please attach a photo of the problem.",
                message=None,
                found=None,
                searched="",
                created_code=None,
                created_category=None,
                created_urgency=None,
                similar_matches=[],
                categories=list(ai.SAMPLES),
            )
        if request.path != "/worker" or request.form.get("status") != "Resolved":
            return None
        setup()
        row = db().execute("SELECT c.* FROM complaints c JOIN assignments a ON a.complaint_id=c.id "
                           "WHERE c.id=? AND a.worker=?",
                           (request.form.get("id"), session.get("worker"))).fetchone()
        if not row:
            abort(400)
        lat, lon = request.form.get("lat", type=float), request.form.get("lon", type=float)
        if not (file and file.filename):
            return refuse("A photo of the finished work is required.")
        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            return refuse("Location is required. Allow GPS access and wait for 'Geotag ready'.")
        metres = None
        if row["lat"] is not None:
            metres = metres_between(lat, lon, row["lat"], row["lon"])
            if metres > MAX_METRES:
                return refuse(f"You are {metres} m from the complaint. Upload from within {MAX_METRES} m.")
        try:
            image = Image.open(file.stream).convert("RGB")
        except Exception:
            return refuse("The photo must be a JPG or PNG image.")
        image.thumbnail((1280, 1280))
        stamp = f"{lat:.5f}, {lon:.5f}  {datetime.now():%d-%m-%Y %H:%M}"
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, image.height - 26, image.width, image.height), fill=(15, 31, 61))
        draw.text((10, image.height - 19), stamp, fill="white")
        name = secrets.token_hex(8) + ".jpg"
        UPLOADS.mkdir(exist_ok=True)
        image.save(UPLOADS / name)
        db().execute("INSERT INTO work_photos(complaint_id, worker, photo, lat, lon, metres) VALUES(?,?,?,?,?,?)",
                     (row["id"], session["worker"], name, lat, lon, metres))
        db().commit()
        return None

    @app.route("/evidence")
    def evidence():
        if not session.get("admin"):
            abort(403)
        setup()
        rows = db().execute("SELECT w.*, c.code, c.category FROM work_photos w "
                            "JOIN complaints c ON c.id=w.complaint_id ORDER BY w.rowid DESC").fetchall()
        return render_template("evidence.html", rows=rows)