"""Seed realistic sample data for demonstrating CivicDesk in a viva or portfolio review."""
import shutil
try:
    import sqlite3
except ImportError:
    import pysqlite3 as sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = Path(__file__).parent
DB_PATH = BASE / "complaints.db"
STATIC_IMG = BASE / "static" / "img"
UPLOADS = BASE / "uploads"

SAMPLE_COMPLAINTS = [
    # Hotspot cluster near [9.512, 77.634]
    ("CV1001A1", "Deep pothole on the main road near the government school causing serious accident risk for buses and two-wheelers.", "Roads", 0.91, "High", 9.5122, 77.6341, "sample_pothole.jpg", "In progress", 40),
    ("CV1002B2", "Broken asphalt and deep crack in street surface right beside the bus stop entrance.", "Roads", 0.87, "Medium", 9.5126, 77.6344, "sample_pothole.jpg", "Assigned", 28),
    ("CV1003C3", "Heavy water stagnation and road damaged severely after morning rain near school gate.", "Roads", 0.72, "Medium", 9.5120, 77.6338, None, "Submitted", 12),
    # Garbage & water
    ("CV1004D4", "Garbage dustbin is overflowing near the vegetable market corner and waste smells very bad since three days.", "Garbage", 0.94, "Medium", 9.5165, 77.6310, "sample_garbage.jpg", "Submitted", 5),
    ("CV1005E5", "Drinking water pipe leaking continuously along the sidewalk near Gandhi Nagar park causing huge wastage.", "Water", 0.89, "Medium", 9.5088, 77.6378, "sample_water_leak.jpg", "Assigned", 19),
    ("CV1006F6", "Street lamp bulb broken and post unlit making the entire residential lane dark at night.", "Streetlight", 0.92, "Low", 9.5142, 77.6392, "sample_streetlight.jpg", "Submitted", 7),
    # High urgency
    ("CV1007G7", "Transformer sparking with hanging electric wire near the East Cross junction. Urgent safety issue.", "Electricity", 0.95, "High", 9.5190, 77.6285, None, "Submitted", 30),
    ("CV1008H8", "Sewage overflowing from blocked drainage manhole outside residential apartments.", "Drainage", 0.90, "High", 9.5075, 77.6302, None, "In progress", 16),
    # Multilingual demos
    ("CV1009I9", "మా వీధిలో రోడ్డు గుంత ప్రమాదం కలిగించేలా ఉంది, దయచేసి త్వరగా మరమ్మతు చేయండి.", "Roads", 0.60, "High", 9.5150, 77.6355, None, "Submitted", 8),
    ("CV1010J0", "எங்கள் தெருவில் குடிநீர் குழாய் உடைந்துள்ளது, உடனடியாக சரிசெய்யவும்.", "Water", 0.60, "Medium", 9.5105, 77.6322, None, "Submitted", 6),
    # Resolved issues with history & feedback
    ("CV1011K1", "Garbage not collected behind the community hall for two days. Requested immediate clearing.", "Garbage", 0.88, "Medium", 9.5130, 77.6365, "sample_garbage.jpg", "Resolved", 96),
    ("CV1012L2", "Water supply pipeline burst near Old Hospital Road repaired after emergency call.", "Water", 0.93, "High", 9.5095, 77.6348, "sample_water_leak.jpg", "Resolved", 120),
    ("CV1013M3", "Street light flickering and dark near Library Lane, replaced bulb and checked wiring.", "Streetlight", 0.86, "Low", 9.5112, 77.6401, "sample_streetlight.jpg", "Resolved", 72),
    ("CV1014N4", "Stray dogs chasing commuters near Railway Feeder Road during early morning hours.", "Stray Animals", 0.84, "Medium", 9.5178, 77.6330, None, "Assigned", 14),
    ("CV1015P5", "This is a test dummy complaint submitted for checking the portal form.", "Roads", 0.31, "Low", 9.5122, 77.6341, None, "Submitted", 2),
]

NOTICES = [
    ("Scheduled drinking water maintenance in Ward 4 & Ward 7 tomorrow from 6:00 AM to 9:00 AM.", 4),
    ("Special monsoon road-patching drive begins this Friday near all school zones.", 26),
    ("Citizens can now verify resolved complaints within 200 m using the Proof of Fix tool.", 72),
]


