"""Time-ordered teacher/student experiment. Does not replace deployed models."""

import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score, brier_score_loss, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from src.adapter.model_repository import ModelRepository
from src.usecase.causal_features import add_causal_features
from src.usecase.feature_engineering import engineer_magic_uid, load_raw_parquet


STUDENT_FEATURES = [
    "TransactionAmt", "log_TransactionAmt", "card4", "card6", "P_emaildomain",
    "hour_of_day", "day_of_week", "card_freq", "card1_amt_mean",
    "card1_amt_std", "amt_to_mean_card1", "amt_to_std_card1",
]


def main():
    print("Đang xây dựng đặc trưng theo thời gian...", flush=True)
    df = add_causal_features(engineer_magic_uid(load_raw_parquet(str(ROOT / "data/processed"))))
    _, metadata = ModelRepository(base_dir=str(ROOT / "models")).load_model("baseline_lightgbm")
    teacher_cols = metadata["features"]
    cats = metadata["metadata"]["categorical_features"]
    # Timestamp ordering and disjoint windows make the teacher's student-training
    # scores out-of-time. Days 120-135 tune the students; days >=150 are untouched.
    pdf = df.select(["TransactionID", "Day", "isFraud", *teacher_cols]).to_pandas()
    teacher_train = pdf.Day < 75
    teacher_tune = (pdf.Day >= 75) & (pdf.Day < 90)
    teacher_full = pdf.Day < 90
    student_train = (pdf.Day >= 90) & (pdf.Day < 120)
    student_tune = (pdf.Day >= 120) & (pdf.Day < 135)
    test = pdf.Day >= 150
    labels = pdf["isFraud"].to_numpy()
    student_pdf = pdf[STUDENT_FEATURES].copy()
    teacher_selection_pdf = pdf[teacher_cols].copy()
    for name in cats:
        categories = pdf.loc[teacher_full, name].dropna().unique().tolist()
        selection_categories = pdf.loc[teacher_train, name].dropna().unique().tolist()
        teacher_selection_pdf[name] = teacher_selection_pdf[name].astype(
            pd.CategoricalDtype(categories=selection_categories)
        )
        pdf[name] = pdf[name].astype(
            pd.CategoricalDtype(categories=categories)
        )
        if name in STUDENT_FEATURES:
            student_categories = student_pdf.loc[student_train, name].dropna().unique().tolist()
            student_pdf[name] = student_pdf[name].astype(
                pd.CategoricalDtype(categories=student_categories)
            )
    params = {
        "objective": "binary", "metric": "auc", "learning_rate": 0.05,
        "num_leaves": 63, "feature_fraction": 0.8, "bagging_fraction": 0.8,
        "bagging_freq": 1, "verbosity": -1, "num_threads": 4, "seed": 42,
    }
    print("Đang huấn luyện Teacher chỉ với dữ liệu trước ngày 90...", flush=True)
    teacher_selection = lgb.train(
        params,
        lgb.Dataset(teacher_selection_pdf.loc[teacher_train, teacher_cols], label=labels[teacher_train]),
        num_boost_round=400,
        valid_sets=[lgb.Dataset(teacher_selection_pdf.loc[teacher_tune, teacher_cols], label=labels[teacher_tune])],
        callbacks=[lgb.early_stopping(30, verbose=False)],
    )
    teacher = lgb.train(
        params, lgb.Dataset(pdf.loc[teacher_full, teacher_cols], label=labels[teacher_full]),
        num_boost_round=teacher_selection.best_iteration,
    )
    del teacher_selection_pdf
    teacher_soft = teacher.predict(pdf.loc[student_train, teacher_cols], num_threads=4)
    student_labels = labels[student_train].astype(float)
    student_params = {**params, "objective": "cross_entropy", "metric": "binary_logloss"}
    results = {}
    models = {}
    for name, targets in [
        ("student_labels", student_labels),
        ("student_distilled", 0.5 * student_labels + 0.5 * teacher_soft),
    ]:
        print(f"Đang huấn luyện {name}...", flush=True)
        model = lgb.train(
            student_params,
            lgb.Dataset(student_pdf.loc[student_train, STUDENT_FEATURES], label=targets),
            num_boost_round=400,
            valid_sets=[lgb.Dataset(student_pdf.loc[student_tune, STUDENT_FEATURES], label=labels[student_tune])],
            callbacks=[lgb.early_stopping(30, verbose=False)],
        )
        models[name] = model
    models["teacher"] = teacher
    for name, model in models.items():
        features = teacher_cols if name == "teacher" else STUDENT_FEATURES
        data = pdf if name == "teacher" else student_pdf
        p = model.predict(data.loc[test, features], num_threads=4)
        y = labels[test]
        results[name] = {
            "roc_auc": float(roc_auc_score(y, p)),
            "average_precision": float(average_precision_score(y, p)),
            "brier_score": float(brier_score_loss(y, p)),
            "threshold": 0.5,
            "precision_at_0_5": float(precision_score(y, p >= 0.5, zero_division=0)),
            "recall_at_0_5": float(recall_score(y, p >= 0.5, zero_division=0)),
            "f1_at_0_5": float(f1_score(y, p >= 0.5, zero_division=0)),
            "confusion_matrix_at_0_5": confusion_matrix(y, p >= 0.5).tolist(),
            "rounds": model.current_iteration(),
        }
        model.save_model(str(ROOT / "models" / f"poc_{name}.txt"))
    summary = {
        "description": "PoC, chưa triển khai. Nhãn distillation là 0.5*y + 0.5*teacher_score.",
        "windows": {"teacher_train": "Day < 90", "teacher_tuning": "75 <= Day < 90",
                    "student_train": "90 <= Day < 120", "student_tuning": "120 <= Day < 135",
                    "test": "Day >= 150"},
        "counts": {name: int(mask.sum()) for name, mask in [
            ("teacher_train", teacher_full), ("student_train", student_train),
            ("student_tuning", student_tune), ("test", test)]},
        "student_features": STUDENT_FEATURES,
        "teacher_feature_count": len(teacher_cols),
        "models": results,
        "caveats": [
            "Các định danh Card_ID và card1 là proxy ẩn danh, chưa chứng minh tương thích dữ liệu thanh toán thật.",
            "Không kiểm chứng được ý nghĩa và tính sẵn có đúng thời điểm của mọi đặc trưng IEEE-CIS của Teacher.",
            "Thí nghiệm chưa xác thực offline-online và chưa đánh giá phân phối Digital Twin.",
        ],
    }
    target = ROOT / "reports" / "stateful_poc_metrics.json"
    target.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
