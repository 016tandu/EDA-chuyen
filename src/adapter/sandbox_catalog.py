"""Read the same versioned fixture CSV that operators can download."""
import csv
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def sandbox_catalog():
    meta = json.loads((ROOT / "models/baseline_lightgbm/metadata.json").read_text(encoding="utf8"))
    categories = set(meta["metadata"]["categorical_features"])
    records = {}
    with (ROOT / "src/entrypoint/static/sandbox-transactions.csv").open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            sid = int(row["source_id"])
            features = {col: (None if row[col] == "" else row[col] if col in categories else float(row[col]))
                        for col in meta["features"]}
            records[sid] = {"source_transaction_id": sid, "source_seconds": int(row["source_seconds"]) if row.get("source_seconds") else None, "card": row["sandbox_card"],
                            "label": int(row["original_label"]), "expected_decision": row["expected_decision"],
                            "features": features}
    return records
