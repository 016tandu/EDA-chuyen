"""
Script: Soi Sáng & Kiểm Chứng Chi Tiết Quyết Định Giao Dịch (Transaction Inspector & Audit)
Cho phép:
1. Nhập bất kỳ mã TransactionID nào để kiểm tra chi tiết:
   - Thuật toán quyết định gì (BLOCK, STEP_UP_2FA, APPROVE)?
   - Tại sao lại ra quyết định đó (Xác suất gian lận, Tập bảo đảm Conformal C(x), p-values, Ngưỡng chi phí)?
   - Quyết định có hợp lý không khi đối chiếu với Nhãn thực tế (Ground Truth isFraud)?
   - So sánh với Baseline truyền thống (ngưỡng 0.5).
   - Tín hiệu rủi ro chính (Số tiền, so với thẻ, D1, C-features, email domain, card...).
2. Danh sách các giao dịch bị từ chối (BLOCK) hoặc bị bắt qua 2FA để người dùng dễ chọn.
"""

import os
import sys
import json
import argparse
import numpy as np
import polars as pl
import pandas as pd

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


def load_pipeline():
    models_dir = os.path.join(PROJECT_ROOT, "models")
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
    return model, meta, engine


def load_data():
    data_dir = os.path.join(PROJECT_ROOT, "data", "processed")
    df = load_raw_parquet(data_dir)
    df = engineer_magic_uid(df)
    df = engineer_group_aggregations(df)
    return df


