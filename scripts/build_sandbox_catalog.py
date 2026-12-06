"""Rebuild 48 demo cases from labeled OOT rows; strata are model decisions."""
import csv
import json
from pathlib import Path
import random
import sys

import polars as pl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.entrypoint.api.app import DEMO_TEST_CARDS, _init_triage_service
from src.usecase.feature_engineering import engineer_group_aggregations, engineer_magic_uid


def main():
    rng = random.Random(20261202)
    service = _init_triage_service()
    data = ROOT / "data/processed"
    transactions = pl.scan_parquet(data / "train_transaction.parquet")
    keys = ["TransactionID","TransactionDT","TransactionAmt","card1","card2","card3","card4","card6","addr1","D1"]
    history = engineer_group_aggregations(engineer_magic_uid(transactions.select(keys).collect()))
    added = [c for c in history.columns if c in service.feature_cols and c not in keys]
    ids = transactions.filter((pl.col("TransactionDT") >= 150*86400) &
                              pl.col("card4").is_in(["visa","mastercard","discover","american express"]) &
                              pl.col("card6").is_in(["credit","debit"])).select("TransactionID","isFraud").collect()
    # Sample both labels to include enough high-scoring candidates. The label
    # never enters the model input or the selection of a policy action.
    sample = []
    for label in (0, 1):
        pool = sorted(ids.filter(pl.col("isFraud")==label)["TransactionID"].to_list())
        sample.extend(rng.sample(pool, 800))
    identity = pl.scan_parquet(data / "train_identity.parquet")
    candidates = (transactions.filter(pl.col("TransactionID").is_in(sample)).collect()
                  .join(identity.filter(pl.col("TransactionID").is_in(sample)).collect(),on="TransactionID",how="left")
                  .join(history.select("TransactionID",*added),on="TransactionID").sort("TransactionID"))
    frame = candidates.select(service.feature_cols).to_pandas()
    for col in service.categorical_features:
        frame[col] = frame[col].astype("category")
    scores = service.model.predict(frame)
    groups = {action:[] for action in ("APPROVE","STEP_UP_2FA","BLOCK")}
    rows = []

    source_seconds = dict(history.select("TransactionID", "TransactionDT").iter_rows())

    def add(sid, card, label, features, score, decision):
        rows.append(dict(source_id=sid,source_seconds=source_seconds[sid],sandbox_card=card,original_label=label,expected_decision=decision,
                         expected_score=score,request_json=json.dumps({"source_id":sid}),
                         fixed="source_id; original feature row and missing values",
                         optional="transaction_amt; client_ip; iban; bic",rule_block_ip="192.168.1.99",**features))

    for card, profile in DEMO_TEST_CARDS.items():
        source = json.loads((ROOT / f"models/demo_ieee_{profile}.json").read_text(encoding="utf8"))
        features = source["features"]
        original = pl.DataFrame([features]).select(service.feature_cols).to_pandas()
        for col in original:
            original[col] = original[col].astype("category") if col in service.categorical_features else pd.to_numeric(original[col])
        score = float(service.model.predict(original)[0])
        sid = source["source_transaction_id"]
        add(sid,card,source["label"],features,score,service.conformal_engine.predict_triage(score,sid).decision.value)
    originals = {row["source_id"] for row in rows}
    for i, score in enumerate(scores):
        sid = candidates["TransactionID"][i]
        if sid not in originals:
            groups[service.conformal_engine.predict_triage(float(score),sid).decision.value].append(i)
    for action, indices in groups.items():
        for i in rng.sample(indices,15):
            record = candidates.row(i,named=True)
            sid = record["TransactionID"]
            add(sid,f"800000000{sid:07d}",record["isFraud"],{c:record[c] for c in service.feature_cols},scores[i],action)
    path = ROOT / "src/entrypoint/static/sandbox-transactions.csv"
    with path.open("w",encoding="utf-8-sig",newline="") as output:
        writer = csv.DictWriter(output,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} unique demo records written to {path.name}")


if __name__ == "__main__":
    main()
