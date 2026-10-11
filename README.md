# N-ATLAS Education Intelligence

Multilingual (English, Yoruba, Hausa, Igbo) education intelligence for Nigerian secondary schools:
**EduLine** (personalised learning), **ClassPulse** (class learning-gap analytics) and **ExamGap** (item analysis foundation).

> **Status: working MVP slice.** See "What works" below.
> All data in this repository is **synthetic and fictional**, labelled `[DEMO]`.
> The N-ATLAS integration will ship with a clearly labelled **mock** service; it is not an LLM.
> Risk levels (later phases) are educational support indicators, not predictions of a student's future.

See [docs/architecture.md](docs/architecture.md) for the full design.

## What works

- JWT login with roles (student, teacher, parent, admin) and per-class / per-student access control
- **ClassPulse:** class analytics, topic gaps, score distribution and automatic intervention groups, computed from assessment data (deterministic rules)
- **EduLine:** per-student weak-topic detection with prerequisite-aware recommendations
- **Intervention generator** with teacher approve / reject (human oversight), selectable in English, Yoruba, Hausa, Igbo
- **N-ATLAS abstraction:** `MockNAtlasService` (labelled demo mode, English templates only) and `NAtlasAPIService` (configured by env vars; untested against a live endpoint)
- Parent summary in plain language; student learning assistant
- React + TypeScript + Tailwind frontend; app-shell service worker and ONLINE/OFFLINE indicator
- MySQL schema, Alembic migration, synthetic seed data, 40+ backend tests

## Not built yet (roadmap)

Student risk model and ML training scripts, offline assessment with sync queue, ExamGap item-analysis endpoints, admin console, assessment creation and result upload screens, real translation (needs the N-ATLAS model).

## Run with Docker

```bash
cp .env.example .env          # set JWT_SECRET
docker compose up --build     # starts MySQL 8, applies migrations, serves the API on :8000
docker compose exec backend python -m app.database.seed
```

API docs: http://localhost:8000/docs

## Run without Docker

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
export DATABASE_URL=mysql+pymysql://natlas:natlas@localhost:3306/natlas?charset=utf8mb4
alembic upgrade head
python -m app.database.seed
uvicorn app.main:app --reload
```

## Tests

```bash
cd backend && pytest
```

Tests use in-memory SQLite for speed; migrations (upgrade, downgrade, upgrade) and seed were run against MariaDB 10.11, a MySQL-compatible server.
They have not yet been run on MySQL 8.0 itself, which is what `docker-compose.yml` uses. Please report any difference.

## Demo accounts

Seeded users use `@demo.natlas.example` emails: `admin@`, `f.adeyemi@` (maths teacher), `student01@`, `h.bello@` (parent).
Demo-only password: `DemoPass123!` (synthetic accounts only; never reuse it).

## Deploy

See [DEPLOY.md](DEPLOY.md) (Vercel + Render + managed MySQL).

## Frontend

```bash
cd frontend && cp .env.example .env && npm install && npm run dev
```

## Database setup without Docker (MySQL)

```sql
CREATE DATABASE natlas CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'natlas'@'localhost' IDENTIFIED BY 'natlas';
GRANT ALL ON natlas.* TO 'natlas'@'localhost';
```

Keep `?charset=utf8mb4` in `DATABASE_URL` so Yoruba, Igbo and Hausa characters are stored correctly.