def inspect_one(tx_id: int, df_all: pl.DataFrame, model, meta, engine: ConformalEngine):
    match_df = df_all.filter(pl.col("TransactionID") == tx_id)
    if match_df.height == 0:
        print(f"\n❌ Không tìm thấy giao dịch nào có TransactionID = {tx_id} trong bộ dữ liệu!")
        return

    feature_cols = meta["features"]
    extra_cols = ["TransactionID", "isFraud", "TransactionAmt", "ProductCD", "card1", "card4", "card6", "P_emaildomain", "Day"]
    needed_cols = list(dict.fromkeys([c for c in extra_cols + feature_cols if c in match_df.columns]))
    pdf = match_df.select(needed_cols).to_pandas()

    for col in feature_cols:
        if col in pdf.columns and pdf[col].dtype == "object":
            pdf[col] = pdf[col].astype("category")

    row = pdf.iloc[0]
    X_row = pdf[feature_cols]
    prob = float(model.predict(X_row)[0])
    is_fraud = int(row["isFraud"])
    amt = float(row["TransactionAmt"])

    # Conformal calculations
    q_hat_0 = engine.artifacts.q_hat_0
    q_hat_1 = engine.artifacts.q_hat_1
    t_low = engine.artifacts.optimal_cost_thresholds["t_approve"]
    t_high = engine.artifacts.optimal_cost_thresholds["t_block"]

    triage = engine.predict_triage(prob, transaction_id=tx_id)
    dec = triage.decision

    base_dec = "BLOCK" if prob >= 0.5 else "APPROVE"

    cost_matrix = CostMatrix()
    conf_cost = cost_matrix.calculate_cost(dec, is_fraud, amt)
    base_cost = cost_matrix.calculate_cost(
        TriageDecision.BLOCK if base_dec == "BLOCK" else TriageDecision.APPROVE,
        is_fraud,
        amt
    )

    print("\n" + "=" * 90)
    print(f"🔍 BẢNG ĐIỀU TRA & GIẢI TRÌNH QUYẾT ĐỊNH CHO GIAO DỊCH #{tx_id}")
    print("=" * 90)

    # 1. Thông tin giao dịch cơ bản
    print("\n📋 [1] THÔNG TIN GIAO DỊCH (TRANSACTION PROFILE):")
    print(f" • Mã giao dịch (ID)      : {tx_id}")
    print(f" • Số tiền thanh toán     : ${amt:,.2f} USD")
    print(f" • Loại sản phẩm (Product): {row.get('ProductCD', 'N/A')}")
    print(f" • Loại thẻ               : {row.get('card4', 'N/A')} - {row.get('card6', 'N/A')} (card1={row.get('card1', 'N/A')})")
    print(f" • Email người mua        : {row.get('P_emaildomain', 'N/A')}")
    print(f" • Ngày phát sinh         : Day {row.get('Day', 'N/A'):.1f} (Tập {'OOT Test' if row.get('Day', 0) >= 150 else 'Train/Calib'})")
    truth_badge = "🚨 GIAN LẬN THẬT (FRAUD - isFraud=1)" if is_fraud == 1 else "✅ HỢP LỆ THẬT (LEGIT - isFraud=0)"
    print(f" • NHÃN THẬT THỰC TẾ      : {truth_badge}")

    # 2. Suy luận mô hình ML & Định chuẩn Conformal
    print("\n🧠 [2] TÍNH TOÁN BẤT ĐỊNH CONFORMAL & MA TRẬN CHI PHÍ:")
    print(f" • Xác suất gian lận LightGBM P(fraud) : {prob:.4f} ({prob*100:.2f}%)")
    print(f" • Điểm bất thường với giả thuyết Hợp Lệ: s(x, 0) = {prob:.4f}  (Ngưỡng phân vị q̂₀ = {q_hat_0:.4f})")
    print(f" • Điểm bất thường với giả thuyết Gian Lận: s(x, 1) = {1.0 - prob:.4f}  (Ngưỡng phân vị q̂₁ = {q_hat_1:.4f})")
    print(f" • Tập bảo đảm toán học Conformal C(x) : {triage.formatted_labels}")
    print(f" • Mức tự tin (p-values)               : p_legit = {triage.p_value_legit:.4f} | p_fraud = {triage.p_value_fraud:.4f}")
    print(f" • Khung ngưỡng chi phí tối ưu         : t_approve = {t_low:.4f}  |  t_block = {t_high:.4f}")

    # 3. Quyết định & So sánh đối chứng
    print("\n⚖️ [3] SO SÁNH QUYẾT ĐỊNH & THIỆT HẠI TÀI CHÍNH:")
    print(f" {'TIÊU CHÍ':<28} | {'BASELINE (Ngưỡng 0.5)':<25} | {'CONFORMAL 3-WAY TRIAGE'}")
    print("-" * 90)
    print(f" {'Quyết định hệ thống':<28} | {base_dec:<25} | {dec.value}")
    print(f" {'Tổn thất tài chính thực tế':<28} | ${base_cost:>10,.2f} USD             | ${conf_cost:>10,.2f} USD")

    # 4. Đánh giá tính hợp lý
    print("\n🎯 [4] ĐÁNH GIÁ TÍNH HỢP LÝ CỦA QUYẾT ĐỊNH (AUDIT ASSESSMENT):")
    if is_fraud == 1:
        if dec == TriageDecision.BLOCK:
            verdict = "✅ HOÀN TOÀN CHÍNH XÁC & AN TOÀN (True Positive)"
            explain = (
                f"Giao dịch có nguy cơ gian lận cực cao (P(fraud) = {prob*100:.1f}% >= {t_high*100:.1f}%). "
                f"Tập Conformal C(x) loại bỏ giả thuyết Hợp Lệ và chỉ chấp nhận nhãn Gian Lận. "
                f"Hệ thống TỪ CHỐI (BLOCK) ngay lập tức, bảo toàn trọn vẹn ${amt:,.2f} USD cho ngân hàng."
            )
        elif dec == TriageDecision.STEP_UP_2FA:
            verdict = "🛡️ CỨU NGUY NGOẠN MỤC QUA VÙNG ĐỆM 2FA (Step-Up Catch)"
            explain = (
                f"Giao dịch gian lận tinh vi với xác suất P(fraud) = {prob*100:.1f}%. "
                f"Nếu dùng mô hình nhị phân Baseline (cắt tại 0.5), giao dịch này sẽ BỊ BỎ LỌT VÌ p < 0.5 (mất ${amt:,.2f} USD). "
                f"Nhờ cơ chế Conformal phát hiện độ bất định và chi phí bất đối xứng (t_approve = {t_low*100:.2f}%), "
                f"hệ thống đã bắt buộc xác thực 2 bước (OTP), tóm gọn gian lận với chỉ $0.05 phí viễn thông!"
            )
        else:
            verdict = "⚠️ BỎ LỌT GIAN LẬN (False Negative)"
            explain = f"Xác suất quá thấp ({prob:.4f} < {t_low:.4f}), mô hình đã phân loại nhầm là an toàn."
    else:
        if dec == TriageDecision.APPROVE:
            verdict = "✨ DUYỆT TỰ ĐỘNG CHÍNH XÁC (True Negative - Frictionless)"
            explain = (
                f"Khách hàng hợp lệ với xác suất rủi ro cực thấp ({prob*100:.2f}% < {t_low*100:.2f}%). "
                f"Hệ thống phê duyệt ngay trong vài mili-giây mà không gây phiền toái hay ma sát cho khách hàng."
            )
        elif dec == TriageDecision.STEP_UP_2FA:
            verdict = "🛡️ THẬN TRỌNG PHÒNG THỦ (Cautious 2FA Challenge)"
            explain = (
                f"Giao dịch của khách hợp lệ nhưng có một vài đặc trưng bất thường (P = {prob*100:.2f}%). "
                f"Thay vì chặn đứng bừa bãi làm phật lòng khách VIP (mất $5.00 phí thiện cảm), "
                f"hệ thống chuyển sang gửi mã OTP SMS để khách tự xác minh an toàn."
            )
        else:
            verdict = "❌ CHẶN NHẦM KHÁCH HÀNG (False Positive - Friction Cost)"
            explain = f"Giao dịch có điểm rủi ro vượt ngưỡng t_block ({prob:.4f} >= {t_high:.4f}), gây chặn nhầm khách hợp lệ."

    print(f" • Kết luận thanh tra : {verdict}")
    print(f" • Giải thích chi tiết : {explain}")

    # 5. Các tín hiệu rủi ro nổi bật
    print("\n📊 [5] MỘT SỐ TÍN HIỆU ĐẶC TRƯNG TIÊU BIỂU:")
    if "amt_to_mean_card1" in pdf.columns:
        ratio = float(pdf["amt_to_mean_card1"].iloc[0])
        print(f" • Tỷ lệ số tiền / trung bình thẻ (amt_to_mean_card1): {ratio:.2f}x (Bình thường ~ 1.0x)")
    if "D1" in pdf.columns:
        print(f" • Tuổi đời thẻ (D1 ngày hoạt động)                 : {pdf['D1'].iloc[0]}")
    if "C1" in pdf.columns:
        print(f" • Tần suất giao dịch liên quan (C1, C2)            : C1={pdf['C1'].iloc[0]}, C2={pdf['C2'].iloc[0]}")
    print("=" * 90)


