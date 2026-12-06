"""
Test Suite: Stage 4 Web Dashboard & Telemetry Verification
Kiểm thử tự động các thành phần giao diện, telemetry stats và luồng 2FA verification.
"""

import pytest
import subprocess
import shutil
import math
from pathlib import Path
from fastapi.testclient import TestClient
from src.entrypoint.api.app import app

DEMO_SHIPPING = {"recipient": "Nguyễn Minh Anh", "address": "12 Đường Mẫu"}

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_dashboard_html_serving(client: TestClient):
    """AC-1 & AC-3: Kiểm tra giao diện HTML được phục vụ tại / và /dashboard."""
    home = client.get("/")
    assert home.status_code == 200 and 'id="overview"' in home.text and 'href="/dashboard"' in home.text
    for path in ["/dashboard"]:
        res = client.get(path)
        assert res.status_code == 200
        assert "text/html" in res.headers["content-type"]
        html = res.text
        assert "Payment Shield" in html
        assert 'id="checkout"' in html
        assert 'id="new-transaction" href="/checkout"' in html
        assert 'id="card-details"' in html
        assert 'id="audit"' in html
        assert 'id="otp-dialog"' in html
        assert 'id="bars"' in html
        assert 'id="layer-bars"' in html
        assert 'name="features"' not in html
        assert 'name="card_number"' in html
        assert 'name="address"' in html
        assert 'name="transaction_id"' not in html
        assert "transaction.js?v=7" in html
        assert 'id="transaction-explanation"' in html
        assert res.headers["cache-control"] == "no-store"


def test_dashboard_payload_works_without_features_textarea():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required to check dashboard JavaScript")
    script = Path("src/entrypoint/static/transaction.js").read_text(encoding="utf-8")
    script += """
const number = value => ({valueAsNumber: value});
const string = value => ({value});
const fields = {
  transaction_amt:number(50), card_number:string("4242 4242 4242 4242"),
  email:string("demo@example.com"), address:string("123 Đường Mẫu"),
  card_network:string("visa"), card_type:string("credit"),
  client_ip:string(""), device_info:string("")
};
const payload = transactionPayload({elements:fields});
if (payload.transaction_amt !== 50 || payload.card_number !== "4242424242424242" ||
    payload.client_ip !== null || "transaction_id" in payload) process.exit(1);
"""
    subprocess.run([node, "-"], input=script, text=True, encoding="utf-8", check=True)


def test_dashboard_simulation_automatic_id_replay_and_card_velocity(client: TestClient):
    client.post("/api/v1/cache/clear")
    payload = {
        "transaction_amt": 50, "card_number": "4242424242424242",
        "email": "demo@gmail.com", "address": "123 Đường Mẫu",
        "card_network": "visa", "card_type": "credit", "client_ip": "192.0.2.10",
    }
    first = client.post("/api/v1/simulation/triage", json=payload)
    assert first.status_code == 200, first.text
    first_data = first.json()
    assert first_data["transaction_id"] > 0
    assert first_data["explanation_inputs"]["amount_usd"] == 50
    record = client.get(f"/api/v1/demo/transactions/{first_data['transaction_id']}").json()
    assert record["origin"] == "dashboard_simulation"
    assert record["explanation_inputs"] == first_data["explanation_inputs"]
    assert "4242424242424242" not in str(record)
    assert "123 Đường Mẫu" not in str(record)
    replay = client.post("/api/v1/simulation/triage", json={
        **payload, "transaction_id": first_data["transaction_id"],
    })
    assert replay.status_code == 200
    assert replay.json()["cache_hit"] is True
    assert replay.json()["fraud_probability"] == first_data["fraud_probability"]
    second = client.post("/api/v1/simulation/triage", json=payload)
    assert second.status_code == 200
    assert second.json()["transaction_id"] != first_data["transaction_id"]
    assert second.json()["fraud_probability"] == first_data["fraud_probability"]
    for _ in range(2):
        assert client.post("/api/v1/simulation/triage", json=payload).status_code == 200
    blocked = client.post("/api/v1/simulation/triage", json=payload)
    assert blocked.status_code == 403
    assert blocked.json()["error_code"] == "RULE_VELOCITY_EXCEEDED"
    assert blocked.json()["transaction_id"] > 0
    blocked_detail = client.get(f"/api/v1/demo/transactions/{blocked.json()['transaction_id']}").json()
    assert blocked_detail["status"] == "RULE_BLOCK"
    assert blocked_detail["result"]["layer"] == "LAYER_2_RULE"
    other_card = client.post("/api/v1/simulation/triage", json={
        **payload, "card_number": "5555555555554444",
    })
    assert other_card.status_code == 200
    blacklisted = client.post("/api/v1/simulation/triage", json={
        **payload, "card_number": "5555555555554444", "client_ip": "192.168.1.99",
    })
    assert blacklisted.status_code == 403
    assert blacklisted.json()["error_code"] == "RULE_IP_BLACKLISTED"
    invalid = client.post("/api/v1/simulation/triage", json={**payload, "client_ip": "not-an-ip"})
    assert invalid.status_code == 422


