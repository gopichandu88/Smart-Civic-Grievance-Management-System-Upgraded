"""Repeat Problem Detector and Smart Work Route."""
from math import asin, cos, radians, sin, sqrt

from flask import abort, render_template, session


def metres_between(a, b):
    lat1, lon1, lat2, lon2 = map(radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return round(12_742_000 * asin(sqrt(h)))


def plan(rows):
    stops, last = [], None
    for level in ("High", "Medium", "Low"):
        waiting = [r for r in rows if r["urgency"] == level]
        while waiting:
            nxt = min(waiting, key=lambda r: metres_between(last, r) if last else r["id"])
            waiting.remove(nxt)
            stops.append((nxt, metres_between(last, nxt) if last else None))
            last = nxt
    return stops


def register(app, db):
    @app.route("/repeats")
    def repeats():
        if not session.get("admin"):
            abort(403)
        rows = db().execute("SELECT * FROM complaints WHERE lat IS NOT NULL ORDER BY id").fetchall()
        found = []
        for position, new in enumerate(rows):
            for old in rows[:position]:
                if (old["status"] == "Resolved" and new["status"] != "Resolved"
                        and old["category"] == new["category"] and metres_between(new, old) <= 100):
                    found.append((new, old, metres_between(new, old)))
                    break
        return render_template("repeats.html", rows=found)

    @app.route("/route")
    def work_route():
        db().execute("CREATE TABLE IF NOT EXISTS assignments(complaint_id INTEGER PRIMARY KEY, worker TEXT, note TEXT)")
        rows = db().execute("""SELECT c.* FROM complaints c JOIN assignments a ON a.complaint_id=c.id
                               WHERE a.worker=? AND c.status!='Resolved' AND c.lat IS NOT NULL""",
                            (session.get("worker"),)).fetchall()
        stops = plan(rows)
        route_points = [
            {"lat": r["lat"], "lon": r["lon"], "code": r["code"], "category": r["category"], "urgency": r["urgency"]}
            for r, _ in stops
        ]
        return render_template("route.html", stops=stops, route_points=route_points, worker=session.get("worker"))