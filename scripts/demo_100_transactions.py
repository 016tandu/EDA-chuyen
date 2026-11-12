"""
Demo: Lấy 100 giao dịch ngẫu nhiên từ OOT Test Set, chạy qua pipeline
Conformal 3-Way Triage, so sánh trực tiếp với Baseline (ngưỡng 0.5).
"""

import os, sys, json, joblib
import numpy as np
import polars as pl

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from src.adapter.model_repository import ModelRepository
from src.usecase.conformal_engine import ConformalEngine
from src.domain.conformal import ConformalCalibrationConfig, CalibrationArtifacts
from src.domain.cost_matrix import CostMatrix, TriageDecision
from src.usecase.feature_engineering import load_raw_parquet, engineer_magic_uid, engineer_group_aggregations

N_SAMPLES = 100

def main():
    print("=" * 95)
    print("🧪 DEMO: CHẠY THỬ 100 GIAO DỊCH QUA PIPELINE CONFORMAL 3-WAY TRIAGE")
    print("=" * 95)

    # ── 1. Load model & conformal artifacts ──
    models_dir = os.path.join(PROJECT_ROOT, "models")
    data_dir = os.path.join(PROJECT_ROOT, "data", "processed")

    repo = ModelRepository(base_dir=models_dir)
    model, meta = repo.load_model("baseline_lightgbm")

    conformal_art_path = os.path.join(models_dir, "conformal_artifacts.json")
    with open(conformal_art_path, "r", encoding="utf-8") as f:
        art_data = json.load(f)

    config = ConformalCalibrationConfig(**art_data["config"])
    engine = ConformalEngine(config=config)
    engine.artifacts = CalibrationArtifacts(
        q_hat_0=art_data["q_hat_0"],
        q_hat_1=art_data["q_hat_1"],
        config=config,
        optimal_cost_thresholds=art_data["optimal_cost_thresholds"],
        metadata=art_data.get("metadata", {}),
    )

    t_low = engine.artifacts.optimal_cost_thresholds["t_approve"]
    t_high = engine.artifacts.optimal_cost_thresholds["t_block"]
    print(f"\n📐 Conformal Thresholds: t_approve={t_low:.4f}  |  t_block={t_high:.4f}")
    print(f"   q̂₀ = {engine.artifacts.q_hat_0:.4f}   |   q̂₁ = {engine.artifacts.q_hat_1:.4f}")

    # ── 2. Load & engineer features, lấy OOT test set ──
    print("\n⏳ Đang nạp và xử lý đặc trưng dữ liệu...")
    df = load_raw_parquet(data_dir)
    df = engineer_magic_uid(df)
    df = engineer_group_aggregations(df)
    test_df = df.filter(pl.col("Day") >= 150.0)
    print(f"   Tổng giao dịch OOT test: {test_df.height:,}")

    feature_cols = meta["features"]
    cols_to_select = list(dict.fromkeys(feature_cols + ["TransactionID", "isFraud", "TransactionAmt"]))
    test_pdf = test_df.select(cols_to_select).to_pandas()

    for col in feature_cols:
        if test_pdf[col].dtype == "object":
            test_pdf[col] = test_pdf[col].astype("category")

    # ── 3. Random sample 100 giao dịch ──
    sample_idx = np.random.choice(len(test_pdf), size=min(N_SAMPLES, len(test_pdf)), replace=False)
    sample_pdf = test_pdf.iloc[sample_idx].copy()
    sample_pdf["pred_prob"] = model.predict(sample_pdf[feature_cols])

    print(f"\n🎲 Đã lấy ngẫu nhiên {len(sample_pdf)} giao dịch mới")
    n_fraud_sample = int(sample_pdf["isFraud"].sum())
    n_legit_sample = len(sample_pdf) - n_fraud_sample
    print(f"   Trong đó: {n_legit_sample} hợp lệ + {n_fraud_sample} gian lận")

    # ── 4. Chạy từng giao dịch qua cả Baseline & Conformal ──
    print(f"\n{'─' * 105}")
    print(f"{'#':>3} | {'Mã GD':>10} | {'Số tiền':>10} | {'Nhãn thật':>10} | {'P(fraud)':>9} | {'Baseline':>10} | {'Conformal':>17} | {'Kết luận'}")
    print(f"{'─' * 105}")

    # Counters
    base_approve = base_block = 0
    conf_approve = conf_step = conf_block = 0
    base_fn = base_fp = 0  # false neg, false pos
    conf_fn = conf_fp = 0
    base_loss = conf_loss = 0.0
    fraud_caught_conf = fraud_caught_base = 0

    cost_matrix = CostMatrix()

    for i, (_, row) in enumerate(sample_pdf.iterrows(), 1):
        tx_id = int(row["TransactionID"])
        amt = float(row["TransactionAmt"])
        is_fraud = int(row["isFraud"])
        prob = float(row["pred_prob"])

        # Baseline decision
        base_dec = "BLOCK" if prob >= 0.5 else "APPROVE"
        if base_dec == "APPROVE":
            base_approve += 1
            if is_fraud:
                base_fn += 1
                base_loss += amt  # mất tiền
        else:
            base_block += 1
            if not is_fraud:
                base_fp += 1
                base_loss += 5.0  # chặn nhầm
            else:
                fraud_caught_base += 1

        # Conformal decision
        triage = engine.predict_triage(prob, transaction_id=tx_id)
        dec = triage.decision

        if dec == TriageDecision.APPROVE:
            conf_approve += 1
            if is_fraud:
                conf_fn += 1
                conf_loss += amt
        elif dec == TriageDecision.STEP_UP_2FA:
            conf_step += 1
            if is_fraud:
                fraud_caught_conf += 1
                conf_loss += 0.05  # phí SMS
            else:
                conf_loss += 0.05
        else:  # BLOCK
            conf_block += 1
            if is_fraud:
                fraud_caught_conf += 1
            else:
                conf_fp += 1
                conf_loss += 5.0

        # Labels for display
        true_str = "FRAUD" if is_fraud else "LEGIT"
        conf_str = dec.value
        if dec == TriageDecision.STEP_UP_2FA:
            conf_str = "STEP_UP_2FA"

        # Outcome emoji
        if is_fraud:
            if dec in (TriageDecision.BLOCK, TriageDecision.STEP_UP_2FA):
                outcome = "✅ Chặn được"
            else:
                outcome = "❌ Bỏ lọt!"
        else:
            if dec == TriageDecision.APPROVE:
                outcome = "✅ Duyệt mượt"
            elif dec == TriageDecision.STEP_UP_2FA:
                outcome = "⚡ OTP thêm"
            else:
                outcome = "⚠️ Chặn nhầm"

        print(f"{i:>3} | {tx_id:>10} | ${amt:>9.2f} | {true_str:>10} | {prob:>8.4f}  | {base_dec:>10} | {conf_str:>17} | {outcome}")

    print(f"{'─' * 105}")

    # ── 5. Tổng kết ──
    print(f"\n{'=' * 60}")
    print(f"📊 TỔNG KẾT TRÊN {len(sample_pdf)} GIAO DỊCH")
    print(f"{'=' * 60}")

    print(f"\n┌─ PHÂN BỐ QUYẾT ĐỊNH ──────────────────────────────────────┐")
    print(f"│                    Baseline (p≥0.5)    Conformal 3-Way    │")
    print(f"│  APPROVE           {base_approve:>5} ({base_approve/len(sample_pdf)*100:>5.1f}%)      {conf_approve:>5} ({conf_approve/len(sample_pdf)*100:>5.1f}%)     │")
    print(f"│  STEP_UP_2FA         N/A                {conf_step:>5} ({conf_step/len(sample_pdf)*100:>5.1f}%)     │")
    print(f"│  BLOCK             {base_block:>5} ({base_block/len(sample_pdf)*100:>5.1f}%)      {conf_block:>5} ({conf_block/len(sample_pdf)*100:>5.1f}%)     │")
    print(f"└──────────────────────────────────────────────────────────┘")

    print(f"\n┌─ HIỆU QUẢ PHÁT HIỆN GIAN LẬN ({n_fraud_sample} vụ) ────────────────┐")
    if n_fraud_sample > 0:
        base_caught = fraud_caught_base
        conf_caught = fraud_caught_conf
        print(f"│  Gian lận bị chặn:    Baseline {base_caught}/{n_fraud_sample} ({base_caught/n_fraud_sample*100:.1f}%)     │")
        print(f"│                       Conformal {conf_caught}/{n_fraud_sample} ({conf_caught/n_fraud_sample*100:.1f}%)    │")
        print(f"│  Gian lận bỏ lọt:     Baseline {base_fn} vụ  |  Conformal {conf_fn} vụ     │")
    else:
        print(f"│  (Mẫu này không có giao dịch gian lận nào)                │")
    print(f"└──────────────────────────────────────────────────────────┘")

    print(f"\n┌─ TỔN THẤT TÀI CHÍNH ─────────────────────────────────────┐")
    print(f"│  Baseline:   ${base_loss:>12,.2f} USD                         │")
    print(f"│  Conformal:  ${conf_loss:>12,.2f} USD                         │")
    if base_loss > 0:
        saving_pct = (1 - conf_loss / base_loss) * 100
        print(f"│  Tiết kiệm:  {saving_pct:>6.2f}%  (${base_loss - conf_loss:>10,.2f} USD)         │")
    print(f"└──────────────────────────────────────────────────────────┘")

    print(f"\n✅ Demo hoàn tất!")


if __name__ == "__main__":
    main()
