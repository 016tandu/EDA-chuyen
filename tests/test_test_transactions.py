import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.entrypoint.api.app import app
from src.usecase.test_transaction import load_test_transaction


DATA = Path("data/processed")
DATA_AVAILABLE = (DATA / "train_transaction.parquet").exists() and (DATA / "train_identity.parquet").exists()


@pytest.mark.skipif(not DATA_AVAILABLE, reason="Bộ dữ liệu IEEE-CIS chưa có tại data/processed")
def test_entered_test_transaction_runs_real_model_and_label():
    with TestClient(app) as client:
        for transaction_id, expected_decision, expected_label, expected_score in [
            (3482916, "APPROVE", 0, 0.0028575244348722152),
            (3482910, "STEP_UP_2FA", 0, 0.2600323758146545),
            (3484630, "BLOCK", 1, 0.9879501704079816),
        ]:
            response = client.get(f"/api/v1/test-transactions/{transaction_id}")
            assert response.status_code == 200, response.text
            result = response.json()
            assert result["transaction_id"] == transaction_id
            assert result["decision"] == expected_decision
            assert result["label"] == expected_label
            assert result["day"] >= 150
            assert result["fraud_probability"] == pytest.approx(expected_score, abs=1e-10)
            analysis = result["model_analysis"]
            reconstructed = 1 / (1 + math.exp(-analysis["final_log_odds"]))
            assert reconstructed == pytest.approx(result["fraud_probability"], abs=1e-10)
            assert len(analysis["feature_effects"]) == 440


@pytest.mark.skipif(not DATA_AVAILABLE, reason="Bộ dữ liệu IEEE-CIS chưa có tại data/processed")
def test_test_transaction_rejects_training_and_missing_ids():
    with TestClient(app) as client:
        assert client.get("/api/v1/test-transactions/2987000").status_code == 404
        assert client.get("/api/v1/test-transactions/999999999").status_code == 404
        assert client.get("/api/v1/test-transactions/0").status_code == 422
        page = client.get("/test-transactions")
        assert page.status_code == 200
        assert 'name="transaction_id"' in page.text


def test_test_transaction_missing_dataset_raises_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_test_transaction(tmp_path, 3482916, [], [])


@pytest.mark.skipif(not DATA_AVAILABLE, reason="Bộ dữ liệu IEEE-CIS chưa có tại data/processed")
def test_list_test_transactions_pagination_and_filters():
    with TestClient(app) as client:
        first = client.get("/api/v1/test-transactions", params={"limit": 2}).json()
        second = client.get("/api/v1/test-transactions", params={"offset": 2, "limit": 2}).json()
        assert first["total"] == second["total"] > 2
        assert {row["TransactionID"] for row in first["items"]}.isdisjoint(
            row["TransactionID"] for row in second["items"]
        )
        found = client.get("/api/v1/test-transactions", params={"query": "3482916"}).json()
        assert [row["TransactionID"] for row in found["items"]] == [3482916]
        fraud = client.get("/api/v1/test-transactions", params={"label": 1, "limit": 5}).json()
        assert fraud["total"] > 0
        assert all(row["isFraud"] == 1 for row in fraud["items"])


@pytest.mark.skipif(not DATA_AVAILABLE, reason="Bộ dữ liệu IEEE-CIS chưa có tại data/processed")
def test_raw_test_transaction_includes_original_identity_when_available():
    with TestClient(app) as client:
        plain = client.get("/api/v1/test-transactions/3482916/raw").json()
        identity = client.get("/api/v1/test-transactions/3484630/raw").json()
        assert not plain["has_identity"]
        assert identity["has_identity"]
        assert len(plain["fields"]) == 394
        assert any(field["name"] == "DeviceInfo" for field in identity["fields"])
        assert client.get("/api/v1/test-transactions/2987000/raw").status_code == 404
