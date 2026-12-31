"""Check the SQL on a tiny hand-made log with known answers."""
from pathlib import Path

import duckdb
import pandas as pd

SQL = Path(__file__).parent.parent / "sql"


def test_days_to_pay_and_slow_flag():
    steps = {"fast": [("Create Purchase Order Item", "2018-02-01"), ("Clear Invoice", "2018-03-03")],
             "slow": [("Create Purchase Order Item", "2018-02-01"), ("Change Price", "2018-02-05"),
                      ("Clear Invoice", "2018-06-01")],
             "unpaid": [("Create Purchase Order Item", "2018-02-01")]}
    events = pd.DataFrame([(case, seq, activity, pd.Timestamp(day, tz="UTC"), "user_1", 100.0)
                           for case, rows in steps.items()
                           for seq, (activity, day) in enumerate(rows)],
                          columns=["case_id", "seq", "activity", "ts", "user", "net_worth_eur"])
    cases = pd.DataFrame({"case_id": list(steps), "purchasing_document": ["1", "2", "3"],
                          "item_category": ["3-way match"] * 3})
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    con.register("events", events)
    con.register("cases", cases)
    con.execute((SQL / "01_scope.sql").read_text())
    rows = con.execute("SELECT case_id, days_to_pay, slow, price_changes FROM scope").fetchall()
    result = {case: (days, slow, changes) for case, days, slow, changes in rows}
    assert result == {"fast": (30, False, 0), "slow": (120, True, 1), "unpaid": (None, True, 0)}