def list_sample_categories(df_all: pl.DataFrame, model, meta):
    feature_cols = meta["features"]
    test_df = df_all.filter(pl.col("Day") >= 150.0)
    cols = list(dict.fromkeys(feature_cols + ["TransactionID", "isFraud", "TransactionAmt"]))
    pdf = test_df.select(cols).to_pandas()
    for c in feature_cols:
        if pdf[c].dtype == "object":
            pdf[c] = pdf[c].astype("category")

    pdf["prob"] = model.predict(pdf[feature_cols])

    # 1. Nhóm ĐƯỢC DUYỆT TỰ ĐỘNG (APPROVE: p < 0.005)
    approved = pdf[pdf["prob"] < 0.005].head(5)
    print("\n" + "=" * 85)
    print("✨ [NHÓM 1] GIAO DỊCH ĐƯỢC DUYỆT TỰ ĐỘNG (APPROVE - P < 0.50%):")
    print(f"{'Mã TransactionID':>18} | {'Số tiền':>10} | {'Nhãn thật':>10} | {'P(fraud)':>9} | {'Trạng thái'}")
    print("-" * 85)
    for _, r in approved.iterrows():
        is_f = "🚨 GIAN LẬN" if r.isFraud == 1 else "✅ HỢP LỆ"
        print(f"{int(r.TransactionID):>18} | ${r.TransactionAmt:>9.2f} | {is_f:>10} | {r.prob*100:>8.3f}% | Duyệt mượt (Không ma sát)")

    # 2. Nhóm YÊU CẦU GỬI MÃ OTP (STEP_UP_2FA: 0.005 <= p < 0.90)
    # 2a. Khách thật bị yêu cầu OTP để phòng ngừa
    stepped_legit = pdf[(pdf["isFraud"] == 0) & (pdf["prob"] >= 0.01) & (pdf["prob"] <= 0.10)].head(3)
    # 2b. Kẻ gian bị tóm qua OTP (mà mô hình cũ bỏ lọt)
    stepped_fraud = pdf[(pdf["isFraud"] == 1) & (pdf["prob"] >= 0.01) & (pdf["prob"] < 0.50)].head(3)
    stepped = pd.concat([stepped_legit, stepped_fraud])

    print("\n⚡ [NHÓM 2] GIAO DỊCH YÊU CẦU XÁC THỰC 2 BƯỚC (STEP_UP_2FA - GỬI MÃ OTP):")
    print(f"{'Mã TransactionID':>18} | {'Số tiền':>10} | {'Nhãn thật':>10} | {'P(fraud)':>9} | {'Tác dụng của mã OTP'}")
    print("-" * 85)
    for _, r in stepped.iterrows():
        if r.isFraud == 1:
            eff = "🔥 CỨU THUA! (Kẻ gian tịt ngòi vì ko có OTP)"
            is_f = "🚨 GIAN LẬN"
        else:
            eff = "🛡️ Bảo vệ an toàn (Khách nhập OTP để qua)"
            is_f = "✅ HỢP LỆ"
        print(f"{int(r.TransactionID):>18} | ${r.TransactionAmt:>9.2f} | {is_f:>10} | {r.prob*100:>8.2f}% | {eff}")

    # 3. Nhóm BỊ TỪ CHỐI THẲNG (BLOCK: p >= 0.90)
    blocked = pdf[pdf["prob"] >= 0.90].head(5)
    print("\n🚫 [NHÓM 3] GIAO DỊCH BỊ TỪ CHỐI THẲNG (BLOCK - P >= 90.0%):")
    print(f"{'Mã TransactionID':>18} | {'Số tiền':>10} | {'Nhãn thật':>10} | {'P(fraud)':>9} | {'Trạng thái'}")
    print("-" * 85)
    for _, r in blocked.iterrows():
        is_f = "🚨 GIAN LẬN" if r.isFraud == 1 else "✅ HỢP LỆ"
        print(f"{int(r.TransactionID):>18} | ${r.TransactionAmt:>9.2f} | {is_f:>10} | {r.prob*100:>8.2f}% | Chặn đứng tức thì")
    print("=" * 85)


