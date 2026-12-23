import datetime
import logging
import uuid
from typing import Any

import inngest
import inngest.fast_api
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO)

# In-memory storage keeps this teaching example small.
# For production, store job state/results in a database or Redis.
reports: dict[str, dict[str, Any]] = {}

inngest_client = inngest.Inngest(
    app_id="report-api",
    logger=logging.getLogger("uvicorn"),
    is_production=False,
)


@inngest_client.create_function(
    fn_id="say-hello",
    trigger=inngest.TriggerEvent(event="test/hello"),
)
async def say_hello(ctx: inngest.Context) -> str:
    await ctx.step.sleep("wait-five-seconds", datetime.timedelta(seconds=5))
    return "Hello from the background!"


@inngest_client.create_function(
    fn_id="generate-report",
    trigger=inngest.TriggerEvent(event="report/requested"),
)
async def generate_report(ctx: inngest.Context) -> dict[str, Any]:
    report_id = str(ctx.event.data["report_id"])

    async def mark_processing() -> str:
        reports[report_id]["status"] = "processing"
        return "processing"

    await ctx.step.run("mark-report-processing", mark_processing)
    await ctx.step.sleep("build-report-for-eight-seconds", datetime.timedelta(seconds=8))

    async def build_report() -> dict[str, Any]:
        result = {
            "report_id": report_id,
            "summary": "This is your demo report.",
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        reports[report_id]["status"] = "completed"
        reports[report_id]["result"] = result
        return result

    return await ctx.step.run("create-report", build_report)


@inngest_client.create_function(
    fn_id="daily-clock-job",
    trigger=inngest.TriggerCron(cron="0 8 * * *"),
)
async def daily_clock_job(ctx: inngest.Context) -> dict[str, str]:
    # Triggered by the schedule, not by an API request.
    return await ctx.step.run(
        "write-daily-cron-log",
        lambda: {
            "message": "Daily scheduled job ran.",
            "ran_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        },
    )


app = FastAPI(title="First Background Job API", version="1.0.0")

# Inngest calls this route to discover and execute the functions above.
inngest.fast_api.serve(
    app,
    inngest_client,
    [say_hello, generate_report, daily_clock_job],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/reports", status_code=202)
async def create_report():
    report_id = str(uuid.uuid4())
    reports[report_id] = {"status": "queued", "result": None}

    try:
        await inngest_client.send(
            inngest.Event(
                name="report/requested",
                data={"report_id": report_id},
            )
        )
    except Exception:
        reports.pop(report_id, None)
        raise HTTPException(status_code=503, detail="Could not queue report")

    return JSONResponse(
        status_code=202,
        content={
            "report_id": report_id,
            "status": "queued",
            "status_url": f"/reports/{report_id}",
        },
    )


@app.get("/reports/{report_id}")
async def get_report_status(report_id: str):
    report = reports.get(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    response = {"report_id": report_id, "status": report["status"]}
    if report["result"] is not None:
        response["result"] = report["result"]
    return response
