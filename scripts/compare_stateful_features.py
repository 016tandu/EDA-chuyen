"""Compare the SQLite prototype with causal IEEE-CIS feature generation.

The card mapping here is an artificial one-to-one replay adapter. It tests
mechanics, not whether a real card is equivalent to an IEEE-CIS Card_ID.
"""

import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from scripts.run_stateful_poc import STUDENT_FEATURES
from src.adapter.stateful_store import StatefulStore
from src.usecase.causal_features import add_causal_features
from src.usecase.feature_engineering import engineer_magic_uid, load_raw_parquet


def equal_value(left, right):
    left_missing, right_missing = pd.isna(left), pd.isna(right)
    if left_missing or right_missing:
        return bool(left_missing and right_missing)
    if isinstance(left, (int, float, np.number)) and isinstance(right, (int, float, np.number)):
        return math.isclose(float(left), float(right), rel_tol=1e-6, abs_tol=1e-6)
    return left == right


def main():
    print("Đang chuẩn bị mẫu phát lại...", flush=True)
    full = engineer_magic_uid(load_raw_parquet(str(ROOT / "data" / "processed")))
    # Both paths see the same eligible prefix; previous excluded records are
    # intentionally omitted so the comparison is about implementation parity.
    sample = (
        full.filter(
            (pl.col("Day") >= 150)
            & pl.col("Card_ID").is_not_null()
            & pl.col("card4").is_in(["visa", "mastercard", "discover", "american express"])
            & pl.col("card6").is_in(["credit", "debit"])
            & pl.col("P_emaildomain").is_not_null()
        )
        .sort(["TransactionDT", "TransactionID"])
        .head(1000)
        .select("TransactionID", "TransactionDT", "TransactionAmt", "Day",
                "card1", "card4", "card6", "P_emaildomain", "Card_ID", "Client_UID",
                "hour_of_day", "day_of_week")
    )
    del full
    if len(sample) != 1000:
        raise ValueError("Không đủ 1.000 giao dịch phù hợp để so sánh.")
    offline = add_causal_features(sample).to_pandas()
    model_path = ROOT / "models" / "poc_student_labels.txt"
    counts = {name: {"match": 0, "mismatch": 0, "both_missing": 0,
                     "offline_only": 0, "online_only": 0} for name in STUDENT_FEATURES}
    groups = {}
    score_differences = []
    first_mismatch = None
    synthetic_sequence = []
    with tempfile.TemporaryDirectory(prefix="student_parity_") as directory:
        store = StatefulStore(Path(directory) / "replay.sqlite3", model_path)
        for index, source in offline.iterrows():
            card_id = source["Card_ID"]
            if card_id not in groups:
                groups[card_id] = str(1000000000000000 + len(groups))
            domain = str(source["P_emaildomain"])
            result = store.evaluate(
                str(int(source["TransactionID"])), float(source["TransactionAmt"]),
                groups[card_id], source["card4"], source["card6"], "test@" + domain,
            )
            online = result["snapshot"]["model_features"]
            for feature in STUDENT_FEATURES:
                left, right = source[feature], online[feature]
                stats = counts[feature]
                if pd.isna(left) and right is None:
                    stats["both_missing"] += 1
                elif equal_value(left, right):
                    stats["match"] += 1
                else:
                    stats["mismatch"] += 1
                    if right is None:
                        stats["offline_only"] += 1
                    elif pd.isna(left):
                        stats["online_only"] += 1
                    if first_mismatch is None:
                        first_mismatch = {"transaction_id": int(source["TransactionID"]), "feature": feature}

            model_row = pd.DataFrame([source[STUDENT_FEATURES].to_dict()], columns=STUDENT_FEATURES)
            for name in ("card4", "card6", "P_emaildomain"):
                model_row[name] = model_row[name].astype("category")
            for name in set(STUDENT_FEATURES) - {"card4", "card6", "P_emaildomain"}:
                model_row[name] = pd.to_numeric(model_row[name])
            offline_score = float(store.model.predict(model_row, num_threads=1)[0])
            score_differences.append(abs(offline_score - result["score"]))
            if (index + 1) % 250 == 0:
                print(f"Đã đối chiếu {index + 1}/1000 giao dịch...", flush=True)
        # Identical inputs except for accumulated prior history. This card is
        # distinct from the one-to-one Card_ID adapters used above.
        for index in range(6):
            result = store.evaluate(
                f"synthetic-history-{index}", 50.0, "9999999999999999",
                "visa", "credit", "demo@gmail.com",
            )
            synthetic_sequence.append({
                "prior_count": result["snapshot"]["prior_transaction_count"],
                "prior_mean_amount": result["snapshot"]["prior_mean_amount"],
                "score": result["score"],
            })

    report = {
        "sample_count": len(offline),
        "distinct_artificial_cards": len(groups),
        "source_window": "Day >= 150, tập đã xem trong PoC trước",
        "selection": "1.000 giao dịch đủ card4, card6, P_emaildomain và Card_ID, theo thứ tự thời gian; tính lại lịch sử chỉ trên mẫu được chọn.",
        "method": "Gán mỗi Card_ID một số thẻ giả lập khác nhau, phát lại tuần tự qua SQLite. Không chứng minh Card_ID tương đương thẻ thật.",
        "features": counts,
        "first_mismatch": first_mismatch,
        "score_difference": {
            "mean_absolute": float(np.mean(score_differences)),
            "median_absolute": float(np.median(score_differences)),
            "max_absolute": float(np.max(score_differences)),
            "count_above_0_01": int(np.sum(np.array(score_differences) > 0.01)),
        },
        "synthetic_sequence": synthetic_sequence,
        "limitations": [
            "Mẫu được lọc và cắt đầu, lịch sử trước mẫu không được đưa vào cả hai luồng.",
            "Hai giao dịch cùng TransactionDT được offline xem là đồng thời, SQLite phát lại tuần tự.",
            "Card_ID được ánh xạ giả lập một-một; không xác minh được ngữ nghĩa thẻ IEEE-CIS.",
            "Điểm offline và online cùng dùng Student; khoảng cách điểm không phải độ chính xác hay kết quả test độc lập.",
            "Không mô phỏng thời điểm thật, thiết bị, địa chỉ IP hoặc giao dịch có nhãn mới.",
        ],
    }
    path = ROOT / "reports" / "stateful_feature_parity.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
