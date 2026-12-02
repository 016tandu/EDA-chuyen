"""SQLite-backed experiment for pre-transaction feature snapshots."""

import hashlib
import json
import math
import sqlite3
import time
from pathlib import Path

import lightgbm as lgb
import pandas as pd


class StatefulStore:
    def __init__(self, database: Path, model_path: Path):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.model = lgb.Booster(model_file=str(model_path))
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    request_id TEXT PRIMARY KEY,
                    fingerprint TEXT NOT NULL,
                    card_key TEXT NOT NULL,
                    customer_key TEXT,
                    timestamp_ns INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    features_json TEXT NOT NULL,
                    score REAL NOT NULL
                )
            """)
            columns = {row["name"] for row in db.execute("PRAGMA table_info(payments)")}
            if "customer_key" not in columns:
                db.execute("ALTER TABLE payments ADD COLUMN customer_key TEXT")
            db.execute("CREATE INDEX IF NOT EXISTS payments_card_time ON payments(card_key, timestamp_ns)")
            db.execute("CREATE INDEX IF NOT EXISTS payments_customer_time ON payments(customer_key, timestamp_ns)")

    def _connect(self):
        db = sqlite3.connect(self.database, timeout=30)
        db.row_factory = sqlite3.Row
        return db

    def evaluate(self, request_id, amount, card_number, network, card_type, email):
        # Inputs are simulated card identifiers, never persist the number or CVC.
        card_key = hashlib.sha256(card_number.encode("ascii")).hexdigest()
        normalized_email = email.strip().lower()
        customer_key = hashlib.sha256(normalized_email.encode("utf-8")).hexdigest()
        email_domain = normalized_email.rsplit("@", 1)[1]
        fingerprint = hashlib.sha256(json.dumps(
            [amount, card_key, customer_key, network, card_type, email_domain], separators=(",", ":")
        ).encode("utf-8")).hexdigest()
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT * FROM payments WHERE request_id = ?", (request_id,)).fetchone()
            if existing:
                if existing["fingerprint"] != fingerprint:
                    raise ValueError("Mã yêu cầu đã được dùng với dữ liệu khác.")
                db.commit()
                return self._serialize(existing, replay=True)

            last = db.execute("SELECT MAX(timestamp_ns) AS value FROM payments").fetchone()["value"]
            timestamp_ns = max(time.time_ns(), (last or 0) + 1)
            history = db.execute(
                "SELECT COUNT(*) AS count, AVG(amount) AS mean FROM payments WHERE card_key = ?",
                (card_key,),
            ).fetchone()
            customer_count = db.execute(
                "SELECT COUNT(*) FROM payments WHERE customer_key = ?", (customer_key,)
            ).fetchone()[0]
            # IEEE-CIS card1 grouping and relative clock have no verified online mapping.
            features = {
                "TransactionAmt": amount, "log_TransactionAmt": math.log1p(amount),
                "card4": network, "card6": card_type, "P_emaildomain": email_domain,
                "hour_of_day": None, "day_of_week": None, "card_freq": history["count"],
                "card1_amt_mean": None, "card1_amt_std": None,
                "amt_to_mean_card1": None, "amt_to_std_card1": None,
            }
            row = pd.DataFrame([features], columns=self.model.feature_name())
            for col in ("card4", "card6", "P_emaildomain"):
                row[col] = row[col].astype("category")
            for col in set(row.columns) - {"card4", "card6", "P_emaildomain"}:
                row[col] = pd.to_numeric(row[col])
            score = float(self.model.predict(row, num_threads=1)[0])
            snapshot = {
                "model_features": features,
                "prior_transaction_count": history["count"],
                "prior_mean_amount": history["mean"],
                "prior_customer_count": customer_count,
            }
            db.execute(
                "INSERT INTO payments (request_id, fingerprint, card_key, customer_key, timestamp_ns, amount, features_json, score) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (request_id, fingerprint, card_key, customer_key, timestamp_ns, amount,
                 json.dumps(snapshot, ensure_ascii=False), score),
            )
            saved = db.execute("SELECT * FROM payments WHERE request_id = ?", (request_id,)).fetchone()
            db.commit()
            return self._serialize(saved)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _serialize(row, replay=False):
        return {
            "request_id": row["request_id"], "timestamp_ns": row["timestamp_ns"],
            "amount": row["amount"], "score": row["score"],
            "snapshot": json.loads(row["features_json"]), "replay": replay,
        }

    def recent(self):
        with self._connect() as db:
            return [self._serialize(row) for row in db.execute(
                "SELECT * FROM payments ORDER BY timestamp_ns DESC LIMIT 50"
            ).fetchall()]
