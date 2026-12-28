"""Đánh giá trực tiếp trọng số đã đóng gói. Không cần mạng hay PyTorch."""
import csv
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from lstm import Forecaster, HISTORY, HORIZON

DATA = Path(__file__).resolve().parent / "data" / "vvts_hourly.csv"


def evaluate():
    model = Forecaster()
    with DATA.open(encoding="utf-8") as f:
        rows = [(datetime.fromisoformat(r["time_vn"]), float(r["temperature_c"]),
                 float(r["humidity_pct"])) for r in csv.DictReader(f)
                if "2026-01-01" <= r["time_vn"] < "2026-12-01"]
    errors, baseline = [], []
    width = HISTORY + HORIZON
    for i in range(len(rows) - width + 1):
        block = rows[i:i + width]
        if any(b[0] - a[0] != timedelta(hours=1) for a, b in zip(block, block[1:])):
            continue
        past, future = block[:HISTORY], block[HISTORY:]
        actual = np.array([r[1] for r in future])
        errors.append(np.abs(model.predict(past) - actual))
        baseline.append(np.abs(past[-1][1] - actual))
    print(f"VVTS | 01-11/2026 | {len(errors)} windows | MAE (C)")
    print("Hour      Model     Persistence")
    for h, (a, b) in enumerate(zip(np.mean(errors, 0), np.mean(baseline, 0)), 1):
        print(f"+{h}h       {a:.4f}    {b:.4f}")
    print(f"Mean      {np.mean(errors):.4f}    {np.mean(baseline):.4f}")


if __name__ == "__main__":
    evaluate()