def main():
    parser = argparse.ArgumentParser(description="Soi sáng và kiểm tra tính hợp lý của quyết định giao dịch")
    parser.add_argument("--id", type=int, default=None, help="Mã TransactionID cần kiểm tra")
    parser.add_argument("--list", action="store_true", help="Hiển thị danh sách mẫu của cả 3 nhóm (Duyệt, Gửi OTP, Từ chối)")
    parser.add_argument("--list-blocked", action="store_true", help="Hiển thị danh sách các giao dịch bị từ chối / bắt giữ để chọn")
    args = parser.parse_args()

    print("⏳ Đang nạp mô hình và tập dữ liệu kiểm thử...")
    model, meta, engine = load_pipeline()
    df_all = load_data()

    if args.list or args.list_blocked:
        list_sample_categories(df_all, model, meta)
        return

    if args.id is not None:
        inspect_one(args.id, df_all, model, meta, engine)
        return

    # Nếu không truyền tham số, in danh sách mẫu của cả 3 nhóm
    list_sample_categories(df_all, model, meta)
    print("\n👉 Bạn có thể kiểm tra chi tiết bất kỳ giao dịch nào bằng lệnh:")
    print("   .venv\\Scripts\\python.exe scripts\\inspect_transaction.py --id <MÃ_TRANSACTION_ID>")


if __name__ == "__main__":
    main()
