import datetime
import logging
import uuid
from typing import Any

import inngest
import inngest.fast_api
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)

# In-memory storage: reports disappear when the API process restarts.
reports: dict[str, dict[str, Any]] = {}

inngest_client = inngest.Inngest(
    app_id="report-api",
    logger=logging.getLogger("uvicorn"),
    is_production=False,
)


class ReportRequest(BaseModel):
    topic: str


@inngest_client.create_function(
    fn_id="say-hello",
    trigger=inngest.TriggerEvent(event="test/hello"),
)
async def say_hello(ctx: inngest.Context) -> str:
    await ctx.step.sleep("wait-five-seconds", datetime.timedelta(seconds=5))
    return "Hello from the background!"


@inngest_client.create_function(
    fn_id="make-report",
    trigger=inngest.TriggerEvent(event="report/requested"),
)
async def make_report(ctx: inngest.Context) -> dict[str, Any]:
    report_id = str(ctx.event.data["id"])
    topic = str(ctx.event.data["topic"])

    # This is the deliberately slow part; the HTTP request has already returned.
    await ctx.step.sleep("do-the-slow-work", datetime.timedelta(seconds=8))

    async def build_and_save_report() -> dict[str, Any]:
        result = {
            "summary": f"This is your demo report about {topic}.",
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        reports[report_id]["status"] = "done"
        reports[report_id]["result"] = result
        return reports[report_id]

    return await ctx.step.run("build-report", build_and_save_report)


@inngest_client.create_function(
    fn_id="daily-clock-job",
    trigger=inngest.TriggerCron(cron="0 8 * * *"),
)
async def daily_clock_job(ctx: inngest.Context) -> dict[str, str]:
    # Triggered by the schedule, without an HTTP request.
    return await ctx.step.run(
        "write-daily-cron-log",
        lambda: {
            "message": "Daily scheduled job ran.",
            "ran_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        },
    )


app = FastAPI(title="First Background Job API", version="1.0.0")

inngest.fast_api.serve(
    app,
    inngest_client,
    [say_hello, make_report, daily_clock_job],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/reports", status_code=202)
async def create_report(request: ReportRequest):
    report_id = str(uuid.uuid4())
    reports[report_id] = {
        "id": report_id,
        "topic": request.topic,
        "status": "pending",
    }

    try:
        await inngest_client.send(
            inngest.Event(
                name="report/requested",
                data={"id": report_id, "topic": request.topic},
            )
        )
    except Exception:
        reports.pop(report_id, None)
        raise HTTPException(status_code=503, detail="Could not queue report")

    return {"id": report_id, "status": "pending"}


@app.get("/reports/{report_id}")
async def get_report_status(report_id: str):
    report = reports.get(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return report