def test_simulation_distinguishes_device_type_and_unknown_device_info(client: TestClient):
    from src.entrypoint.api.app import _init_triage_service
    from src.entrypoint.api.schemas import CheckoutRequest

    service = _init_triage_service()
    request = CheckoutRequest(
        transaction_id=1, transaction_amt=50, card1=12072, product_cd="W",
        device_type="mobile", device_info="Windows",
    )
    row = service._prepare_feature_row(request, service._build_card_id(request))
    assert row["DeviceType"].iloc[0] == "mobile"
    assert row["DeviceInfo"].iloc[0] == "Windows"
    assert "Windows" in service.category_values["DeviceInfo"]
    assert "window" not in service.category_values["DeviceInfo"]

    client.post("/api/v1/cache/clear")
    base = {
        "transaction_amt": 50, "card_number": "4242424242424242",
        "email": "demo@gmail.com", "address": "123 Example",
        "card_network": "visa", "card_type": "credit", "device_type": "desktop",
    }
    recognized = client.post("/api/v1/simulation/triage", json={**base, "device_info": "Windows"})
    assert recognized.status_code == 200
    assert recognized.json()["device_info_status"] == "recognized"
    unknown = client.post("/api/v1/simulation/triage", json={**base, "device_info": "window"})
    assert unknown.json()["device_info_status"] == "unseen"
    missing = client.post("/api/v1/simulation/triage", json=base)
    assert missing.json()["device_info_status"] == "not_provided"
    assert unknown.json()["fraud_probability"] == pytest.approx(missing.json()["fraud_probability"])
    assert unknown.json()["explanation_inputs"]["categories"]["DeviceInfo"]["status"] == "unseen"
    detail = unknown.json()["model_analysis"]
    assert len(detail["feature_effects"]) == 440
    trace = detail["tree_trace"]
    # The displayed splits must reach the actual leaf. Its value is also the
    # first tree's raw prediction, independently of the full ensemble score.
    node = service.model.dump_model(num_iteration=1)["tree_info"][0]["tree_structure"]
    for step in trace["steps"]:
        assert step["split"] == node["split_index"]
        assert step["feature"] == service.feature_cols[node["split_feature"]]
        node = node[step["branch"] + "_child"]
    assert node["leaf_index"] == trace["leaf_index"]
    assert node["leaf_value"] == trace["leaf_value"]
    model_input = CheckoutRequest(**{
        "transaction_id": 2, "transaction_amt": 50, "card1": 12072, "product_cd": "W",
        "card4": "visa", "card6": "credit", "p_emaildomain": "gmail.com",
        "device_type": "desktop", "device_info": "window",
    })
    actual_row = service._prepare_feature_row(model_input, service._build_card_id(model_input))
    assert trace["leaf_value"] == pytest.approx(service.model.predict(actual_row, num_iteration=1, raw_score=True)[0])
    assert trace["tree_count"] == service.model.num_trees()
    assert sum(item["effect"] for item in detail["feature_effects"]) == pytest.approx(detail["total_effect_log_odds"])
    reconstructed = 1 / (1 + math.exp(-detail["final_log_odds"]))
    assert reconstructed == pytest.approx(unknown.json()["fraud_probability"], abs=1e-10)
    device_effect = next(item for item in detail["feature_effects"] if item["feature"] == "DeviceInfo")
    assert device_effect["value"] == "window"
    assert device_effect["status"] == "unseen"
    stored = client.get(f"/api/v1/demo/transactions/{unknown.json()['transaction_id']}").json()
    assert stored["model_analysis"] == detail


