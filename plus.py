from math import asin, cos, radians, sin, sqrt

from flask import abort, render_template, request, session


def distance_m(a, b, c, d):
    a, b, c, d = map(radians, (a, b, c, d))
    h = sin((c - a) / 2) ** 2 + cos(a) * cos(c) * sin((d - b) / 2) ** 2
    return 12_742_000 * asin(sqrt(h))


def register(app, db):
    def make_log():
        db().execute("CREATE TABLE IF NOT EXISTS audit(action TEXT, details TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")

    @app.after_request
    def record(response):
        names = {"/admin": "Updated complaint", "/assign": "Assigned worker", "/notices": "Published notice"}
        if (request.method == "POST" and request.path in names and session.get("admin")
                and response.status_code < 400 and "password" not in request.form):
            make_log()
            details = ", ".join(f"{k}: {v}" for k, v in request.form.items() if k != "token")
            db().execute("INSERT INTO audit(action, details) VALUES(?,?)", (names[request.path], details[:300]))
            db().commit()
        return response

    @app.route("/reopen", methods=["GET", "POST"])
    def reopen():
        message = ""
        ok = False
        if request.method == "POST":
            code = request.form.get("code", "").strip().upper()
            reason = request.form.get("reason", "").strip()[:300]
            row = db().execute("SELECT id FROM complaints WHERE code=? AND status='Resolved'", (code,)).fetchone()
            if row and reason:
                db().execute("UPDATE complaints SET status='Submitted', description=description || ? WHERE id=?",
                             (f" Reopened: {reason}", row["id"]))
                db().commit()
                message = "Complaint reopened successfully. The admin can review it again."
                ok = True
            else:
                message = "Only a resolved complaint with a valid tracking code can be reopened."
        return render_template("reopen.html", message=message, ok=ok)

    @app.route("/nearby")
    def nearby():
        lat, lon = request.args.get("lat", type=float), request.args.get("lon", type=float)
        searched = lat is not None and lon is not None
        rows = []
        if searched:
            for r in db().execute("SELECT * FROM complaints WHERE status!='Resolved' AND lat IS NOT NULL"):
                d = round(distance_m(lat, lon, r["lat"], r["lon"]), -1)
                if d <= 1000:
                    rows.append((int(d), r))
        rows.sort(key=lambda item: item[0])
        return render_template("nearby.html", rows=rows, searched=searched, lat=lat, lon=lon)

    @app.route("/audit")
    def audit():
        if not session.get("admin"):
            abort(403)
        make_log()
        return render_template("audit.html", rows=db().execute("SELECT * FROM audit ORDER BY rowid DESC LIMIT 100").fetchall())