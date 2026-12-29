# CivicDesk — Smart Civic Grievance Management System

An intelligent, geo-enabled municipal grievance portal powered by Machine Learning (`TF-IDF` + `Logistic Regression`), Cosine Similarity duplicate detection, DBSCAN hotspot clustering, SLA prioritization, multilingual intake (`English`, `Telugu`, `Tamil`, `Hindi`), and GPS-verified field repairs.

## Live Demo

- **Home / Landing Page:** https://civicdesk-921191088658.asia-southeast1.run.app/home
- **Report Issue:** https://civicdesk-921191088658.asia-southeast1.run.app

## What's Upgraded

- **Modern Civic-Tech UI & Design System** ([`static/css/style.css`](static/css/style.css), [`static/js/app.js`](static/js/app.js)): Slate-navy grouped sidebar navigation, responsive mobile drawer, sticky utility topbar, role badges (`Citizen` / `Worker` / `Admin`), semantic status & urgency pills, SVG icons, image lightbox, and clean print styles for receipts.
- **Clean Jinja2 Template Architecture**: Eliminated inline HTML strings across Python feature modules (`more.py`, `plus.py`, `fraud.py`, `trends.py`, `innovate.py`, `smart.py`, `geotag.py`). Every page now extends [`templates/base.html`](templates/base.html).
- **Interactive Maps & Uploads**: Click-to-pin Leaflet map on the complaint submission form, drag-and-drop photo preview, color-coded open complaint pins with DBSCAN hotspot circles in Admin, and route polyline plotting in Smart Work Route.
- **Working Local AI Diagnostics (`/ai/<id>`)**: Replaced broken missing `ai_modules` imports with real local analysis — language detection, top-4 Logistic Regression probability bars, urgency keyword triggers, extractive TF-IDF summary, similarity matches, SHA-256 photo metadata & reuse check, fraud risk signals, and feedback sentiment.
- **Live AI Preview**: Side-by-side real-time category predictions, urgency badge, detected language, and probability bars on both `/` and `/analyzer`.
- **Charts & Analytics**: Polished Chart.js bar, doughnut, and 7-day line trend charts on `/dashboard` and `/analytics`.
- **Demo Data & Zero-Friction Launcher**: Run `python run_demo.py` to initialize realistic sample complaints (including Telugu & Tamil entries, a DBSCAN hotspot cluster, worker assignments, feedback ratings, notices, and evidence photos) with ready-to-use credentials for college demos and vivas.

## Quick Start (Demo Mode)

```bash
git clone https://github.com/bojadlavagdevi2006-lab/Smart-Civic-Grievance-Management-System.git
cd Smart-Civic-Grievance-Management-System
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
python run_demo.py
```

Open `http://127.0.0.1:5000/home` in your browser.

| Role | URL | Default Demo Credentials |
|---|---|---|
| **Citizen** | `/home`, `/`, `/analyzer` | No login required |
| **Field Worker** | `/worker` | Name: `ramesh` (or `kavitha`, `suresh`), Password: `worker123` |
| **Admin** | `/admin` | Password: `admin123` |

> For custom/production environments, set `SECRET_KEY`, `ADMIN_PASSWORD`, and `WORKER_PASSWORD` (see [`.env.example`](.env.example)) and run `python app.py` or `gunicorn app:app`.

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Flask 3 |
| Database | SQLite3 |
| Machine Learning | Scikit-learn (`TF-IDF`, `Logistic Regression`, `Cosine Similarity`, `DBSCAN`) |
| Image Processing | Pillow (EXIF-safe re-encode & GPS watermark stamp on worker proof photos) |
| Frontend | HTML5, Vanilla CSS3 Design System, Vanilla JS, Chart.js 4, Leaflet.js + OpenStreetMap |
| Multilingual | English, Telugu (`తెలుగు`), Tamil (`தமிழ்`), Hindi (`हिन्दी`) |

## Project Structure

```text
Smart-Civic-Grievance-Management-System/
├── static/
│   ├── css/style.css          # Civic-tech design system & print styles
│   ├── js/app.js              # Drawer, upload preview, lightbox, counters
│   └── img/                   # Hero banner & sample complaint photos
├── templates/                 # 25+ clean Jinja2 templates extending base.html
├── app.py                     # Core Flask app, CSRF guard, citizen & admin routes
├── ai.py                      # TF-IDF + Logistic Regression & similarity engine
├── ai_features.py             # Local AI diagnostics report (/ai/<id>)
├── multilang.py               # Telugu / Tamil / Hindi detection & classification
├── hotspot_prediction_lib.py  # DBSCAN haversine hotspot clustering
├── summary_lib.py             # Extractive TF-IDF complaint summarizer
├── features.py                # Dashboard KPIs, CSV export, assign, worker, feedback
├── dashboards.py              # Citizen session tracking (/my)
├── extra.py                   # Community upvotes, status timeline, worker metrics
├── fraud.py                   # Rule-based spam/duplicate/burst flags
├── geotag.py                  # Required photo & 200 m GPS-stamped worker proof
├── innovate.py                # Citizen GPS Proof of Fix & Area Health Score
├── more.py                    # Public notices, admin search, printable receipt
├── plus.py                    # Reopen flow, nearby search, admin audit log
├── pro.py                     # SLA priority command center
├── smart.py                   # Repeat problem detector & nearest-neighbor route
├── speech.py                  # Optional Vosk offline speech-to-text endpoint
├── trends.py                  # 7-day trend analytics & resolution turnaround
├── wow.py                     # Home stats, live AI preview API, help FAQ
├── seed.py                    # Realistic demo data generator
├── run_demo.py                # One-command demo launcher
├── test_app.py                # Automated route & ML smoke tests
├── .env.example
└── requirements.txt
```

## Running Tests

```bash
python test_app.py
```

## Project Team

Developed as an academic project by students from the Department of Computer Science and Engineering.

- **Institution:** Kalasalingam Academy of Research and Education
- **Project Guide:** Dr. J. Bharath Singh