def test_dashboard_simulation_otp_status_survives_cache_replay(client: TestClient):
    client.post("/api/v1/cache/clear")
    payload = {
        "transaction_amt": 50, "card_number": "4242424242424242",
        "email": "demo@gmail.com", "address": "123 Example",
        "card_network": "visa", "card_type": "credit", "device_type": "mobile",
        "device_info": "window",
    }
    result = client.post("/api/v1/simulation/triage", json=payload).json()
    assert result["decision"] == "STEP_UP_2FA"
    transaction_id = result["transaction_id"]
    verify = client.post(f"/api/v1/demo/transactions/{transaction_id}/verify", json={
        "transaction_id": transaction_id, "otp_code": "123456",
    })
    assert verify.json()["verified"]
    replay = client.post("/api/v1/simulation/triage", json={
        **payload, "transaction_id": transaction_id,
    })
    assert replay.json()["cache_hit"]
    assert replay.json()["payment_status"] == "AUTHORIZED"
    assert client.get(f"/api/v1/demo/transactions/{transaction_id}").json()["status"] == "AUTHORIZED"


def test_customer_checkout_is_linked_from_dashboard(client: TestClient):
    assert 'href="/checkout"' in client.get("/dashboard").text
    result = client.get("/checkout")
    assert result.status_code == 200
    assert "text/html" in result.headers["content-type"]
    assert 'id="payment"' in result.text
    assert 'id="otp-form"' in result.text
    assert 'href="/dashboard"' in result.text
    assert 'name="amount"' in result.text
    assert 'name="card"' in result.text
    assert 'name="card1"' not in result.text


