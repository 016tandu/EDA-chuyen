from uuid import uuid4

from fastapi.testclient import TestClient

from src.entrypoint.api.app import app


def test_restart_keeps_original_decision_otp_and_tree(monkeypatch, tmp_path):
    monkeypatch.setenv("FRAUD_DATABASE_URL", "sqlite:///" + (tmp_path / "restart.db").as_posix())
    batch = str(uuid4())
    payment = {"source_id": 3482910, "batch_id": batch}
    with TestClient(app) as client:
        result = client.post("/api/v1/simulation/triage", json=payment).json()
        key = result["transaction_id"]
        route = f"/api/v1/demo/transactions/{key}"
        for otp in ["000000", "123456"]:
            client.post(route + "/verify", json={"transaction_id": key, "otp_code": otp}).raise_for_status()
        other = client.post("/api/v1/simulation/triage", json={"source_id": 3484630, "client_ip": "192.168.1.99"})
        assert other.status_code == 403
        record = client.get(route).json()
    with TestClient(app) as client:
        assert client.get(route).json() == record
        assert [a["verified"] for a in record["otp_attempts"]] == [False, True]
        assert record["source_seconds"] > 0
        tree = client.get(route + "/trees/1").json()
        assert tree["leaf_index"] == result["model_analysis"]["leaf_indices"][1]
        assert tree["tree_index"] == 1
        topology = tree["topology"]
        assert topology["root"] in topology["nodes"]
        for parent, children in topology["branches"].items():
            assert topology["nodes"][parent]["feature"]
            assert len(children) == 2
            assert all(child in topology["nodes"] for child in children)
        assert topology["nodes"][f"leaf-{tree['leaf_index']}"]["leaf_value"] == tree["leaf_value"]
        replay = client.post("/api/v1/simulation/triage", json={**payment, "transaction_id": key}).json()
        assert replay["payment_status"] == "AUTHORIZED"
        assert client.get(route).json() == record
        assert client.post("/api/v1/simulation/triage", json={**payment, "source_id":3484630,
                                                              "transaction_id":key}).status_code == 409
        filters = {"batch_id": batch, "decision": "STEP_UP_2FA"}
        stats = client.get("/api/v1/analytics/overview", params=filters).json()
        assert stats["total"] == sum(stats["histogram"]) == 1
        assert stats["pending_otp"] == 0
        assert sum(day["blocked"] for day in stats["days"]) == 0
        authorized = client.get("/api/v1/analytics/transactions", params={**filters,"payment_status":"AUTHORIZED"}).json()
        assert authorized["total"] == 1 and authorized["items"][0]["transaction_id"] == key
        rows = client.get("/api/v1/analytics/transactions", params=filters).json()
        assert rows["total"] == 1 and rows["items"][0]["transaction_id"] == key
        assert len(client.get("/api/v1/analytics/transactions.csv", params=filters).text.splitlines()) == 2
        stats = client.get("/api/v1/analytics/overview").json()
        assert stats["total"] == 2 and sum(stats["histogram"]) == 1
        assert sum(day["blocked"] for day in stats["days"]) == 1
        assert sum(day["count"] for day in stats["days"]) == stats["total"]
        experiment = client.get("/api/v1/analytics/sandbox-experiment").json()
        scores = {case["id"]: case["score"] for case in experiment["cases"]}
        assert len(scores) == 48 and abs(scores[3482910] - result["fraud_probability"]) < 1e-10
        assert experiment["importance"][0]["mean_abs_shap"] > 0
