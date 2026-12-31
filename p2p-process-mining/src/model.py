"""Predict, when an order item is created, whether it will be paid slowly (over 90 days)."""
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import TargetEncoder

CATEGORIES = ["vendor", "spend_area", "sub_spend_area", "item_category",
              "document_type", "item_type", "company", "creator_type"]
NUMBERS = ["value_eur", "items_in_order", "weekday"]


def train_and_evaluate(scope: pd.DataFrame):
    df = scope.copy()
    df["creator_type"] = df["first_user"].str.split("_").str[0]
    df["weekday"] = df["created_at"].dt.weekday
    df[CATEGORIES] = df[CATEGORIES].astype(object).fillna("missing")

    # Time split with a gap: every training outcome was known before the first test order.
    month = df["created_at"].dt.month
    train, test = df[month <= 3], df[month >= 7]
    features = CATEGORIES + NUMBERS

    model = make_pipeline(
        ColumnTransformer([("cat", TargetEncoder(target_type="binary", random_state=42), CATEGORIES)],
                          remainder="passthrough"),
        HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=200, random_state=42),
    )
    model.fit(train[features], train["slow"])
    risk = model.predict_proba(test[features])[:, 1]
    predicted = risk >= 0.5

    # Simple baseline: rank by how often each vendor was slow in the training months
    vendor_rate = train.groupby("vendor")["slow"].mean()
    baseline = test["vendor"].map(vendor_rate).fillna(train["slow"].mean())

    top = test.assign(risk=risk).nlargest(len(test) // 10, "risk")
    metrics = {
        "train_items": len(train),
        "test_items": len(test),
        "test_slow_share": float(test["slow"].mean()),
        "roc_auc": float(roc_auc_score(test["slow"], risk)),
        "baseline_vendor_auc": float(roc_auc_score(test["slow"], baseline)),
        "precision": float(precision_score(test["slow"], predicted)),
        "recall": float(recall_score(test["slow"], predicted)),
        "f1": float(f1_score(test["slow"], predicted)),
        "precision_top_10pct": float(top["slow"].mean()),
    }
    sample = test.sample(8000, random_state=42)
    importance = permutation_importance(model, sample[features], sample["slow"], scoring="roc_auc",
                                        n_repeats=3, random_state=42)
    drivers = (pd.DataFrame({"feature": features, "auc_drop": importance.importances_mean})
               .sort_values("auc_drop", ascending=False))
    watchlist = top.head(50)[["case_id", "vendor", "spend_area", "value_eur", "risk", "slow"]]
    return metrics, drivers, watchlist
