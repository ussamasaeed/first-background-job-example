# First Background Job — Python + FastAPI + Inngest

A small learning project demonstrating the request/background-job/cron pattern.

## Included endpoints and jobs

- `GET /health` — returns `{"status":"ok"}`.
- `POST /reports` — accepts `{"topic":"cats"}`, stores a pending report, sends `report/requested`, and immediately returns HTTP `202` with its `id` and `status`.
- `GET /reports/{id}` — returns the saved report (`pending` first, then `done` with a `result`); unknown IDs return `404`.
- `say-hello` — Inngest event function triggered by `test/hello`; waits five seconds.
- `make-report` — triggered by `report/requested`; waits eight seconds, builds the result, and saves it in the in-memory map.
- `daily-clock-job` — cron function scheduled for 08:00 every day, without an HTTP request.

## Requirements

- Python 3.10+
- Node.js/npm (to run the Inngest Dev Server with `npx`)

## 1. Install

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell:
# .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
```

## 2. Start the API

Keep this terminal running:

```bash
# macOS/Linux:
INNGEST_DEV=1 uvicorn app.main:app --reload --port 8000

# Windows PowerShell:
# $env:INNGEST_DEV="1"
# uvicorn app.main:app --reload --port 8000
```

Check the health endpoint:

```bash
curl -i http://localhost:8000/health
```

Expected: HTTP 200 and `{"status":"ok"}`.

## 3. Start Inngest

Open a second terminal in the project directory:

```bash
npx inngest-cli@latest dev -u http://localhost:8000/api/inngest
```

Open <http://localhost:8288>. Find the `report-api` app and its functions.

### Test `say-hello`

Invoke `say-hello` from the dashboard with event data such as:

```json
{"name":"test"}
```

It should show the five-second sleep step and complete with `Hello from the background!`.

## 4. Test Stage 2: fast accept, slow work later

Create a report (the response should arrive immediately with HTTP 202):

```bash
curl -i -X POST http://localhost:8000/reports \\
  -H "Content-Type: application/json" \\
  -d '{"topic":"cats"}'
```

Copy the returned `id`, then poll its status:

```bash
curl http://localhost:8000/reports/PASTE_ID_HERE
```

It should initially return `status: pending`. After the eight-second background step, it should return `status: done` and include a `result` object. Unknown IDs return HTTP 404.

## 5. Test the cron job

`daily-clock-job` uses `0 8 * * *` (08:00 every day). To see it run during development, temporarily change the cron expression in `app/main.py` to `*/1 * * * *` (once per minute), wait for a run in the Inngest dashboard, then restore `0 8 * * *`.

## 6. Publish to GitHub

Create an empty repository on GitHub, then run:

```bash
git init
git add .
git commit -m "Stage 2: 202 + background job + status endpoint"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

Replace the remote URL with your repository URL. GitHub publishing requires your GitHub account/authentication.

## Learning note

Report state is deliberately stored in a Python dictionary, as requested for this assignment. It is lost when the API process restarts and is not shared across multiple API instances. A production system should persist report state/results in a database. The cron schedule uses the timezone configured for the Inngest Dev Server or deployment.
