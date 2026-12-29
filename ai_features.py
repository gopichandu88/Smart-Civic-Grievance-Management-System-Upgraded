"""AI report view powered by local ML, NLP, similarity, image metadata, and fraud modules."""
import hashlib
from pathlib import Path

from flask import abort, render_template, session
from PIL import Image

import ai
import fraud
import multilang
from summary_lib import summarize

UPLOADS = Path(__file__).parent / "uploads"

POSITIVE_WORDS = {"good", "great", "fast", "quick", "clean", "fixed", "resolved", "happy", "thanks", "thank", "excellent", "well"}
NEGATIVE_WORDS = {"bad", "slow", "dirty", "poor", "worst", "late", "still", "broken", "ignored", "rude", "not fixed", "terrible"}


def simple_sentiment(text):
    low = text.lower()
    pos = sum(1 for w in POSITIVE_WORDS if w in low)
    neg = sum(1 for w in NEGATIVE_WORDS if w in low)
    if pos > neg:
        return "Positive", f"+{pos - neg} positive signal(s)"
    if neg > pos:
        return "Negative", f"-{neg - pos} negative signal(s)"
    return "Neutral", "Balanced or informational feedback"


def inspect_photo(filename):
    path = UPLOADS / filename
    if not path.exists():
        return None
    size_kb = round(path.stat().st_size / 1024, 1)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    info = {"size_kb": size_kb, "sha256": sha[:16] + "...", "resolution": "Unknown", "format": "Unknown"}
    try:
        with Image.open(path) as img:
            info["resolution"] = f"{img.width} × {img.height} px"
            info["format"] = img.format or "JPEG"
    except Exception:
        pass
    return info


def register(app, db):
    @app.route("/voice")
    def voice():
        return render_template("voice.html")

    @app.route("/ai/<int:number>")
    def ai_report(number):
        if not session.get("admin"):
            abort(403)
        row = db().execute("SELECT * FROM complaints WHERE id=?", (number,)).fetchone()
        if row is None:
            abort(404)

        others = db().execute("SELECT * FROM complaints WHERE id!=? ORDER BY id", (number,)).fetchall()
        text = row["description"]

        language = multilang.detect_language(text)
        top_cats = ai.top_categories(text, n=4) if not multilang.indian(text) else [
            {"category": row["category"], "score": round((row["confidence"] or 0.6) * 100, 1)}
        ]
        urg_level, urg_hits = ai.urgency_keywords(text)
        summary_text = summarize(text)

        same_cat = [(o["code"], o["description"]) for o in others if o["category"] == row["category"]]
        similar_items = ai.similar_scored(text, same_cat, threshold=0.25)[:5]

        # Fraud & duplicate photo inspection
        all_rows = db().execute("SELECT * FROM complaints ORDER BY id").fetchall()
        hashes = {r["id"]: fraud.photo_hash(r["photo"]) for r in all_rows}
        earlier = [r for r in all_rows if r["id"] < row["id"]]
        risk_score, risk_reasons = fraud.check(row, earlier, hashes)
        reused_photos = []
        if row["photo"] and hashes.get(row["id"]):
            mine = hashes[row["id"]]
            reused_photos = [o["code"] for o in others if hashes.get(o["id"]) == mine]

        photo_meta = inspect_photo(row["photo"]) if row["photo"] else None

        # Feedback sentiment if available
        sentiment = None
        if db().execute("SELECT name FROM sqlite_master WHERE name='feedback'").fetchone():
            fb = db().execute("SELECT rating, comment FROM feedback WHERE complaint_id=?", (number,)).fetchone()
            if fb:
                label, detail = simple_sentiment(fb["comment"] or "")
                sentiment = {"rating": fb["rating"], "comment": fb["comment"], "label": label, "detail": detail}

        # Category volume context (7 days)
        recent_count = db().execute(
            "SELECT COUNT(*) FROM complaints WHERE category=? AND created >= datetime('now', '-7 days')",
            (row["category"],),
        ).fetchone()[0]
        total_cat_count = db().execute(
            "SELECT COUNT(*) FROM complaints WHERE category=?", (row["category"],)
        ).fetchone()[0]

        return render_template(
            "ai_report.html",
            row=row,
            language=language,
            top_cats=top_cats,
            urg_level=urg_level,
            urg_hits=urg_hits,
            summary_text=summary_text,
            similar_items=similar_items,
            risk_score=risk_score,
            risk_reasons=risk_reasons,
            reused_photos=reused_photos,
            photo_meta=photo_meta,
            sentiment=sentiment,
            recent_count=recent_count,
            total_cat_count=total_cat_count,
        )