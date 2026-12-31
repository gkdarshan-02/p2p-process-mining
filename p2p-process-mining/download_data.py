"""Download a CSV copy of the BPI Challenge 2019 log (CC BY 4.0) into data/.

Original: https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1
CSV copy: https://github.com/nisha1324/purchase-to-pay-process-mining
"""
from pathlib import Path
from urllib.request import urlretrieve

BASE = "https://raw.githubusercontent.com/nisha1324/purchase-to-pay-process-mining/HEAD/data"
data = Path(__file__).parent / "data"
data.mkdir(exist_ok=True)
for name in ["events.csv.gz", "cases.csv.gz"]:
    urlretrieve(f"{BASE}/{name}", data / name)
    print("saved", data / name)
