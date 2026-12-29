"""Proof of Fix (GPS-checked confirmation) and Area Health Score."""
from datetime import datetime, timezone

from flask import render_template, request

from plus import distance_m

PENALTY = {"High": 15, "Medium": 8, "Low": 4}


def register(app, db):
    @app.route("/proof", methods=["GET", "POST"])
    def proof():
        db().execute("CREATE TABLE IF NOT EXISTS proofs(complaint_id INTEGER, answer TEXT, metres INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP)")
        message = ""
        ok = False
        if request.method == "POST":
            row = db().execute("SELECT * FROM complaints WHERE code=? AND status='Resolved'",
                               (request.form.get("code", "").strip().upper(),)).fetchone()
            lat, lon = request.form.get("lat", type=float), request.form.get("lon", type=float)
            answer = request.form.get("answer")
            if not row or row["lat"] is None:
                message = "Enter the tracking code of a resolved complaint that includes a GPS location."
            elif lat is None or lon is None or answer not in ("fixed", "not"):
                message = "Please capture your current location before confirming."
            else:
                metres = round(distance_m(lat, lon, row["lat"], row["lon"]))
                if not metres <= 200:
                    message = f"You are {metres} m away. Move within 200 m of the complaint spot to confirm."
                else:
                    db().execute("INSERT INTO proofs(complaint_id, answer, metres) VALUES(?,?,?)", (row["id"], answer, metres))
                    if answer == "not":
                        db().execute("UPDATE complaints SET status='Submitted' WHERE id=?", (row["id"],))
                        message = "Recorded. The complaint has been reopened for follow-up."
                    else:
                        message = "Thank you! The fix has been GPS-confirmed from the location."
                    ok = True
                    db().commit()
        return render_template("proof.html", message=message, ok=ok)

    @app.route("/health")
    def health():
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        areas = {}
        for r in db().execute("SELECT * FROM complaints WHERE lat IS NOT NULL"):
            key = (round(r["lat"], 2), round(r["lon"], 2))
            a = areas.setdefault(key, {"lat": key[0], "lon": key[1], "score": 100, "open": 0, "total": 0})
            a["total"] += 1
            if r["status"] != "Resolved":
                days = (now - datetime.fromisoformat(r["created"])).days
                a["open"] += 1
                a["score"] -= PENALTY[r["urgency"]] + min(days, 10)
        for a in areas.values():
            a["score"] = max(a["score"], 0)
            a["grade"] = "Good" if a["score"] >= 80 else "Needs attention" if a["score"] >= 50 else "Critical"
        sorted_areas = sorted(areas.values(), key=lambda a: a["score"])
        avg_score = round(sum(a["score"] for a in sorted_areas) / len(sorted_areas)) if sorted_areas else 100
        return render_template("health.html", areas=sorted_areas, avg_score=avg_score)