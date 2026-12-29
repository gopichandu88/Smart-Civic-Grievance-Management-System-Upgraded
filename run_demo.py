"""Convenience demo launcher for local presentations and student vivas."""
import os

os.environ.setdefault("ADMIN_PASSWORD", "admin123")
os.environ.setdefault("WORKER_PASSWORD", "worker123")

import seed  # noqa: E402
from app import app  # noqa: E402

if __name__ == "__main__":
    if seed.seed(reset=False):
        print("Initialized demo database with realistic civic complaints.")
    print("=" * 60)
    print("CivicDesk is running at http://127.0.0.1:5000/home")
    print(f"  Admin password : {os.environ['ADMIN_PASSWORD']}")
    print(f"  Worker password: {os.environ['WORKER_PASSWORD']}  (names: ramesh, kavitha, suresh)")
    print("=" * 60)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
