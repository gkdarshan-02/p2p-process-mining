# Purchase-to-pay process mining

Where do purchase order items wait, and which new ones will take over 90 days to be paid?

## Data
[BPI Challenge 2019](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1)
(van Dongen, 4TU.ResearchData, CC BY 4.0): anonymised purchasing events from a multinational company.
This analysis uses 176,060 order items created January to September 2018.
`download_data.py` fetches a CSV copy of the log.

## Method
1. SQL (DuckDB): case milestones, waiting times with window functions, process paths, changes and blocks.
2. PM4Py: process maps of the six most common paths (74% of items).
3. scikit-learn: predict at order creation whether payment will take over 90 days.
   Trained on January to March orders, tested on July to September orders.
4. Streamlit: dashboard of the results.

## Findings
- Median time from order to payment is 79 days. 44% of items take over 90 days.
- The longest stage is invoice receipt to payment (median 44 days).
- Items with a removed payment block took longer (median 90 days against 76).
- Quantity changes (99 against 78) and price changes (92 against 78) also go with slower payment.
- 79 items were paid before goods receipt was recorded, which is worth a control check.

![Process map](outputs/process_map_time.png)

## Model results (54,002 test items)
| Measure | Value |
|---|---|
| ROC AUC | 0.90 |
| ROC AUC using vendor history only | 0.89 |
| Precision / recall / F1 | 0.86 / 0.75 / 0.80 |
| Precision in the riskiest 10% | 98% |

Vendor history explains most of the result. The model adds only a little on top of it.

## Suggested actions
1. Review payment terms and payment-run timing for the invoice-to-payment stage.
2. Find the main reasons for payment blocks and fix them at source.
3. Follow up early with the vendors behind the highest-risk orders.

## Limits
- "Over 90 days" is not the same as overdue: payment terms are not in the data.
- Deleted and consignment items are excluded. Payment means the first cleared invoice.
- The findings are associations, not proof of cause.

## Run it
Needs Python 3.11 or later and [Graphviz](https://graphviz.org/download/).

    pip install -r requirements.txt
    python download_data.py
    python run_analysis.py
    python -m pytest
    streamlit run app.py