def seed(reset=False):
    UPLOADS.mkdir(exist_ok=True)
    if reset and DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS complaints(
        id INTEGER PRIMARY KEY, code TEXT UNIQUE, description TEXT, category TEXT,
        confidence REAL, urgency TEXT, lat REAL, lon REAL, photo TEXT,
        status TEXT DEFAULT 'Submitted', created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    conn.execute("CREATE TABLE IF NOT EXISTS assignments(complaint_id INTEGER PRIMARY KEY, worker TEXT, note TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS feedback(complaint_id INTEGER PRIMARY KEY, rating INTEGER, comment TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS support(complaint_id INTEGER PRIMARY KEY, votes INTEGER)")
    conn.execute("CREATE TABLE IF NOT EXISTS history(complaint_id INTEGER, status TEXT, changed TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE IF NOT EXISTS notices(message TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE IF NOT EXISTS audit(action TEXT, details TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE IF NOT EXISTS work_photos(complaint_id INTEGER, worker TEXT, photo TEXT, lat REAL, lon REAL, metres INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP)")

    existing = conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
    if existing > 0 and not reset:
        conn.close()
        return False

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    # Copy sample photos into uploads/
    copied = {}
    for img_name in ("sample_pothole.jpg", "sample_garbage.jpg", "sample_water_leak.jpg", "sample_streetlight.jpg"):
        src = STATIC_IMG / img_name
        if src.exists():
            dst_name = f"demo_{img_name}"
            shutil.copyfile(src, UPLOADS / dst_name)
            copied[img_name] = dst_name

    ids = {}
    for code, desc, cat, conf, urg, lat, lon, photo, status, hours_ago in SAMPLE_COMPLAINTS:
        created = (now - timedelta(hours=hours_ago)).strftime("%Y-%m-%d %H:%M:%S")
        stored_photo = copied.get(photo) if photo else None
        cur = conn.execute(
            "INSERT INTO complaints(code,description,category,confidence,urgency,lat,lon,photo,status,created) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (code, desc, cat, conf, urg, lat, lon, stored_photo, status, created),
        )
        cid = cur.lastrowid
        ids[code] = cid

        if status in ("Assigned", "In progress", "Resolved"):
            conn.execute("INSERT INTO history(complaint_id, status, changed) VALUES(?,?,?)",
                         (cid, "Assigned", (now - timedelta(hours=max(hours_ago - 3, 1))).strftime("%Y-%m-%d %H:%M:%S")))
        if status in ("In progress", "Resolved"):
            conn.execute("INSERT INTO history(complaint_id, status, changed) VALUES(?,?,?)",
                         (cid, "In progress", (now - timedelta(hours=max(hours_ago - 8, 1))).strftime("%Y-%m-%d %H:%M:%S")))
        if status == "Resolved":
            conn.execute("INSERT INTO history(complaint_id, status, changed) VALUES(?,?,?)",
                         (cid, "Resolved", (now - timedelta(hours=max(hours_ago - 22, 1))).strftime("%Y-%m-%d %H:%M:%S")))

    # Assignments
    conn.executemany("INSERT OR REPLACE INTO assignments VALUES(?,?,?)", [
        (ids["CV1001A1"], "ramesh", "Hot-mix patch crew scheduled for morning."),
        (ids["CV1002B2"], "ramesh", "Inspection completed, material ordered."),
        (ids["CV1005E5"], "kavitha", "Valve shutoff planned to replace gasket."),
        (ids["CV1008H8"], "suresh", "Jetting truck dispatched to clear blockage."),
        (ids["CV1011K1"], "ramesh", "Cleared waste and disinfected corner."),
        (ids["CV1012L2"], "kavitha", "Replaced burst pipe joint and pressure-tested."),
        (ids["CV1013M3"], "suresh", "Installed new LED lamp and checked relay."),
        (ids["CV1014N4"], "suresh", "Coordinating with local animal control unit."),
    ])

    # Feedback for resolved complaints
    conn.executemany("INSERT OR REPLACE INTO feedback VALUES(?,?,?)", [
        (ids["CV1011K1"], 5, "Very fast response! The street is clean and smells fresh again."),
        (ids["CV1012L2"], 4, "Good repair by the water team, though supply took half a day to resume."),
        (ids["CV1013M3"], 5, "Great work! The lane is bright and safe at night now."),
    ])

    # Community support votes
    conn.executemany("INSERT OR REPLACE INTO support VALUES(?,?)", [
        (ids["CV1001A1"], 14),
        (ids["CV1007G7"], 11),
        (ids["CV1004D4"], 9),
        (ids["CV1008H8"], 7),
        (ids["CV1005E5"], 6),
        (ids["CV1006F6"], 4),
    ])

    # Notices
    for msg, hours_ago in NOTICES:
        ts = (now - timedelta(hours=hours_ago)).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("INSERT INTO notices(message, created) VALUES(?,?)", (msg, ts))

    # Work evidence photos for resolved tasks
    for code, worker, img_key, lat, lon, metres in [
        ("CV1011K1", "ramesh", "sample_garbage.jpg", 9.5131, 77.6366, 15),
        ("CV1012L2", "kavitha", "sample_water_leak.jpg", 9.5096, 77.6347, 18),
    ]:
        if img_key in copied:
            conn.execute(
                "INSERT INTO work_photos(complaint_id, worker, photo, lat, lon, metres) VALUES(?,?,?,?,?,?)",
                (ids[code], worker, copied[img_key], lat, lon, metres),
            )

    # Audit log
    conn.executemany("INSERT INTO audit(action, details, created) VALUES(?,?,?)", [
        ("Published notice", "message: Scheduled drinking water maintenance...", (now - timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")),
        ("Assigned worker", "id: 1, worker: ramesh", (now - timedelta(hours=35)).strftime("%Y-%m-%d %H:%M:%S")),
        ("Updated complaint", "id: 11, status: Resolved, category: Garbage", (now - timedelta(hours=74)).strftime("%Y-%m-%d %H:%M:%S")),
    ])

    conn.commit()
    conn.close()
    return True


if __name__ == "__main__":
    created = seed(reset=True)
    print("Seeded CivicDesk demo database with 15 realistic complaints." if created else "Database already populated.")
