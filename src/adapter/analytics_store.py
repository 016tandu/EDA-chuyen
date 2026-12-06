"""Durable evidence and indexed summaries for the operator portal."""
import json
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


metadata = sa.MetaData()
payments = sa.Table(
    "fraud_transactions", metadata,
    sa.Column("transaction_id", sa.BigInteger, primary_key=True, autoincrement=False),
    sa.Column("created_at", sa.String(40), nullable=False, index=True),
    sa.Column("source", sa.String(16), nullable=False, index=True),
    sa.Column("batch_id", sa.String(40), index=True),
    sa.Column("decision", sa.String(24), nullable=False, index=True),
    sa.Column("status", sa.String(24), nullable=False),
    sa.Column("amount", sa.Float, nullable=False),
    sa.Column("score", sa.Float),
    sa.Column("latency_ms", sa.Float),
    sa.Column("device", sa.String(100)),
    sa.Column("evidence", sa.Text, nullable=False),
)
attempts = sa.Table(
    "fraud_otp_attempts", metadata,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("transaction_id", sa.BigInteger, sa.ForeignKey(payments.c.transaction_id), index=True),
    sa.Column("at", sa.String(40), nullable=False),
    sa.Column("verified", sa.Boolean, nullable=False),
)
summary_columns = [column for column in payments.c if column.name != "evidence"]


class AnalyticsStore:
    def __init__(self, url):
        self.engine = sa.create_engine(url, pool_pre_ping=True)
        metadata.create_all(self.engine)

    def save(self, record):
        result = record["result"]
        key = record["transaction_id"]
        values = dict(transaction_id=key, created_at=record["created_at"], source=record["source"],
                      batch_id=record.get("batch_id"), decision=result.get("decision", "RULE_BLOCK"),
                      status=record["status"], amount=record["input"]["transaction_amt"],
                      score=result.get("fraud_probability"), latency_ms=result.get("latency_ms"),
                      device=record.get("device"), evidence=json.dumps(record, ensure_ascii=False, allow_nan=False))
        try:
            with self.engine.begin() as db:
                db.execute(payments.insert().values(**values))
        except IntegrityError:
            previous = self.get(key)
            if previous is None or not record.get("fingerprint") or previous.get("fingerprint") != record["fingerprint"]:
                raise ValueError("Mã giao dịch đã thuộc một yêu cầu khác.")
            return previous
        return record

    def has(self, key):
        with self.engine.connect() as db:
            return db.scalar(sa.select(payments.c.transaction_id).where(payments.c.transaction_id == key)) is not None

    def get(self, key):
        with self.engine.connect() as db:
            row = db.execute(sa.select(payments.c.evidence, payments.c.status)
                             .where(payments.c.transaction_id == key)).first()
            if row is None:
                return None
            record = json.loads(row.evidence)
            record["status"] = row.status
            record["otp_attempts"] = [dict(item) for item in db.execute(
                sa.select(attempts.c.at, attempts.c.verified)
                .where(attempts.c.transaction_id == key).order_by(attempts.c.id)).mappings()]
            return record

    def verify(self, key, verified):
        with self.engine.begin() as db:
            updated = db.execute(payments.update().where(payments.c.transaction_id == key,
                payments.c.status == "PENDING_OTP").values(status="AUTHORIZED" if verified else "PENDING_OTP"))
            if not updated.rowcount:
                return False
            db.execute(attempts.insert().values(transaction_id=key, at=utc_now(), verified=verified))
            return True

    def page(self, conditions=(), *, offset=0, limit=None, order="recent"):
        ordering = {"recent": payments.c.created_at.desc(), "amount": payments.c.amount.desc(),
                    "risk": payments.c.score.desc().nulls_last()}
        query = sa.select(*summary_columns).where(*conditions).order_by(ordering[order], payments.c.transaction_id.desc())
        with self.engine.connect() as db:
            return [dict(row) for row in db.execute(query.offset(offset).limit(limit)).mappings()]

    def overview(self, conditions):
        count = sa.func.count()
        amount = sa.func.sum(payments.c.amount)
        day = sa.func.substr(payments.c.created_at, 1, 10)
        with self.engine.connect() as db:
            groups = db.execute(sa.select(payments.c.decision, count, amount)
                                .where(*conditions).group_by(payments.c.decision)).all()
            blocked = sa.func.sum(sa.case((payments.c.decision.in_(["BLOCK", "RULE_BLOCK"]), 1), else_=0))
            dates = db.execute(sa.select(day, count, blocked).where(*conditions).group_by(day).order_by(day)).all()
            pending = db.scalar(sa.select(count).select_from(payments).where(*conditions, payments.c.status == "PENDING_OTP"))
            hour = sa.func.substr(payments.c.created_at, 12, 2)
            hours = db.execute(sa.select(hour, payments.c.decision, count)
                               .where(*conditions).group_by(hour, payments.c.decision)).all()
            bucket = sa.case(*[(payments.c.score < edge / 10, edge - 1) for edge in range(1, 10)], else_=9)
            scores = sa.select(bucket.label("bucket")).where(*conditions, payments.c.score.is_not(None)).subquery()
            buckets = dict(db.execute(sa.select(scores.c.bucket, count).group_by(scores.c.bucket)).all())
        return {"total": sum(n for _, n, _ in groups), "amount": sum(v for _, _, v in groups),
                "decisions": {k: {"count": n, "amount": v} for k, n, v in groups},
                "histogram": [buckets.get(i, 0) for i in range(10)],
                "pending_otp": pending,
                "hours": [{"hour": int(h), "decision": decision, "count": n} for h, decision, n in hours],
                "days": [{"date": d, "count": n, "blocked": b} for d, n, b in dates]}
