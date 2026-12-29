from flask import abort, redirect, render_template, request, session


def register(app, db):
    @app.route("/notices", methods=["GET", "POST"])
    def notices():
        db().execute("CREATE TABLE IF NOT EXISTS notices(message TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
        if request.method == "POST":
            if not session.get("admin"):
                abort(403)
            message = request.form.get("message", "").strip()[:300]
            if message:
                db().execute("INSERT INTO notices(message) VALUES(?)", (message,))
                db().commit()
            return redirect("/notices")
        rows = db().execute("SELECT * FROM notices ORDER BY rowid DESC").fetchall()
        return render_template("notices.html", rows=rows)

    @app.route("/search")
    def search():
        if not session.get("admin"):
            abort(403)
        q = request.args.get("q", "").strip()
        rows = db().execute(
            "SELECT * FROM complaints WHERE description LIKE ? OR code=? OR category LIKE ? ORDER BY id DESC",
            (f"%{q}%", q.upper(), f"%{q}%"),
        ).fetchall()
        return render_template("search.html", rows=rows, q=q)

    @app.route("/receipt")
    def receipt():
        code = request.args.get("code", "").strip().upper()
        r = db().execute("SELECT * FROM complaints WHERE code=?", (code,)).fetchone()
        return render_template("receipt.html", r=r, code=code)