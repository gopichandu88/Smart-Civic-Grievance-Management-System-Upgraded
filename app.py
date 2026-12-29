import os
import secrets
import sys
try:
    import sqlite3
except ImportError:
    import pysqlite3 as sqlite3
    sys.modules["sqlite3"] = sqlite3
from importlib import import_module
from pathlib import Path

from flask import Flask, abort, g, redirect, render_template, request, send_from_directory, session, url_for
from PIL import Image

import ai
from hotspot_prediction_lib import find_hotspots
from summary_lib import summarize

BASE = Path(__file__).parent
UPLOADS = BASE / "uploads"
UPLOADS.mkdir(exist_ok=True)
STATUSES = ["Submitted", "Assigned", "In progress", "Resolved"]

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


def db():
    if "db" not in g:
        g.db = sqlite3.connect(BASE / "complaints.db")
        g.db.row_factory = sqlite3.Row
        g.db.execute("""CREATE TABLE IF NOT EXISTS complaints(
            id INTEGER PRIMARY KEY, code TEXT UNIQUE, description TEXT, category TEXT,
            confidence REAL, urgency TEXT, lat REAL, lon REAL, photo TEXT,
            status TEXT DEFAULT 'Submitted', created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    return g.db


@app.teardown_appcontext
def close_db(_error):
    if "db" in g:
        g.db.close()


@app.before_request
def check_token():
    if request.method == "POST":
        sent = request.form.get("token", "")
        if not sent or sent != session.get("token"):
            abort(400)


@app.context_processor
def add_token():
    session.setdefault("token", secrets.token_hex(16))
    return {"token": session["token"]}


def save_photo(file):
    if not file or not file.filename:
        return None
    try:
        image = Image.open(file.stream).convert("RGB")
    except Exception:
        raise ValueError("The photo must be a JPG or PNG image.")
    name = secrets.token_hex(8) + ".jpg"
    image.save(UPLOADS / name)
    return name


@app.route("/", methods=["GET", "POST"])
def index():
    message = error = created_code = created_category = created_urgency = None
    similar_matches = []
    if request.method == "POST":
        text = request.form.get("description", "").strip()
        try:
            if not 10 <= len(text) <= 2000:
                raise ValueError("Describe the problem in 10 to 2000 characters.")
            lat = float(request.form["lat"]) if request.form.get("lat") else None
            lon = float(request.form["lon"]) if request.form.get("lon") else None
            if lat is not None and not (-90 <= lat <= 90 and lon is not None and -180 <= lon <= 180):
                raise ValueError("The location is not valid.")
            photo = save_photo(request.files.get("photo"))
            category, confidence = ai.classify(text)
            urgency_level = ai.urgency(text)
            old = db().execute("SELECT code, description FROM complaints "
                               "WHERE category=? AND status!='Resolved'", (category,)).fetchall()
            similar_matches = ai.similar(text, [tuple(r) for r in old])
            code = secrets.token_hex(4).upper()
            db().execute("INSERT INTO complaints(code,description,category,confidence,urgency,lat,lon,photo)"
                         " VALUES(?,?,?,?,?,?,?,?)",
                         (code, text, category, confidence, urgency_level, lat, lon, photo))
            db().commit()
            created_code = code
            created_category = category
            created_urgency = urgency_level
            message = f"Complaint registered. Your tracking code is {code}."
            if similar_matches:
                message += " A similar complaint is already open, so staff will compare them."
        except ValueError as problem:
            error = str(problem)
    found, searched = None, request.args.get("code", "").strip().upper()
    if searched:
        found = db().execute("SELECT * FROM complaints WHERE code=?", (searched,)).fetchone()
    return render_template(
        "index.html",
        message=message,
        error=error,
        found=found,
        searched=searched,
        created_code=created_code,
        created_category=created_category,
        created_urgency=created_urgency,
        similar_matches=similar_matches,
        categories=list(ai.SAMPLES),
    )


@app.route("/admin", methods=["GET", "POST"])
def admin():
    password = os.environ.get("ADMIN_PASSWORD")
    error = None
    if request.method == "POST" and "password" in request.form:
        if password and secrets.compare_digest(request.form["password"].encode(), password.encode()):
            session["admin"] = True
            return redirect(url_for("admin"))
        error = "Wrong password, or ADMIN_PASSWORD is not set."
    if not session.get("admin"):
        return render_template("admin.html", logged_in=False, error=error, env_missing=not bool(password))
    if request.method == "POST":
        status, category = request.form.get("status"), request.form.get("category")
        if status not in STATUSES or category not in ai.SAMPLES:
            abort(400)
        db().execute("UPDATE complaints SET status=?, category=? WHERE id=?",
                     (status, category, request.form.get("id")))
        db().commit()
        return redirect(url_for("admin"))
    status_filter = request.args.get("status", "")
    urgency_filter = request.args.get("urgency", "")
    all_rows = db().execute("SELECT * FROM complaints ORDER BY id DESC").fetchall()
    rows = [
        r for r in all_rows
        if (not status_filter or r["status"] == status_filter)
        and (not urgency_filter or r["urgency"] == urgency_filter)
    ]
    open_rows = [r for r in all_rows if r["lat"] is not None and r["status"] != "Resolved"]
    points = [(r["lat"], r["lon"]) for r in open_rows]
    markers = [
        {
            "lat": r["lat"],
            "lon": r["lon"],
            "code": r["code"],
            "category": r["category"],
            "urgency": r["urgency"],
            "status": r["status"],
        }
        for r in open_rows
    ]
    return render_template(
        "admin.html",
        logged_in=True,
        rows=rows,
        total_count=len(all_rows),
        statuses=STATUSES,
        categories=list(ai.SAMPLES),
        points=points,
        markers=markers,
        status_filter=status_filter,
        urgency_filter=urgency_filter,
        summarize=summarize,
        hotspots=find_hotspots(points, min_complaints=3),
    )


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("home_page"))


@app.route("/photo/<name>")
def photo(name):
    if not session.get("admin"):
        abort(403)
    return send_from_directory(UPLOADS, name)


# load each feature file; a missing one is reported instead of crashing the app
for name in ["features", "ai_features", "dashboards", "pro", "extra", "speech",
             "wow", "more", "plus", "fraud", "trends", "innovate", "smart", "multilang", "geotag"]:
    try:
        module = import_module(name)
    except ModuleNotFoundError as error:
        print(f"Skipped {name}: {error}")
        continue
    if name == "speech":
        module.register(app)
    else:
        module.register(app, db)

if os.environ.get("AUTO_SEED") == "1":
    try:
        import seed
        seed.seed(reset=False)
    except Exception as error:
        print(f"Auto-seed skipped: {error}")


if __name__ == "__main__":
    import threading
    import webbrowser

    def open_chrome():
        url = "http://127.0.0.1:5000/home"
        for folder in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            path = Path(os.environ.get(folder, "")) / "Google/Chrome/Application/chrome.exe"
            if os.environ.get(folder) and path.exists():
                import subprocess
                subprocess.Popen([str(path), url])
                return
        webbrowser.open(url)

    threading.Timer(1.5, open_chrome).start()
    print("Open http://127.0.0.1:5000/home  (press Ctrl+C to stop)")
    try:
        from waitress import serve
        serve(app, host="127.0.0.1", port=5000)
    except ImportError:
        app.run()