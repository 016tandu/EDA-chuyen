import polars as pl
import statistics

from src.usecase.causal_features import add_causal_features


def test_history_excludes_current_and_all_simultaneous_transactions():
    df = pl.DataFrame({
        "TransactionID": [3, 1, 2, 4, 5],
        "TransactionDT": [20, 10, 20, 30, 30],
        "TransactionAmt": [60.0, 10.0, 30.0, 100.0, 200.0],
        "card1": [7, 7, 7, 7, 8],
        "Card_ID": ["a", "a", "a", "a", "b"],
        "Client_UID": ["x", "x", "x", "x", "y"],
    })
    rows = {row["TransactionID"]: row for row in add_causal_features(df).to_dicts()}
    assert rows[1]["card_freq"] == 0
    assert rows[1]["card1_amt_mean"] is None
    assert rows[2]["card_freq"] == rows[3]["card_freq"] == 1
    assert rows[2]["card1_amt_mean"] == rows[3]["card1_amt_mean"] == 10
    assert rows[4]["card_freq"] == 3
    assert abs(rows[4]["card1_amt_mean"] - 100 / 3) < 1e-10
    assert rows[5]["card_freq"] == 0


def test_future_transaction_does_not_change_prior_features():
    base = pl.DataFrame({
        "TransactionID": [1, 2], "TransactionDT": [10, 20],
        "TransactionAmt": [10.0, 30.0], "card1": [7, 7],
        "Card_ID": ["a", "a"], "Client_UID": ["x", "x"],
    })
    future = pl.DataFrame({
        "TransactionID": [3], "TransactionDT": [30],
        "TransactionAmt": [10000.0], "card1": [7],
        "Card_ID": ["a"], "Client_UID": ["x"],
    })
    assert add_causal_features(base).to_dicts() == add_causal_features(
        pl.concat([base, future])
    ).filter(pl.col("TransactionID") <= 2).to_dicts()


def test_offline_history_matches_independent_online_reference():
    rows = [
        {"TransactionID": 1, "TransactionDT": 10, "TransactionAmt": 10.0,
         "card1": 7, "Card_ID": "a", "Client_UID": "x"},
        {"TransactionID": 2, "TransactionDT": 20, "TransactionAmt": 30.0,
         "card1": 7, "Card_ID": "a", "Client_UID": "x"},
        {"TransactionID": 3, "TransactionDT": 20, "TransactionAmt": 60.0,
         "card1": 7, "Card_ID": "a", "Client_UID": "x"},
        {"TransactionID": 4, "TransactionDT": 30, "TransactionAmt": 100.0,
         "card1": 7, "Card_ID": "b", "Client_UID": "y"},
    ]
    offline = add_causal_features(pl.DataFrame(rows)).to_dicts()
    for result in offline:
        previous = [row for row in rows if row["TransactionDT"] < result["TransactionDT"]]
        group_amounts = [row["TransactionAmt"] for row in previous if row["card1"] == result["card1"]]
        card_count = sum(row["Card_ID"] == result["Card_ID"] for row in previous)
        client_count = sum(row["Client_UID"] == result["Client_UID"] for row in previous)
        assert result["card_freq"] == card_count
        assert result["client_freq"] == client_count
        if group_amounts:
            mean = statistics.mean(group_amounts)
            assert abs(result["card1_amt_mean"] - mean) < 1e-9
            assert abs(result["amt_to_mean_card1"] - result["TransactionAmt"] / (mean + 1e-5)) < 1e-9
        else:
            assert result["card1_amt_mean"] is None
        if len(group_amounts) > 1:
            std = statistics.stdev(group_amounts)
            assert abs(result["card1_amt_std"] - std) < 1e-9
            expected = (result["TransactionAmt"] - mean) / (std + 1e-5)
            assert abs(result["amt_to_std_card1"] - expected) < 1e-9
        else:
            assert result["card1_amt_std"] is None
