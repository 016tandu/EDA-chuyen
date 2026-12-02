"""Exploratory student comparison on days 135–150, without deployment."""

import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from src.adapter.model_repository import ModelRepository
from src.usecase.causal_features import add_causal_features
from src.usecase.feature_engineering import engineer_magic_uid, load_raw_parquet
from scripts.run_stateful_poc import STUDENT_FEATURES


FEATURE_SETS = {
    "original": STUDENT_FEATURES,
    "without_card1_history": [
        name for name in STUDENT_FEATURES
        if name not in {"card1_amt_mean", "card1_amt_std", "amt_to_mean_card1", "amt_to_std_card1"}
    ],
    "observable_current_only": [
        "TransactionAmt", "log_TransactionAmt", "card4", "card6", "P_emaildomain",
    ],
}
WEIGHTS = (0.0, 0.25, 0.5, 0.75)
FIXED_THRESHOLDS = (0.01, 0.03, 0.05, 0.1, 0.2, 0.5)
REVIEW_CAPACITIES = (0.05, 0.1, 0.2)


def evaluate_threshold(y, scores, threshold):
    flagged = scores >= threshold
    fraud = y == 1
    legitimate = ~fraud
    return {
        "threshold": float(threshold),
        "flagged_total": int(flagged.sum()),
        "flagged_pct": float(flagged.mean() * 100),
        "fraud_flagged": int((flagged & fraud).sum()),
        "fraud_total": int(fraud.sum()),
        "fraud_flagged_pct": float((flagged & fraud).sum() / fraud.sum() * 100),
        "legitimate_flagged": int((flagged & legitimate).sum()),
        "legitimate_flagged_pct": float((flagged & legitimate).sum() / legitimate.sum() * 100),
    }


def main():
    print("Đang dựng feature theo thời gian...", flush=True)
    frame = add_causal_features(engineer_magic_uid(load_raw_parquet(str(ROOT / "data/processed"))))
    _, meta = ModelRepository(base_dir=str(ROOT / "models")).load_model("baseline_lightgbm")
    columns = meta["features"]
    df = frame.select(["Day", "isFraud", *columns]).filter(
        (frame["Day"] >= 90) & (frame["Day"] < 150)
    ).to_pandas()
    del frame
    train = df.Day < 120
    tune = (df.Day >= 120) & (df.Day < 135)
    selection = (df.Day >= 135) & (df.Day < 150)
    y = df.isFraud.to_numpy()
    student = df[STUDENT_FEATURES].copy()
    for col in meta["metadata"]["categorical_features"]:
        if col in STUDENT_FEATURES:
            values = student.loc[train, col].dropna().unique().tolist()
            student[col] = student[col].astype(pd.CategoricalDtype(categories=values))
        df[col] = df[col].astype("category")
    teacher_path = ROOT / "models" / "poc_teacher.txt"
    if not teacher_path.is_file():
        raise FileNotFoundError("Cần chạy scripts/run_stateful_poc.py để tạo Teacher PoC trước.")
    teacher = lgb.Booster(model_file=str(teacher_path))
    teacher_soft = teacher.predict(df.loc[train, columns], num_threads=4)
    labels = y[train].astype(float)
    params = {
        "objective": "cross_entropy", "metric": "binary_logloss", "learning_rate": 0.05,
        "num_leaves": 63, "feature_fraction": 0.8, "bagging_fraction": 0.8,
        "bagging_freq": 1, "verbosity": -1, "num_threads": 4, "seed": 42,
    }
    results = []
    for group, features in FEATURE_SETS.items():
        for weight in WEIGHTS:
            print(f"Đang huấn luyện {group}, trọng số Teacher {weight}...", flush=True)
            target = (1 - weight) * labels + weight * teacher_soft
            model = lgb.train(
                params, lgb.Dataset(student.loc[train, features], label=target),
                num_boost_round=400,
                valid_sets=[lgb.Dataset(student.loc[tune, features], label=y[tune])],
                callbacks=[lgb.early_stopping(30, verbose=False)],
            )
            scores = model.predict(student.loc[selection, features], num_threads=4)
            truth = y[selection]
            fixed = [evaluate_threshold(truth, scores, threshold) for threshold in FIXED_THRESHOLDS]
            capacities = []
            for capacity in REVIEW_CAPACITIES:
                threshold = float(np.quantile(scores, 1 - capacity))
                capacities.append({
                    "requested_review_capacity_pct": capacity * 100,
                    **evaluate_threshold(truth, scores, threshold),
                })
            results.append({
                "feature_set": group, "teacher_weight": weight,
                "feature_count": len(features), "rounds": model.current_iteration(),
                "roc_auc": float(roc_auc_score(truth, scores)),
                "average_precision": float(average_precision_score(truth, scores)),
                "brier_score": float(brier_score_loss(truth, scores)),
                "fixed_thresholds": fixed, "review_capacities": capacities,
            })
    report = {
        "purpose": "Thăm dò và so sánh feature/trọng số, chưa lựa chọn mô hình triển khai.",
        "windows": {"teacher_training": "Day < 90", "student_training": "90 <= Day < 120",
                    "early_stopping": "120 <= Day < 135", "model_selection": "135 <= Day < 150",
                    "previously_examined_test": "Day >= 150, không dùng trong thí nghiệm này"},
        "counts": {name: int(mask.sum()) for name, mask in
                   [("student_training", train), ("early_stopping", tune), ("model_selection", selection)]},
        "selection_fraud": int((y[selection] == 1).sum()),
        "feature_sets": FEATURE_SETS,
        "distillation_teacher_weights": list(WEIGHTS),
        "method": "Một bộ điểm Teacher ngoài thời gian; target = (1-w)*label + w*teacher_score.",
        "results": results,
        "limitations": [
            "Khoảng 135–150 được dùng để so sánh nhiều cấu hình và ngưỡng, số liệu có thể lạc quan do chọn theo dữ liệu.",
            "Tập ngày >=150 đã được xem trong PoC trước, không được coi là test cuối chưa từng xem.",
            "Tỷ lệ kiểm tra là tỷ lệ giao dịch vượt một ngưỡng, không đồng nghĩa chính sách OTP hay chặn thực tế.",
            "Card_ID/card1 và ngày giờ tương đối chưa chứng minh tương thích online; Teacher có feature ẩn danh chưa kiểm chứng.",
            "Không hiệu chuẩn Conformal, không có đánh giá Digital Twin hoặc kiểm định offline–online.",
        ],
    }
    path = ROOT / "reports" / "stateful_student_tradeoffs.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Đã lưu", path, flush=True)


if __name__ == "__main__":
    main()
