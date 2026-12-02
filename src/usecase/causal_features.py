"""Features available immediately before an IEEE-CIS transaction.

Transactions with the same timestamp are treated as simultaneous. None of them
may see another transaction at that timestamp in its history.
"""

import polars as pl


def add_causal_features(df: pl.DataFrame) -> pl.DataFrame:
    df = df.sort(["TransactionDT", "TransactionID"])
    # Reuse the project's proxy identifiers. They are not verified customers.
    for group, output in [("Card_ID", "card_freq"), ("Client_UID", "client_freq")]:
        counts = (
            df.filter(pl.col(group).is_not_null()).group_by([group, "TransactionDT"])
            .agg(pl.len().alias("_batch"))
            .sort([group, "TransactionDT"])
            .with_columns(
                (pl.col("_batch").cum_sum().over(group) - pl.col("_batch")).alias(output)
            )
            .drop("_batch")
        )
        df = df.join(counts, on=[group, "TransactionDT"], how="left")

    amounts = (
        df.filter(pl.col("card1").is_not_null()).group_by(["card1", "TransactionDT"])
        .agg(
            pl.len().alias("_n"),
            pl.col("TransactionAmt").sum().alias("_sum"),
            (pl.col("TransactionAmt") ** 2).sum().alias("_sum_sq"),
        )
        .sort(["card1", "TransactionDT"])
        .with_columns([
            (pl.col("_n").cum_sum().over("card1") - pl.col("_n")).alias("_prev_n"),
            (pl.col("_sum").cum_sum().over("card1") - pl.col("_sum")).alias("_prev_sum"),
            (pl.col("_sum_sq").cum_sum().over("card1") - pl.col("_sum_sq")).alias("_prev_sum_sq"),
        ])
        .with_columns(
            pl.when(pl.col("_prev_n") > 0)
            .then(pl.col("_prev_sum") / pl.col("_prev_n"))
            .otherwise(None).alias("card1_amt_mean")
        )
        .with_columns(
            pl.when(pl.col("_prev_n") > 1)
            .then(
                ((pl.col("_prev_sum_sq") - pl.col("_prev_sum") ** 2 / pl.col("_prev_n"))
                 / (pl.col("_prev_n") - 1)).clip(lower_bound=0).sqrt()
            )
            .otherwise(None).alias("card1_amt_std")
        )
        .select("card1", "TransactionDT", "card1_amt_mean", "card1_amt_std")
    )
    return (
        df.join(amounts, on=["card1", "TransactionDT"], how="left")
        .with_columns([
            (pl.col("TransactionAmt") / (pl.col("card1_amt_mean") + 1e-5)).alias("amt_to_mean_card1"),
            ((pl.col("TransactionAmt") - pl.col("card1_amt_mean")) /
             (pl.col("card1_amt_std") + 1e-5)).alias("amt_to_std_card1"),
            pl.col("TransactionAmt").log1p().alias("log_TransactionAmt"),
        ])
        .sort(["TransactionDT", "TransactionID"])
    )
