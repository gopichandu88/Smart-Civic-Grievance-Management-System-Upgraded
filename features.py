import csv
import io
import os
import secrets

from flask import Response, abort, redirect, render_template, request, session


def register(app, db):
    def setup():
        db().execute("CREATE TABLE IF NOT EXISTS assignments(complaint_id INTEGER PRIMARY KEY, worker TEXT, note TEXT)")
        db().execute("CREATE TABLE IF NOT EXISTS feedback(complaint_id INTEGER PRIMARY KEY, rating INTEGER, comment TEXT)")

    def admin_only():
        if not session.get("admin"):
            abort(403)
        setup()

    def count(column):
        return dict(db().execute(f"SELECT {column}, COUNT(*) FROM complaints GROUP BY {column}").fetchall())

    @app.route("/dashboard")
    def dashboard():
        admin_only()
        rating = db().execute("SELECT ROUND(AVG(rating),1) FROM feedback").fetchone()[0]
        categories = count("category")
        statuses = count("status")
        urgencies = count("urgency")
        total = sum(statuses.values())
        resolved = statuses.get("Resolved", 0)
        resolved_rate = round((resolved / total) * 100) if total else 0
        recent = db().execute(
            "SELECT code, category, urgency, status, date(created) AS day FROM complaints ORDER BY id DESC LIMIT 8"
        ).fetchall()
        feedback_count = db().execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
        return render_template(
            "dashboard.html",
            categories=categories,
            statuses=statuses,
            urgencies=urgencies,
            total=total,
            open_count=total - resolved,
            resolved=resolved,
            resolved_rate=resolved_rate,
            rating=rating,
            feedback_count=feedback_count,
            recent=recent,
        )

    @app.route("/report.csv")
    def report():
        admin_only()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["code", "category", "urgency", "status", "created", "description"])
        for row in db().execute("SELECT code,category,urgency,status,created,description FROM complaints"):
            writer.writerow(["'" + v if str(v).startswith(("=", "+", "-", "@")) else v for v in row])
        return Response(output.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=civic-grievances-report.csv"})

    @app.route("/assign", methods=["GET", "POST"])
    def assign():
        admin_only()
        if request.method == "POST":
            worker = request.form.get("worker", "").strip().lower()
            found = db().execute("SELECT id FROM complaints WHERE id=? AND status!='Resolved'",
                                 (request.form.get("id"),)).fetchone()
            if worker and found:
                db().execute("INSERT OR REPLACE INTO assignments VALUES(?,?,'')", (found["id"], worker))
                db().execute("UPDATE complaints SET status='Assigned' WHERE id=?", (found["id"],))
                db().commit()
            return redirect("/assign")
        rows = db().execute("SELECT c.*, a.worker, a.note FROM complaints c LEFT JOIN assignments a "
                            "ON a.complaint_id=c.id WHERE c.status!='Resolved' ORDER BY "
                            "CASE c.urgency WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, c.id DESC").fetchall()
        known_workers = [
            r[0] for r in db().execute("SELECT DISTINCT worker FROM assignments ORDER BY worker").fetchall()
        ]
        return render_template("assign.html", rows=rows, known_workers=known_workers)

    @app.route("/worker", methods=["GET", "POST"])
    def worker():
        setup()
        error = None
        password = os.environ.get("WORKER_PASSWORD")
        if request.method == "POST" and "password" in request.form:
            name = request.form.get("name", "").strip().lower()
            if name and password and secrets.compare_digest(request.form["password"].encode(), password.encode()):
                session["worker"] = name
                return redirect("/worker")
            error = "Check your name and password, or confirm WORKER_PASSWORD is set."
        name = session.get("worker")
        if name and request.method == "POST":
            status = request.form.get("status")
            mine = db().execute("SELECT complaint_id FROM assignments WHERE complaint_id=? AND worker=?",
                                (request.form.get("id"), name)).fetchone()
            if not mine or status not in ("In progress", "Resolved"):
                abort(400)
            db().execute("UPDATE complaints SET status=? WHERE id=?", (status, mine[0]))
            db().execute("UPDATE assignments SET note=? WHERE complaint_id=?",
                         (request.form.get("note", "")[:500], mine[0]))
            db().commit()
            return redirect("/worker")
        rows = db().execute("SELECT c.*, a.note FROM complaints c JOIN assignments a ON a.complaint_id=c.id "
                            "WHERE a.worker=? AND c.status!='Resolved' ORDER BY "
                            "CASE c.urgency WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, c.id DESC",
                            (name,)).fetchall()
        return render_template("worker.html", name=name, rows=rows, error=error, env_missing=not bool(password))

    @app.route("/worker/logout")
    def worker_logout():
        session.pop("worker", None)
        return redirect("/worker")

    @app.route("/feedback", methods=["GET", "POST"])
    def feedback():
        setup()
        message = None
        ok = False
        if request.method == "POST":
            found = db().execute("SELECT id FROM complaints WHERE code=? AND status='Resolved'",
                                 (request.form.get("code", "").strip().upper(),)).fetchone()
            rating = request.form.get("rating")
            if found and rating in ("1", "2", "3", "4", "5"):
                done = db().execute("INSERT OR IGNORE INTO feedback VALUES(?,?,?)",
                                    (found["id"], int(rating), request.form.get("comment", "")[:500]))
                db().commit()
                if done.rowcount:
                    message = "Thank you for your feedback! It helps improve field service quality."
                    ok = True
                else:
                    message = "Feedback has already been submitted for this complaint."
            else:
                message = "Please enter the tracking code of a resolved complaint."
        return render_template("feedback.html", message=message, ok=ok)