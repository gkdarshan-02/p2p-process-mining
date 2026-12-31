"""Run the whole analysis: SQL -> process maps (PM4Py) -> slow-payment model -> outputs/."""
import json
from pathlib import Path

import duckdb
import pm4py

from src.model import train_and_evaluate

ROOT = Path(__file__).parent
OUT = ROOT / "outputs"


def main():
    OUT.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    for table in ["events", "cases"]:
        text_columns = ", all_varchar = true" if table == "cases" else ""
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM "
                    f"read_csv('{ROOT / 'data' / f'{table}.csv.gz'}'{text_columns})")
    for script in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(script.read_text())

    for table in ["bottlenecks", "stages", "rework", "variants"]:
        con.table(table).df().to_csv(OUT / f"{table}.csv", index=False)

    scope = con.table("scope").df()
    log = con.execute("""
        SELECT e.case_id, e.activity, e.ts FROM events e JOIN scope s USING (case_id)
        WHERE e.activity <> 'Vendor creates invoice' ORDER BY e.case_id, e.seq""").df()
    log = pm4py.format_dataframe(log, case_id="case_id", activity_key="activity", timestamp_key="ts")

    # Process maps for the 6 most common paths
    main_ids = con.execute(
        "SELECT case_id FROM case_paths JOIN variants USING (path)").df()["case_id"]
    main_paths = log[log["case:concept:name"].isin(main_ids)]
    pm4py.save_vis_dfg(*pm4py.discover_dfg(main_paths), str(OUT / "process_map_frequency.png"))
    pm4py.save_vis_performance_dfg(*pm4py.discover_performance_dfg(main_paths),
                                   str(OUT / "process_map_time.png"), aggregation_measure="median")

    metrics, drivers, watchlist = train_and_evaluate(scope)
    drivers.to_csv(OUT / "drivers.csv", index=False)
    watchlist.to_csv(OUT / "watchlist.csv", index=False)

    kpis = {
        "order_items": len(scope),
        "events": len(log),
        "median_days_to_pay": float(scope["days_to_pay"].median()),
        "slow_share": float(scope["slow"].mean()),
        "paid_before_goods_receipt": int((scope["paid_at"] < scope["goods_at"]).sum()),
        "main_paths_coverage": float(main_paths["case:concept:name"].nunique() / len(scope)),
    }
    (OUT / "kpis.json").write_text(json.dumps(kpis, indent=2))
    (OUT / "model_metrics.json").write_text(json.dumps(metrics, indent=2))

    # A small log you can upload to Celonis to repeat the analysis there
    ids = scope["case_id"].sort_values().sample(3000, random_state=42)
    log[log["case:concept:name"].isin(ids)][["case_id", "activity", "ts"]].to_csv(
        OUT / "celonis_upload_sample.csv", index=False)
    print(json.dumps({**kpis, **metrics}, indent=2))


if __name__ == "__main__":
    main()
