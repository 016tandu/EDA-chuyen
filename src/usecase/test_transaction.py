"""Reconstruct one labeled out-of-time test transaction for model inspection."""

from pathlib import Path
import math

import pandas as pd
import polars as pl

from src.usecase.feature_engineering import engineer_magic_uid


class TransactionNotInTestSet(LookupError):
    pass


def load_test_source(data_dir: Path, transaction_id: int):
    tx_path = data_dir / "train_transaction.parquet"
    identity_path = data_dir / "train_identity.parquet"
    transaction = pl.scan_parquet(tx_path).filter(pl.col("TransactionID") == transaction_id).collect()
    if transaction.is_empty() or transaction["TransactionDT"][0] < 150 * 86400:
        raise TransactionNotInTestSet(transaction_id)
    identity = pl.scan_parquet(identity_path).filter(pl.col("TransactionID") == transaction_id).collect()
    return transaction, identity


def list_test_transactions(data_dir: Path, offset: int, limit: int, query: str, label):
    source = pl.scan_parquet(data_dir / "train_transaction.parquet").filter(
        pl.col("TransactionDT") >= 150 * 86400
    )
    if query:
        source = source.filter(pl.col("TransactionID").cast(pl.String).str.contains(query, literal=True))
    if label is not None:
        source = source.filter(pl.col("isFraud") == label)
    total = source.select(pl.len()).collect().item()
    rows = (
        source.select("TransactionID", "TransactionDT", "TransactionAmt", "isFraud")
        .sort(["TransactionDT", "TransactionID"])
        .slice(offset, limit)
        .collect()
        .to_dicts()
    )
    return {"total": total, "offset": offset, "limit": limit, "items": rows}


def raw_test_transaction(data_dir: Path, transaction_id: int):
    transaction, identity = load_test_source(data_dir, transaction_id)
    fields = []
    for name, frame in (("Giao dịch", transaction), ("Định danh", identity)):
        if frame.is_empty():
            continue
        for key, value in frame.row(0, named=True).items():
            if isinstance(value, float) and not math.isfinite(value):
                value = None
            fields.append({"name": key, "value": value, "source": name})
    return {
        "transaction_id": transaction_id,
        "has_identity": not identity.is_empty(),
        "fields": fields,
    }


def load_test_transaction(data_dir: Path, transaction_id: int, feature_cols, categorical_features):
    tx_path = data_dir / "train_transaction.parquet"
    transaction, identity = load_test_source(data_dir, transaction_id)

    # Match the existing evaluation pipeline: aggregates are calculated over
    # the complete data before the time split, including future observations.
    history_columns = [
        "TransactionID", "TransactionDT", "TransactionAmt", "card1", "card2", "card3",
        "card4", "card6", "addr1", "D1",
    ]
    history = engineer_magic_uid(pl.read_parquet(tx_path, columns=history_columns))
    current = history.filter(pl.col("TransactionID") == transaction_id).row(0, named=True)
    card_id, client_id, card1 = current["Card_ID"], current["Client_UID"], current["card1"]
    card_count = history.filter(pl.col("Card_ID") == card_id).height if card_id is not None else None
    client_count = history.filter(pl.col("Client_UID") == client_id).height if client_id is not None else None
    if card1 is None:
        mean = std = None
    else:
        stats = history.filter(pl.col("card1") == card1).select(
            pl.col("TransactionAmt").mean().alias("mean"),
            pl.col("TransactionAmt").std().alias("std"),
        ).row(0, named=True)
        mean, std = stats["mean"], stats["std"]
    del history

    combined = engineer_magic_uid(transaction.join(identity, on="TransactionID", how="left"))
    combined = combined.with_columns([
        pl.lit(card_count).alias("card_freq"),
        pl.lit(client_count).alias("client_freq"),
        pl.lit(mean).alias("card1_amt_mean"),
        pl.lit(std).alias("card1_amt_std"),
        (pl.col("TransactionAmt") / (pl.lit(mean, dtype=pl.Float64) + 1e-5)).alias("amt_to_mean_card1"),
        ((pl.col("TransactionAmt") - pl.lit(mean, dtype=pl.Float64)) /
         (pl.lit(std, dtype=pl.Float64) + 1e-5)).alias("amt_to_std_card1"),
        pl.col("TransactionAmt").log1p().alias("log_TransactionAmt"),
    ])
    row = combined.select(feature_cols).to_pandas()
    categorical = set(categorical_features)
    for name in feature_cols:
        if name in categorical:
            row[name] = row[name].astype("category")
        else:
            row[name] = pd.to_numeric(row[name])
    return row, {
        "transaction_id": transaction_id,
        "amount_usd": float(transaction["TransactionAmt"][0]),
        "label": int(transaction["isFraud"][0]),
        "day": float(current["Day"]),
        "has_identity": not identity.is_empty(),
    }