def test_simulated_checkout_explains_actual_model_inputs_and_otp(client: TestClient):
    client.post("/api/v1/cache/clear")
    payload = {"transaction_amt": 200, "email": "demo@gmail.com",
               "card_number": "5555555555554444", "card_network": "mastercard", "expiry": "12/29", "cvv": "123"}
    response = client.post("/api/v1/demo/payments", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["decision"] == "STEP_UP_2FA"
    transaction_id = result["transaction_id"]
    detail = client.get(f"/api/v1/demo/transactions/{transaction_id}").json()
    assert float(detail["feature_values"]["TransactionAmt"]) == 200
    assert detail["feature_values"]["P_emaildomain"] == "gmail.com"
    assert detail["result"]["feature_contributions"]
    assert payload["card_number"] not in str(detail)
    assert "cvv" not in str(detail)
    assert detail["feature_values"]["card4"] == "mastercard"
    assert detail["source_transaction_id"] == 3482910
    assert detail["input_unchanged"] is False
    otp = {"transaction_id": transaction_id, "otp_code": "123456"}
    assert client.post(f"/api/v1/demo/transactions/{transaction_id}/verify", json=otp).json()["verified"]
    assert client.get(f"/api/v1/demo/transactions/{transaction_id}").json()["status"] == "AUTHORIZED"
    assert client.post(f"/api/v1/demo/transactions/{transaction_id}/verify", json=otp).status_code == 409
    client.post("/api/v1/cache/clear")
    payload.update(transaction_amt=50)
    second = client.post("/api/v1/demo/payments", json=payload)
    assert second.status_code == 200
    assert second.json()["fraud_probability"] != result["fraud_probability"]
    assert client.post("/api/v1/demo/payments", json={**payload, "profile": "high"}).status_code == 422


def test_checkout_evaluates_three_linked_test_records(client: TestClient):
    client.post("/api/v1/cache/clear")
    for number, amount, network, decision, source in [
        ("4242424242424242", 39, "visa", "APPROVE", 3482916),
        ("5555555555554444", 445, "mastercard", "STEP_UP_2FA", 3482910),
        ("5555555555552222", 47.22, "mastercard", "BLOCK", 3484630),
    ]:
        response = client.post("/api/v1/demo/payments", json={
            "transaction_amt": amount, "email": "demo@gmail.com", "card_number": number,
            "card_network": network, "expiry": "12/29", "cvv": "123",
        })
        assert response.status_code == 200, response.text
        assert response.json()["decision"] == decision
        detail = client.get(f"/api/v1/demo/transactions/{response.json()['transaction_id']}").json()
        assert detail["source_transaction_id"] == source
        assert float(detail["feature_values"]["TransactionAmt"]) == amount


def test_simulated_checkout_accepts_other_card_numbers(client: TestClient):
    client.post("/api/v1/cache/clear")
    payload = {"transaction_amt": 100, "email": "demo@gmail.com",
               "card_number": "5555555555554444", "card_network": "mastercard",
               "expiry": "12/29", "cvv": "123"}
    response = client.post("/api/v1/demo/payments", json=payload)
    assert response.status_code == 200
    detail = client.get(f"/api/v1/demo/transactions/{response.json()['transaction_id']}").json()
    assert detail["feature_values"]["card4"] == "mastercard"
    assert payload["card_number"] not in str(detail)
    payload["card_number"] = "123"
    assert client.post("/api/v1/demo/payments", json=payload).status_code == 422


def test_recent_transactions_include_rule_block_with_explanation(client: TestClient):
    client.post("/api/v1/cache/clear")
    payload = {"transaction_amt": 100, "email": "demo@gmail.com",
               "card_number": "5555555555554444", "card_network": "mastercard",
               "expiry": "12/29", "cvv": "123"}
    for _ in range(5):
        assert client.post("/api/v1/demo/payments", json=payload).status_code == 200
    blocked = client.post("/api/v1/demo/payments", json=payload)
    assert blocked.status_code == 403
    transaction_id = blocked.json()["transaction_id"]
    recent = client.get("/api/v1/demo/transactions").json()
    assert recent[0]["transaction_id"] == transaction_id
    assert recent[0]["decision"] == "RULE_BLOCK"
    detail = client.get(f"/api/v1/demo/transactions/{transaction_id}").json()
    assert detail["result"]["error_code"] == "RULE_VELOCITY_EXCEEDED"
    assert detail["feature_values"] == {}


def test_customer_checkout_submits_order_and_uses_model_decision(client: TestClient):
    client.post("/api/v1/cache/clear")
    client.post("/api/v1/telemetry/reset")
    transaction_ids = set()
    for card, expected in [
        ("demo-4242", "APPROVE"), ("demo-4444", "STEP_UP_2FA"), ("demo-1881", "BLOCK"),
    ]:
        order = client.post("/api/v1/checkout/demo-orders", json={
            "items": {"headphones": 1}, **DEMO_SHIPPING,
        })
        assert order.status_code == 201
        order_id = order.json()["order_id"]
        payment = {"order_id": order_id, "payment_method": card}
        result = client.post("/api/v1/checkout/demo-payment", json=payment)
        assert result.status_code == 200, result.text
        data = result.json()
        assert data["decision"] == expected
        assert data["layer_reached"] == "LAYER_4_CONFORMAL_ML"
        transaction_ids.add(data["transaction_id"])
        if expected == "STEP_UP_2FA":
            otp = {"transaction_id": data["transaction_id"], "otp_code": "123456"}
            assert client.post("/api/v1/checkout/demo-orders/other/verify", json=otp).status_code == 409
            verification = client.post(f"/api/v1/checkout/demo-orders/{order_id}/verify", json=otp)
            assert verification.json()["verified"] is True
        if expected != "BLOCK":
            assert client.post("/api/v1/checkout/demo-payment", json=payment).status_code == 409
    assert len(transaction_ids) == 3
    stats = client.get("/api/v1/telemetry/stats").json()
    assert stats["total_amount_usd"] == 600


def test_demo_order_total_uses_catalog_and_quantities(client: TestClient):
    client.post("/api/v1/cache/clear")
    client.post("/api/v1/telemetry/reset")
    for items in ({}, {"mouse": 0}, {"unknown": 1}, {"mouse": 1.5}):
        invalid = client.post("/api/v1/checkout/demo-orders", json={"items": items, **DEMO_SHIPPING})
        assert invalid.status_code == 422
    client.post("/api/v1/telemetry/reset")
    order = client.post("/api/v1/checkout/demo-orders", json={
        "items": {"keyboard": 2, "mouse": 1}, **DEMO_SHIPPING,
    })
    assert order.status_code == 201
    assert order.json()["total_cents"] == 19300
    paid = client.post("/api/v1/checkout/demo-payment", json={
        "order_id": order.json()["order_id"], "payment_method": "demo-4444",
    })
    assert paid.status_code == 200
    assert client.get("/api/v1/telemetry/stats").json()["total_amount_usd"] == 193


def test_verify_2fa_workflow(client: TestClient):
    """AC-4: Kiểm tra luồng xác thực OTP 2FA cho giao dịch nghi vấn."""
    # 1. Mã OTP hợp lệ
    res_valid = client.post("/api/v1/checkout/verify-2fa", json={
        "transaction_id": 999111,
        "otp_code": "123456"
    })
    assert res_valid.status_code == 200
    data_valid = res_valid.json()
    assert data_valid["verified"] is True
    assert data_valid["final_status"] == "AUTHORIZED"

    # 2. Mã OTP không hợp lệ
    res_invalid = client.post("/api/v1/checkout/verify-2fa", json={
        "transaction_id": 999111,
        "otp_code": "000"  # Ngắn hơn 4 ký tự -> Schema error hoặc 422
    })
    assert res_invalid.status_code == 422

    res_wrong = client.post("/api/v1/checkout/verify-2fa", json={
        "transaction_id": 999111,
        "otp_code": "99999"  # 5 ký tự hợp lệ về format nhưng không phải 6 số chuẩn
    })
    assert res_wrong.status_code == 200
    assert res_wrong.json()["verified"] is False
    assert res_wrong.json()["final_status"] == "REJECTED"


def test_telemetry_stats_and_accumulation(client: TestClient):
    """AC-2 & AC-5: Kiểm tra thu thập số liệu telemetry thời gian thực."""
    # Reset trước khi đo
    client.post("/api/v1/telemetry/reset")
    client.post("/api/v1/cache/clear")

    # 1. Gửi 1 giao dịch hợp lệ
    res1 = client.post("/api/v1/checkout/triage", json={
        "transaction_id": 5001,
        "transaction_amt": 55.0,
        "product_cd": "W",
        "card1": 13926,
        "card4": "discover",
        "card6": "credit"
    })
    assert res1.status_code == 200

    # 2. Gửi 1 giao dịch vi phạm schema (Layer 1 Fast-Fail)
    res2 = client.post("/api/v1/checkout/triage", json={
        "transaction_id": 5002,
        "transaction_amt": -10.0,  # Âm -> Fast-fail L1
        "product_cd": "W",
        "card1": 13926
    })
    assert res2.status_code == 422

    # 3. Gửi 1 giao dịch vi phạm thẻ blacklist (Layer 2 Fast-Fail)
    res3 = client.post("/api/v1/checkout/triage", json={
        "transaction_id": 5003,
        "transaction_amt": 800.0,
        "product_cd": "W",
        "card1": 9999,
        "card2": 999.0,
        "card3": 150.0,
        "card4": "visa",
        "card6": "credit",
        "addr1": 999.0
    })
    assert res3.status_code == 403

    # Kiểm tra telemetry
    stats_res = client.get("/api/v1/telemetry/stats")
    assert stats_res.status_code == 200
    stats = stats_res.json()

    assert stats["total_transactions"] >= 3
    assert stats["early_exit_count"] >= 2  # L1 + L2
    assert stats["early_exit_rate_pct"] > 0.0
    assert stats["layer_counts"]["LAYER_1_SCHEMA"] >= 1
    assert stats["layer_counts"]["LAYER_2_RULE"] >= 1
    assert len(stats["recent_audit_stream"]) >= 3


def test_manual_checkout_reaches_model_and_explains_all_three_decisions(client: TestClient):
    base = {
        "transaction_amt": 200, "card1": 12071, "card2": 560, "card3": 150,
        "card4": "visa", "card6": "credit", "addr1": 330, "addr2": 87,
        "product_cd": "S", "client_ip": "192.0.2.10", "explain": True,
    }
    low = {
        "D8": 932.0833, "V64": 1, "V80": 1, "V149": 0, "V289": 0,
        "V294": 0, "V313": 0, "id_01": -25, "id_06": -43, "id_13": 11,
        "id_33": "1920x1080", "DeviceInfo": "Trident/7.0", "hour_of_day": 2,
        "amt_to_mean_card1": 0.91686, "amt_to_std_card1": -0.03612,
    }
    high = {
        "V156": 4, "V187": 4, "V189": 4, "V198": 4, "V201": 4,
        "V243": 4, "V244": 4, "V258": 4, "V315": 0, "V323": 0,
        "V329": 0, "id_02": 181379, "id_31": "mobile safari 11.0", "id_33": "2208x1242",
    }
    checks = [("APPROVE", low), ("STEP_UP_2FA", {}), ("BLOCK", high)]
    for transaction_id, (expected, features) in enumerate(checks, start=76100):
        response = client.post(
            "/api/v1/checkout/triage",
            json={**base, "transaction_id": transaction_id, "extra_features": features},
        )
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["layer_reached"] == "LAYER_4_CONFORMAL_ML"
        assert result["decision"] == expected
        assert result["cache_hit"] is False
        assert result["decision_thresholds"] == {"t_approve": 0.005, "t_block": 0.9}
        assert result["feature_contributions"]
        if expected == "BLOCK":
            assert any(
                item["feature"] == "V258" and item["effect"] > 0
                for item in result["feature_contributions"]
            )


def test_invalid_model_feature_returns_validation_error(client: TestClient):
    response = client.post("/api/v1/checkout/triage", json={
        "transaction_id": 76200,
        "transaction_amt": 200,
        "product_cd": "S",
        "card1": 12072,
        "extra_features": {"V64": "invalid"},
    })
    assert response.status_code == 422
    assert "extra_features.V64" in response.json()["message"]
