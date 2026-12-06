import csv
import io
import json
from pathlib import Path
from datetime import date, datetime, time, timezone
from typing import Literal
from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from src.adapter.analytics_store import attempts, payments, summary_columns


router = APIRouter(prefix="/api/v1/analytics")
REPORTS = Path(__file__).resolve().parents[3] / "reports"


def filters(source: Literal["sandbox", "manual", "checkout"] | None = None,
            decision: Literal["APPROVE", "STEP_UP_2FA", "BLOCK", "RULE_BLOCK", "REJECT"] | None = None,
            batch_id: UUID | None = None, start: date | None = None, end: date | None = None,
            query: str = Query("", max_length=16, pattern=r"^[0-9]*$"),
            device: Literal["mobile", "desktop"] | None = None,
            payment_status: Literal["APPROVE", "BLOCK", "RULE_BLOCK", "PENDING_OTP", "AUTHORIZED"] | None = None,
            min_score: float | None = Query(None, ge=0, le=1), max_score: float | None = Query(None, ge=0, le=1)):
    if (start and end and start > end) or (min_score is not None and max_score is not None and min_score > max_score):
        raise HTTPException(422, "Khoảng lọc không hợp lệ.")
    c = payments.c
    conditions = []
    for column, value in [(c.source, source), (c.device, device), (c.status, payment_status),
                          (c.batch_id, str(batch_id) if batch_id else None)]:
        if value is not None:
            conditions.append(column == value)
    if decision:
        conditions.append(c.decision.in_(["BLOCK", "RULE_BLOCK"]) if decision == "REJECT" else c.decision == decision)
    if start:
        conditions.append(c.created_at >= start.isoformat())
    if end:
        conditions.append(c.created_at <= datetime.combine(end, time.max, timezone.utc).isoformat())
    if query:
        conditions.append(sa.cast(c.transaction_id, sa.String).like(query + "%"))
    if min_score is not None:
        conditions.append(c.score >= min_score)
    if max_score is not None:
        conditions.append(c.score <= max_score)
    return conditions


@router.get("/overview")
def overview(request: Request, conditions=Depends(filters)):
    return request.app.state.analytics.overview(conditions)


@router.get("/transactions")
def transactions(request: Request, conditions=Depends(filters), offset: int = Query(0, ge=0),
                 limit: int = Query(25, ge=1, le=100), order: Literal["recent", "risk", "amount"] = "recent"):
    store = request.app.state.analytics
    with store.engine.connect() as db:
        total = db.scalar(sa.select(sa.func.count()).select_from(payments).where(*conditions))
    return {"total": total, "items": store.page(conditions, offset=offset, limit=limit, order=order)}


@router.get("/transactions.csv")
def export_csv(request: Request, conditions=Depends(filters)):
    store = request.app.state.analytics
    def generate():
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([col.name for col in summary_columns])
        yield "\ufeff" + buf.getvalue()
        query = sa.select(*summary_columns).where(*conditions).order_by(payments.c.created_at.desc(),
                                                                        payments.c.transaction_id.desc())
        with store.engine.connect() as db:
            for row in db.execution_options(yield_per=250).execute(query):
                buf.seek(0)
                buf.truncate()
                writer.writerow(row)
                yield buf.getvalue()
    return StreamingResponse(generate(), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="transactions.csv"'})


@router.get("/risk")
def risk(request: Request, conditions=Depends(filters)):
    store = request.app.state.analytics
    c = payments.c
    band = sa.case((c.amount < 100, 0), (c.amount < 500, 1), (c.amount < 1000, 2), (c.amount < 5000, 3), else_=4)
    data = sa.select(band.label("band"), c.device, c.decision).where(*conditions).subquery()
    def grouped(db, col):
        return [dict(row) for row in db.execute(sa.select(col, data.c.decision, sa.func.count().label("count"))
            .group_by(col, data.c.decision).order_by(col, data.c.decision)).mappings()]
    with store.engine.connect() as db:
        amounts, devices = grouped(db, data.c.band), grouped(db, data.c.device)
    return {"amounts": amounts, "devices": devices,
            "highest": store.page([*conditions, c.score.is_not(None)], limit=10, order="risk")}


@router.get("/authentication")
def authentication(request: Request, conditions=Depends(filters)):
    eligible = sa.select(payments.c.transaction_id).where(*conditions, payments.c.decision == "STEP_UP_2FA").subquery()
    query = sa.select(attempts.c.verified, sa.func.count().label("count")).join(
        eligible, attempts.c.transaction_id == eligible.c.transaction_id).group_by(attempts.c.verified)
    with request.app.state.analytics.engine.connect() as db:
        requested = db.scalar(sa.select(sa.func.count()).select_from(eligible))
        tried = db.scalar(sa.select(sa.func.count(sa.distinct(attempts.c.transaction_id)))
                          .where(attempts.c.transaction_id.in_(sa.select(eligible.c.transaction_id))))
        counts = dict(db.execute(query).all())
    return {"requested": requested, "submitted": tried, "verified": counts.get(True, 0),
            "pending": requested - counts.get(True, 0), "wrong_attempts": counts.get(False, 0)}


@router.get("/experiments")
def model_experiments():
    return json.loads((REPORTS / "stateful_poc_metrics.json").read_text(encoding="utf8"))


@router.get("/storage")
def storage(request: Request):
    engine = request.app.state.analytics.engine
    with engine.connect() as db:
        total = db.scalar(sa.select(sa.func.count()).select_from(payments))
        recent = db.scalars(sa.select(payments.c.evidence).where(payments.c.score.is_not(None))
                            .order_by(payments.c.created_at.desc()).limit(100))
        quality = {}
        for raw in recent:
            record = json.loads(raw)
            sample = quality.setdefault(record["source"], {"records": 0, "fields": 0, "missing": 0})
            sample["records"] += 1
            for item in record["model_analysis"]["feature_effects"]:
                sample["fields"] += 1
                sample["missing"] += int(item["value"] is None)
    return {"database": engine.dialect.name, "saved": total, "versions": request.app.state.versions,
            "recent_quality": quality}
