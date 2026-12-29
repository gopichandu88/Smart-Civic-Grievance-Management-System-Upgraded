from flask import jsonify, render_template, request

import ai
import multilang

FAQ = [
    (("track", "status", "code", "timeline"), "Open Timeline (or My Dashboard) and enter your 8-character tracking code to see live progress."),
    (("register", "report", "complain", "submit"), "Open Report Issue, describe the problem clearly, attach a photo, optionally pin your GPS location, and submit."),
    (("photo", "image", "upload", "picture"), "Attach a JPG or PNG photo up to 5 MB. Field workers also upload a geotagged proof photo within 200 m before closing."),
    (("feedback", "rating", "rate"), "After your complaint status is Resolved, open Feedback and submit a 1–5 star rating with optional comments."),
    (("reopen", "again", "not fixed"), "If a resolved problem still persists, open Reopen or Proof of Fix with your tracking code."),
    (("language", "telugu", "tamil", "hindi"), "Use the language switcher in the top bar for UI labels, and submit complaints in English, Telugu, Tamil, or Hindi."),
    (("emergency", "fire", "danger", "accident", "police", "ambulance"), "For an immediate emergency in India, call 112 right away. Do not wait for portal processing."),
]


def register(app, db):
    @app.route("/home")
    def home_page():
        total, done = db().execute(
            "SELECT COUNT(*), COALESCE(SUM(status='Resolved'), 0) FROM complaints"
        ).fetchone()
        open_count = total - done
        rate = round((done / total) * 100) if total else 0

        map_rows = db().execute(
            "SELECT category, status, urgency, lat, lon FROM complaints "
            "WHERE lat IS NOT NULL AND status!='Resolved' ORDER BY id DESC LIMIT 40"
        ).fetchall()
        map_points = [dict(r) for r in map_rows]

        notices = []
        if db().execute("SELECT name FROM sqlite_master WHERE name='notices'").fetchone():
            notices = db().execute(
                "SELECT message, created FROM notices ORDER BY rowid DESC LIMIT 3"
            ).fetchall()

        cat_counts = dict(
            db().execute("SELECT category, COUNT(*) FROM complaints GROUP BY category ORDER BY COUNT(*) DESC LIMIT 6").fetchall()
        )
        return render_template(
            "home.html",
            total=total,
            done=done,
            open=open_count,
            rate=rate,
            map_points=map_points,
            notices=notices,
            cat_counts=cat_counts,
            all_categories=list(ai.SAMPLES),
        )

    @app.route("/preview", methods=["POST"])
    def preview():
        text = request.form.get("text", "")[:2000]
        if len(text.strip()) < 10:
            return jsonify(ready=False)
        category, confidence = ai.classify(text)
        language = multilang.detect_language(text)
        top = ai.top_categories(text, n=3) if not multilang.indian(text) else [
            {"category": category, "score": round(confidence * 100, 1)}
        ]
        urg, hits = ai.urgency_keywords(text)
        if multilang.indian(text):
            urg = ai.urgency(text)
            hits = []
        return jsonify(
            ready=True,
            category=category,
            urgency=urg,
            urgency_hits=hits,
            confidence=round(confidence * 100),
            language=language,
            top_categories=top,
        )

    @app.route("/analyzer")
    def analyzer():
        return render_template("analyzer.html", categories=list(ai.SAMPLES))

    @app.route("/help", methods=["GET", "POST"])
    def help_desk():
        question = request.form.get("question", "")
        answer = None
        if question:
            answer = next(
                (a for words, a in FAQ if any(w in question.lower() for w in words)),
                "I do not have a direct answer for that yet. Please check Public Notices or contact the municipal office administrator.",
            )
        return render_template("help.html", question=question, answer=answer)