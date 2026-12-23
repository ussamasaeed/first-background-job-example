# First Background Job (Python + FastAPI + Inngest)

A small learning project demonstrating:
- `GET /health` — normal request/response API.
- `POST /reports` — immediately returns HTTP `202` and queues an 8-second report.
- `GET /reports/{report_id}` — checks whether the report is queued, processing, or completed.
- `say-hello` — Inngest event function triggered by `test/hello`, sleeping for 5 seconds.
- `daily-clock-job` — a cron function scheduled for 08:00 every day (server/Dev Server timezone).

## Requirements

- Python 3.10+
- Node.js/npm (only for running the Inngest Dev Server through `npx`)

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

## 3. Start the Inngest Dev Server

Open a second terminal in the project directory:

```bash
npx inngest-cli@latest dev -u http://localhost:8000/api/inngest
```

Open the dashboard at <http://localhost:8288>. The app should appear as `report-api`.

### Test `say-hello`

In the Inngest dashboard, open the `say-hello` function and invoke it with:

```json
{"name":"test"}
```

It should show the five-second sleep step and then complete with `Hello from the background!`.

## 4. Test the report background job

In a third terminal:

```bash
curl -i -X POST http://localhost:8000/reports
```

The API responds immediately with HTTP `202` and a `report_id`. Copy that ID into:

```bash
curl http://localhost:8000/reports/PASTE_REPORT_ID_HERE
```

The status should move from `queued` to `processing` and then `completed` after about eight seconds. When completed, the response includes the report result.

## 5. Test the cron job

`daily-clock-job` is configured with `0 8 * * *` (08:00 every day). It runs from the schedule without an HTTP request. To test it immediately during development, temporarily change the cron expression to `*/1 * * * *` (once per minute), wait for a run in the Inngest dashboard, then change it back to `0 8 * * *`.

## 6. Publish to GitHub

Create an empty repository on GitHub, then run:

```bash
git init
git add .
git commit -m "Stage 0-1: FastAPI and Inngest background jobs"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

Replace the remote URL with your own repository URL. GitHub publishing requires your GitHub account/authentication; this ZIP is ready to initialize and push.

## Notes / learning limitations

- The report state is kept in process memory to keep the assignment approachable. Restarting the API loses report status/results, and multiple API instances will not share state. A production app should persist jobs/results in a database.
- The cron function is scheduled in the Inngest Dev Server's configured timezone. Confirm timezone settings before relying on a production schedule.
- `INNGEST_DEV=1` is for local development. Do not use it when connecting the app to Inngest Cloud.
