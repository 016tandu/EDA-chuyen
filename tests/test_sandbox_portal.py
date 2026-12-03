import csv
import json
from collections import Counter
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.entrypoint.api.app import app


@pytest.fixture(scope="module")
def portal():
    with TestClient(app) as client:
        yield client


def test_seed_csv_reproduces_indexed_scores_and_tree(portal):
    path = Path("src/entrypoint/static/sandbox-transactions.csv")
    with path.open(encoding="utf-8-sig", newline="") as source:
        cases = list(csv.DictReader(source))
    assert len({case["source_id"] for case in cases}) == 48
    assert Counter(case["expected_decision"] for case in cases) == {"APPROVE":16,"STEP_UP_2FA":16,"BLOCK":16}
    assert {entry["source_id"] for entry in portal.get("/api/v1/simulation/seeds").json()} == {
        int(case["source_id"]) for case in cases
    }
    for case in cases:
        stream = portal.post("/api/v1/simulation/stream", json=json.loads(case["request_json"]))
        events = [json.loads(line) for line in stream.text.splitlines()]
        assert [event["stage"] for event in events[:-1]] == ["validated","rules","cache","model","trace"]
        result = events[-1]["result"]
        original = portal.get("/api/v1/test-transactions/" + case["source_id"]).json()
        assert result["decision"] == original["decision"] == case["expected_decision"]
        assert result["fraud_probability"] == pytest.approx(original["fraud_probability"], abs=1e-10)
        assert result["fraud_probability"] == pytest.approx(float(case["expected_score"]))
        assert events[-2]["tree"] == original["model_analysis"]["tree_trace"]
        assert portal.get(f"/transactions/{result['transaction_id']}").status_code == 200


def test_rule_block_has_no_tree(portal):
    response = portal.post("/api/v1/simulation/stream", json={"source_id":3482916, "client_ip":"192.168.1.99"})
    events = [json.loads(line) for line in response.text.splitlines()]
    assert [event["stage"] for event in events[:-1]] == ["validated","rules"]
    assert events[-1]["status"] == 403
    assert "model_analysis" not in events[-1]["result"]


@pytest.mark.parametrize("invalid", [
    {"iban":"GB82WEST12345698765431"}, {"bic":"BAD"}, {"client_ip":"300.1.2.3"},
    {"email":"a..b@example.com"}, {"address":"..."}, {"billing_country":"VN","postal_code":"1234"},
    {"billing_country":"US","postal_code":"1234-56789"},
])
def test_preflight_and_scoring_agree_on_invalid_fields(portal, invalid):
    data = {"transaction_amt":50,"card_number":"4242424242424242","card_network":"visa","card_type":"credit",
            "email":"demo@example.com","address":"12 Đường Mẫu","iban":"GB82WEST12345698765432",
            "bic":"DEUTDEFF","billing_country":"VN","postal_code":"10000"}
    assert portal.post("/api/v1/simulation/validate", json=data).status_code == 200
    for path in ("validate","triage","stream"):
        assert portal.post("/api/v1/simulation/" + path, json={**data, **invalid}).status_code == 422
