# Krikbuzz Live — Real-Time Cricket Match Centre

A complete, production-ready full-stack real-time cricket web application built with **React + Vite + Tailwind CSS**, **Python FastAPI**, **PostgreSQL**, **Redis Pub/Sub**, **WebSockets**, **Alembic**, and configurable **AI (Gemini / OpenAI-compatible)** commentary, moderation, and grounded match Q&A.

---

## Architecture Overview

```
React + Vite + Tailwind (SPA)
   │  REST (Axios + JWT)       ▲  WebSocket (/ws?matchId=demo&since=N)
   ▼                           │
FastAPI Backend (async) ◄──────┘
   ├── PostgreSQL (SQLAlchemy + Alembic) — persistent source of truth
   ├── Redis Pub/Sub — cross-instance WebSocket fan-out & replay-safe events
   ├── Redis Sorted Sets — sliding-window fan chat rate limiting (5 msgs / 10s)
   ├── Background Demo Simulator — continuous delivery engine (single-loop guarded)
   └── AI Service (Gemini / OpenAI / deterministic fallback)
         ├── Async non-blocking ball commentary
         ├── Grounded "Ask the Match" Q&A (facts from PostgreSQL only)
         └── Two-stage chat moderation (rule fallback + LLM)
```

### Key Reliability Guarantees
- **Monotonic delivery sequence numbers**: Every ball gets a unique increasing `seq` per match enforced by a PostgreSQL unique constraint `(match_id, seq)`.
- **Race-free reconnect & replay**: On `/ws?matchId=demo&since=N`, the backend registers the socket in buffering mode **before** querying PostgreSQL for `seq > N`, streams missed balls in ascending order, flushes buffered live Redis events strictly after `last_sent_seq` (deduplicating overlap), and then transitions to live streaming.
- **Non-blocking AI commentary**: Deliveries persist to PostgreSQL and broadcast over Redis Pub/Sub immediately (with deterministic fallback commentary). Enhanced AI commentary runs asynchronously afterward and emits a `commentary_update` event.
- **Idempotent prediction scoring**: Unique constraint on `(user_id, match_id, innings, over_number)` prevents duplicates, over locking rejects late bets once ball 1 arrives, and `over_scores` prevents double-awarding points if scoring runs twice.

---

## Project Structure

```
krikbuzz-live/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── pytest.ini
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/0001_initial_schema.py
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # config, database, redis_client, security
│   │   ├── models/        # user, match, ball, prediction, chat
│   │   ├── schemas/       # Pydantic request/response contracts
│   │   ├── services/      # scoreboard, predictions, leaderboard, rate_limiter,
│   │   │                  # chat_moderation, ai_service, ask_match, ws_manager, simulator
│   │   ├── routers/       # health, auth, matches, predictions, leaderboard,
│   │   │                  # chat, ai, simulator, admin, ws
│   │   └── scripts/seed.py
│   └── tests/             # pytest API, RBAC, scoring, chat, AI, & 50-WS concurrency tests
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── src/
        ├── api/client.js
        ├── context/       # AuthContext, ToastContext
        ├── hooks/         # useMatchWebSocket
        ├── utils/format.js
        ├── components/    # Navbar, Footer, Scoreboard, CommentaryFeed,
        │                  # PredictionPanel, LeaderboardPanel, ChatPanel, AskMatchPanel
        ├── pages/         # HomePage, LoginPage, SignupPage, MatchCentrePage,
        │                  # LeaderboardPage, ProfilePage, AdminDashboardPage
        └── tests/         # Vitest + React Testing Library specs
```

---

## Quick Start with Docker Compose (Recommended)

```bash
cp .env.example .env
# Edit .env to set strong JWT_SECRET_KEY, POSTGRES_PASSWORD, SEED_ADMIN_PASSWORD, and GEMINI_API_KEY
docker compose up --build -d
```

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Interactive OpenAPI Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health
- **WebSocket**: `ws://localhost:8000/ws?matchId=demo&since=0`

---

## Local Development Setup (Without Docker)

### 1. Environment Variables
Copy `.env.example` to `.env` and configure:
- `DATABASE_URL` (PostgreSQL: `postgresql+psycopg://user:pass@localhost:5432/krikbuzz_live`)
- `REDIS_URL` (`redis://localhost:6379/0`)
- `REDIS_ALLOW_FALLBACK` (`false` in production; set `true` only if running locally without a Redis server)
- `JWT_SECRET_KEY` (random 32+ char secret)
- `AI_PROVIDER` (`gemini`, `openai`, or `mock`)
- `GEMINI_API_KEY` (optional; deterministic fallback works cleanly when unset)
- `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD`

### 2. PostgreSQL & Redis Setup
- **PostgreSQL 16**: Create database `krikbuzz_live` and user `krikbuzz`.
- **Redis 7**: Start `redis-server` on port `6379`.

