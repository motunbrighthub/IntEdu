# Deploying (live link in ~20 minutes)

Architecture: **Vercel** (frontend) → **Render** (FastAPI, Docker) → **managed MySQL**.

## 1. Push to GitHub
```bash
cd natlas-education-intelligence
git init && git add . && git commit -m "N-ATLAS Education Intelligence MVP"
git branch -M main
git remote add origin https://github.com/<you>/natlas-education-intelligence.git
git push -u origin main
```
`.env` is git-ignored. Never commit real secrets.

## 2. MySQL database
Create a free MySQL database (for example Aiven for MySQL or TiDB Cloud Serverless; check their current free-tier terms).
Build the URL from its connection details:

```
mysql+pymysql://USER:PASSWORD@HOST:PORT/DBNAME?charset=utf8mb4
```
If the provider requires TLS (most do), append `&ssl_ca=/etc/ssl/certs/ca-certificates.crt`.
Keep `charset=utf8mb4` so Yoruba, Igbo and Hausa characters are stored correctly.

## 3. Backend on Render
1. New → Web Service → connect the GitHub repo → **Runtime: Docker**, **Dockerfile path `backend/Dockerfile`, Docker context `backend`** (or use the `render.yaml` Blueprint).
2. Environment variables:

| Variable | Value |
|---|---|
| `APP_ENV` | `production` |
| `DATABASE_URL` | the URL from step 2 |
| `JWT_SECRET` | 32+ random characters (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `CORS_ORIGINS` | your Vercel URL, e.g. `https://your-app.vercel.app` (add after step 4, then redeploy) |
| `SEED_DEMO_DATA` | `true` (loads synthetic demo data once; skipped if data exists) |
| `NATLAS_PROVIDER` | `mock` |

On start the container runs `alembic upgrade head`, seeds if enabled, then serves.
Check `https://<render-url>/health` and `/health/db` return `{"status":"ok"}`. API docs are at `/docs`.
Free Render instances sleep when idle, so the first request can take about a minute.

## 4. Frontend on Vercel
1. Import the GitHub repo → **Root Directory: `frontend`** → framework Vite.
2. Environment variable: `VITE_API_URL` = your Render URL (no trailing slash).
3. Deploy, then put the Vercel URL into `CORS_ORIGINS` on Render and redeploy the backend.

## 5. Check
Open the Vercel URL, sign in as `f.adeyemi@demo.natlas.example` (password in README), pick a group, generate and approve an intervention.

## Later: real N-ATLAS
Set `NATLAS_PROVIDER=api`, `NATLAS_API_URL`, `NATLAS_API_KEY`, `NATLAS_MODEL`. See `docs/natlas-integration.md`.
