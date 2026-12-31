"""Dashboard for the results in outputs/. Run: streamlit run app.py"""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

OUT = Path(__file__).parent / "outputs"
load = lambda name: pd.read_csv(OUT / name)
kpis = json.loads((OUT / "kpis.json").read_text())
model = json.loads((OUT / "model_metrics.json").read_text())

st.set_page_config(page_title="Purchase-to-pay process mining", layout="wide")
st.title("Where does purchase-to-pay wait?")
st.caption("BPI Challenge 2019 data (CC BY 4.0). Items ordered January to September 2018.")

a, b, c, d = st.columns(4)
a.metric("Order items", f"{kpis['order_items']:,}")
b.metric("Median days to pay", f"{kpis['median_days_to_pay']:.0f}")
c.metric("Over 90 days", f"{kpis['slow_share']:.0%}")
d.metric("Paid before goods receipt", f"{kpis['paid_before_goods_receipt']:,}")

st.header("Process map: median time between steps")
st.image(str(OUT / "process_map_time.png"))
st.caption(f"The six most common paths, covering {kpis['main_paths_coverage']:.0%} of items.")

st.header("Where the time goes")
st.bar_chart(load("stages.csv"), x="stage", y="median_days", horizontal=True)
st.dataframe(load("bottlenecks.csv"), hide_index=True)

st.header("Changes and blocks")
st.dataframe(load("rework.csv"), hide_index=True)
st.caption("Paid items only. These are associations, not proof of cause.")

st.header("Which new items will take over 90 days?")
x, y, z = st.columns(3)
x.metric("ROC AUC", f"{model['roc_auc']:.2f}", help="Vendor history alone scores "
         f"{model['baseline_vendor_auc']:.2f}")
y.metric("F1 score", f"{model['f1']:.2f}")
z.metric("Correct in the riskiest 10%", f"{model['precision_top_10pct']:.0%}")
st.subheader("Highest-risk items in the test period")
st.dataframe(load("watchlist.csv"), hide_index=True)