### 3. Backend Startup
```bash
cd backend
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux / macOS
# source .venv/bin/activate

pip install -r requirements.txt

# Run Alembic database migrations
alembic upgrade head

# Seed admin account, sample fans, and demo matches (idempotent)
python -m app.scripts.seed

# Start FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Frontend Startup
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

---

## Default Seeded Admin Account

Created idempotently by `python -m app.scripts.seed`:
- **Email**: value of `SEED_ADMIN_EMAIL` (default in `.env.example`: `admin@krikbuzz.live`)
- **Password**: value of `SEED_ADMIN_PASSWORD` (change before deploying!)

Sample fan accounts are also seeded (`aarav@krikbuzz.live`, `priya@krikbuzz.live`, `liam@krikbuzz.live` / `FanPass123!`).

---

## API Reference

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| GET | `/api/health` | Public | DB, Redis, AI, and WS health check |
| POST | `/api/auth/signup` | Public | Register fan account (returns JWT) |
| POST | `/api/auth/login` | Public | Authenticate (returns JWT) |
| GET | `/api/auth/me` | Bearer | Current user profile & prediction stats |
| GET | `/api/matches` | Public | List matches (`?status=live\|upcoming\|completed`) |
| GET | `/api/matches/{match_id}` | Public | Full match detail, scoreboard, batting/bowling cards |
| GET | `/api/matches/{match_id}/balls?since=0` | Public | Replay balls with `seq > since` ascending |
| POST | `/api/matches/{match_id}/predictions` | Bearer | Submit next-over bucket (`0-5`, `6-10`, `11+`) |
| GET | `/api/matches/{match_id}/predictions` | Optional | Current open over + authenticated user history |
| GET | `/api/matches/{match_id}/leaderboard` | Public | Live rankings by points & accuracy |
| GET | `/api/matches/{match_id}/chat` | Public | Match chat history |
| POST | `/api/matches/{match_id}/chat` | Bearer | Post message (5/10s rate limit + moderation `422`) |
| POST | `/api/matches/{match_id}/ask` | Public | Grounded match Q&A from stored data |
| GET | `/api/matches/{match_id}/simulate` | Admin | Simulator status |
| POST | `/api/matches/{match_id}/simulate` | Admin | Control simulator (`start`, `stop`, `reset`, `step`) |
| GET | `/api/admin/overview` | Admin | Platform metrics & active WebSocket counts |
| GET | `/api/admin/users` | Admin | List users |
| PATCH | `/api/admin/users/{user_id}/role` | Admin | Promote/demote user role |
| POST | `/api/admin/matches` | Admin | Create new match |
| PATCH | `/api/admin/matches/{match_id}` | Admin | Update match status/info |

---

## WebSocket Protocol

Connect to: `ws://localhost:8000/ws?matchId=demo&since=0`

Event types streamed as JSON:
- `ready`: Sent after replay completes (`{ type: "ready", match_id, last_seq, replayed_count }`)
- `ball`: New or replayed delivery (`type`, `seq`, `match_id`, `innings`, `over_number`, `ball_number`, `runs`, `extras`, `wickets`, `commentary`, etc.)
- `scoreboard`: Updated authoritative scoreboard snapshot
- `commentary_update`: Async AI commentary enhancement for an existing `seq`
- `chat`: Real-time fan chat message
- `leaderboard_update`: Updated leaderboard after an over completes
- `match_reset`: Demo match reset notification
- `ping` / `pong`: Heartbeat keepalive

---

## Demo Simulator

Admin users can start, stop, reset, or step the `demo` simulator from `/admin` or via API:

```bash
# Start continuous simulation (loops demo match indefinitely until stopped)
curl -X POST http://localhost:8000/api/matches/demo/simulate \
  -H "Authorization: Bearer <ADMIN_JWT>" \
  -H "Content-Type: application/json" \
  -d '{"action": "start", "interval_seconds": 2.5}'

# Deterministic single delivery (great for testing)
curl -X POST http://localhost:8000/api/matches/demo/simulate \
  -H "Authorization: Bearer <ADMIN_JWT>" \
  -H "Content-Type: application/json" \
  -d '{"action": "step", "runs": 4, "is_legal": true}'
```

---

## Running Automated Tests

```bash
# Backend (includes API contract, RBAC, scoring, rate limit, moderation 422,
# grounded Q&A, and 50 concurrent WebSocket clients receiving ordered balls)
cd backend
python -m pytest -v

# Frontend (Vitest + React Testing Library)
cd frontend
npm test

# Frontend Production Build
npm run build
```

---

## Scaling from 50 Concurrent Clients to 100,000 Fans

1. **Horizontal WebSocket Tier**: Run multiple FastAPI/Uvicorn replicas behind a WebSocket-capable load balancer (Nginx/ALB). Because every worker subscribes to Redis Pub/Sub (`krikbuzz:match:{id}:events`), any simulator/chat write on one worker fans out to all replicas.
2. **Database Read Offloading**: Add PostgreSQL read replicas for `GET /matches`, `GET /balls`, and leaderboards; use PgBouncer for connection pooling; partition `balls` and `chat_messages` by `match_id` or date as volume grows.
3. **Redis Scaling**: Move to Redis Cluster / Sentinel and shard Pub/Sub channels or introduce dedicated fan-out edge gateways (e.g., Centrifugo / NATS JetStream) once single-node Redis Pub/Sub throughput saturates.
4. **Caching & CDN**: Cache hot `GET /matches/{id}` and leaderboard responses for 1–2s in Redis; serve the React static bundle from a CDN.
5. **Backpressure & Slow Clients**: Drop/disconnect stalled WebSocket consumers so one slow mobile client cannot degrade latency for other subscribers.

---

## Known Limitations
- In this workspace environment, PostgreSQL, Redis, and Docker binaries were not pre-installed locally, so automated tests used an isolated SQLite database and the Redis-compatible in-memory adapter (`REDIS_ALLOW_FALLBACK=true`), while `docker-compose.yml` and Alembic migrations target PostgreSQL 16 and Redis 7.
- External LLM calls gracefully fall back to deterministic commentary, rule-based chat moderation, and database-grounded Q&A when `GEMINI_API_KEY` / `OPENAI_API_KEY` is not set.
- `Ask the Match` uses structured rule-based query resolution when no LLM key is configured, which covers standard match queries but not arbitrary free-form phrasing.
