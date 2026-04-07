# 📡 MarketPulse

> **Know what your competitors are doing before your customers do.**

MarketPulse is a competitive intelligence engine for growth-stage companies. It continuously monitors competitors across pricing pages, job postings, review platforms, and web presence — then uses AI to synthesize signals into weekly intelligence briefs and sales battlecards.

---

## How It Works

```
Add Competitor → Auto-discover URLs → Daily Scrape (6AM UTC)
       ↓
Change Detection (difflib SequenceMatcher)
       ↓
AI Signal Classification (Google Gemini 1.5 Flash)
       ↓
Weekly Brief + Battlecard Generation
       ↓
Dashboard · Signal Feed · PDF Export · Email Delivery
```

---

## Signal Types

| Type | Description |
|------|-------------|
| `pricing_change` | Price tier changes, discount shifts, free trial updates |
| `hiring_signal` | New job postings that reveal strategic initiatives |
| `review_trend` | G2/Capterra sentiment shifts, feature praise/complaints |
| `product_launch` | New product or major feature announcements |
| `new_feature` | Feature additions detected via blog or changelog |
| `messaging_shift` | Homepage copy or positioning changes |
| `leadership_change` | Executive hires/departures |
| `funding` | Funding rounds, acquisitions, partnerships |
| `other` | Other significant changes |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL (SQLite for local dev) |
| Scraping | httpx + BeautifulSoup4 + html2text |
| Change Detection | difflib SequenceMatcher |
| Scheduling | APScheduler (daily + weekly jobs) |
| AI | Google Gemini 1.5 Flash |
| PDF Export | WeasyPrint (HTML → PDF) |
| Frontend | React 18, Vite, TailwindCSS, Recharts |
| Auth | JWT (python-jose) + bcrypt |

---

## Quick Start

### 1. Clone & configure

```bash
git clone https://github.com/yourorg/marketpulse.git
cd marketpulse
cp .env.example backend/.env
# Edit backend/.env — set SECRET_KEY and optionally GOOGLE_API_KEY
```

### 2. Backend setup

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run with SQLite (default, no Postgres needed)
python seed.py          # Creates demo user + sample data
uvicorn main:app --reload --port 8000
```

### 3. Frontend setup

```bash
cd frontend
npm install
npm run dev             # http://localhost:5173
```

### 4. Login

```
Email:    demo@marketpulse.com
Password: demo123
```

---

## Docker (Full Stack)

```bash
cp .env.example .env
# Set GOOGLE_API_KEY in .env if you have one
docker compose up --build
```

- Frontend: http://localhost:5173
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## Database Migrations (Postgres)

```bash
cd backend
alembic upgrade head          # Apply all migrations
alembic revision --autogenerate -m "description"   # New migration
```

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | JWT signing key (min 32 chars) |
| `GOOGLE_API_KEY` | Recommended | Gemini API key for AI synthesis |
| `USE_SQLITE` | No | `true` to use SQLite (default for dev) |
| `DATABASE_URL` | Postgres only | PostgreSQL connection string |
| `SNAPSHOT_DIR` | No | Where to store HTML snapshots |
| `SMTP_*` | No | Email delivery configuration |

---

## Scraping Ethics

MarketPulse is designed for **lawful, ethical competitive intelligence**:

- ✅ Only monitors **publicly accessible** pages (no auth bypass)
- ✅ Rate-limited: minimum **3 seconds** between requests to the same domain
- ✅ Identifies itself via standard User-Agent strings
- ✅ Designed to respect `robots.txt` conventions
- ❌ Does not scrape behind login walls
- ❌ Does not attempt to circumvent CAPTCHAs or access controls

Use responsibly and in accordance with applicable terms of service.

---

## Project Structure

```
marketpulse/
├── backend/
│   ├── main.py              # FastAPI app + startup
│   ├── config.py            # Settings (pydantic-settings)
│   ├── database.py          # SQLAlchemy engine + session
│   ├── scheduler.py         # APScheduler daily + weekly jobs
│   ├── seed.py              # Demo data seeder
│   ├── models/              # SQLAlchemy ORM models
│   ├── schemas/             # Pydantic request/response schemas
│   ├── routers/             # FastAPI route handlers
│   ├── services/
│   │   ├── scrapers/        # BaseScraper + 4 specialized scrapers
│   │   ├── ai_synthesizer.py    # Gemini brief + battlecard generation
│   │   ├── signal_classifier.py # Threat score algorithm
│   │   ├── pdf_renderer.py      # WeasyPrint PDF export
│   │   └── email_sender.py      # SMTP delivery
│   ├── templates/           # Jinja2 PDF templates
│   └── tests/               # pytest tests
└── frontend/
    └── src/
        ├── pages/           # Dashboard, CompetitorDetail, SignalFeed,
        │                    # Battlecards, BattlecardDetail, Briefs, Settings
        ├── components/      # Navbar, SignalCard, ThreatMeter, DiffViewer…
        ├── api/client.js    # Axios instance with auth interceptors
        └── context/         # AuthContext
```

---

## Screenshots

*Dashboard — Competitive Radar*
![Dashboard](docs/screenshots/dashboard.png)

*Battlecard Detail — Sales Enablement*
![Battlecard](docs/screenshots/battlecard.png)

*Weekly Brief — Executive Intelligence*
![Brief](docs/screenshots/brief.png)

---

## License

MIT License — see [LICENSE](LICENSE)

---

*Built with ❤️ for ops and sales teams who are tired of finding out about competitor moves from their customers.*
