from datetime import datetime, timedelta, timezone

from flask import abort, render_template, session


def register(app, db):
    @app.route("/analytics")
    def analytics():
        if not session.get("admin"):
            abort(403)
        today = datetime.now(timezone.utc).date()
        counts = dict(db().execute("SELECT date(created), COUNT(*) FROM complaints GROUP BY date(created)").fetchall())
        days = [(str(today - timedelta(days=n)), counts.get(str(today - timedelta(days=n)), 0)) for n in range(6, -1, -1)]
        hours = db().execute("""SELECT ROUND(AVG((julianday(done) - julianday(c.created)) * 24), 1)
            FROM complaints c JOIN (SELECT complaint_id, MAX(changed) AS done FROM history
            WHERE status='Resolved' GROUP BY complaint_id) h ON h.complaint_id=c.id
            WHERE c.status='Resolved'""").fetchone()[0]
        urgent = db().execute("SELECT * FROM complaints WHERE urgency='High' AND status='Submitted' ORDER BY id").fetchall()
        cat_rows = db().execute(
            "SELECT category, COUNT(*) AS total, SUM(status='Resolved') AS resolved "
            "FROM complaints GROUP BY category ORDER BY total DESC"
        ).fetchall()
        return render_template(
            "analytics.html",
            days=days,
            labels=[d for d, _ in days],
            values=[n for _, n in days],
            top=max([n for _, n in days] + [1]),
            week=sum(n for _, n in days),
            hours=hours,
            urgent=urgent,
            cat_rows=cat_rows,
        )