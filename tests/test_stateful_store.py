from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from src.adapter.stateful_store import StatefulStore
from src.entrypoint.api.app import app


MODEL = Path(__file__).resolve().parents[1] / "models" / "poc_student_labels.txt"


@pytest.mark.skipif(not MODEL.exists(), reason="Student PoC model not available")
def test_history_persists_and_retry_is_idempotent(tmp_path, monkeypatch):
    db = tmp_path / "stateful.sqlite3"
    monkeypatch.setenv("STATEFUL_POC_DB", str(db))
    first_id = str(uuid4())
    payload = {
        "request_id": first_id, "transaction_amt": 50, "email": "demo@example.com",
        "card_number": "1234567890123456", "card_network": "visa", "card_type": "credit",
        "expiry": "12/29", "cvv": "123",
    }
    with TestClient(app) as client:
        first = client.post("/api/v1/stateful/payments", json=payload)
        assert first.status_code == 200, first.text
        assert first.json()["snapshot"]["prior_transaction_count"] == 0
        replay = client.post("/api/v1/stateful/payments", json=payload)
        assert replay.json()["replay"] is True
        assert client.post("/api/v1/stateful/payments", json={**payload, "transaction_amt": 51}).status_code == 409
    with TestClient(app) as client:
        next_payment = client.post("/api/v1/stateful/payments", json={
            **payload, "request_id": str(uuid4()), "transaction_amt": 100,
        })
        assert next_payment.status_code == 200, next_payment.text
        snapshot = next_payment.json()["snapshot"]
        assert snapshot["prior_transaction_count"] == 1
        assert snapshot["prior_mean_amount"] == 50
        assert snapshot["prior_customer_count"] == 1
        assert snapshot["model_features"]["card_freq"] == 1
        assert snapshot["model_features"]["card1_amt_mean"] is None
        assert len(client.get("/api/v1/stateful/payments").json()) == 2
    assert payload["card_number"].encode() not in db.read_bytes()


@pytest.mark.skipif(not MODEL.exists(), reason="Student PoC model not available")
def test_concurrent_submissions_produce_distinct_prior_counts(tmp_path):
    store = StatefulStore(tmp_path / "concurrent.sqlite3", MODEL)
    def submit(_):
        return store.evaluate(str(uuid4()), 50, "1234567890123456", "visa", "credit", "demo@example.com")
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(submit, range(4)))
    assert sorted(result["snapshot"]["prior_transaction_count"] for result in outcomes) == [0, 1, 2, 3]
