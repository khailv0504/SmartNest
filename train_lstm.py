"""Huấn luyện lại (tùy chọn). PyTorch chỉ dùng ở bước này."""
import copy
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import torch
from torch import nn

from lstm import HISTORY, HORIZON, WEIGHTS, Forecaster, features

DATA = Path(__file__).resolve().parent / "data"


def load_rows():
    with (DATA / "vvts_hourly.csv").open(encoding="utf-8") as f:
        return [(datetime.fromisoformat(r["time_vn"]), float(r["temperature_c"]),
                 float(r["humidity_pct"])) for r in csv.DictReader(f)]


def dataset(rows):
    # Chia mốc thời gian trước khi tạo cửa sổ để không dùng chung bản ghi.
    timestamps = [r[0] for r in rows]
    temp = np.array([r[1] for r in rows], dtype=np.float32)
    x = np.array([features(*r) for r in rows], dtype=np.float32)
    width = HISTORY + HORIZON
    starts = np.array([i for i in range(len(rows) - width + 1)
                       if timestamps[i + width - 1] - timestamps[i] == timedelta(hours=width - 1)])
    input_idx = starts[:, None] + np.arange(HISTORY)
    target_idx = starts[:, None] + HISTORY + np.arange(HORIZON)
    delta = temp[target_idx] - temp[input_idx[:, -1:]]
    return torch.from_numpy(x[input_idx]), torch.from_numpy(delta), starts


def train():
    torch.manual_seed(42)
    torch.set_num_threads(2)
    rows = load_rows()
    train_rows = [r for r in rows if r[0].year <= 2024]
    val_rows = [r for r in rows if r[0].year == 2025]
    test_rows = [r for r in rows if r[0].year == 2026]
    x, y, _ = dataset(train_rows)
    vx, vy, _ = dataset(val_rows)
    print("Train", x.shape, "Validation", vx.shape)
    layer = nn.LSTM(input_size=6, hidden_size=32, batch_first=True)
    head = nn.Linear(32, HORIZON)

    def predict(a):
        return head(layer(a)[0][:, -1])

    optimizer = torch.optim.Adam([*layer.parameters(), *head.parameters()], lr=0.005)
    best_mae = float("inf")
    for epoch in range(1, 33):
        for idx in torch.randperm(len(x)).split(256):
            loss = nn.functional.smooth_l1_loss(predict(x[idx]), y[idx], beta=0.6)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        with torch.no_grad():
            mae = (predict(vx) - vy).abs().mean().item()
            print(f"Epoch {epoch:02d} | Validation MAE {mae:.4f}", flush=True)
            if mae < best_mae:
                best_mae, best_epoch = mae, epoch
                best = copy.deepcopy((layer.state_dict(), head.state_dict()))
            if epoch - best_epoch >= 6:
                break

    layer.load_state_dict(best[0])
    head.load_state_dict(best[1])
    # Hợp hai ma trận và hai bias để suy luận bằng NumPy trên máy demo.
    with torch.no_grad():
        W = torch.cat([layer.weight_ih_l0, layer.weight_hh_l0], dim=1)
        np.savez(WEIGHTS, W=W.T.numpy(), b=(layer.bias_ih_l0 + layer.bias_hh_l0).numpy(),
                 readout=head.weight.T.numpy(), bias=head.bias.numpy())
        tx, ty, ids = dataset(test_rows)
        outputs = predict(tx)
        err = (outputs - ty).abs()
        model = Forecaster()
        for j in range(0, len(tx), 101):
            window = test_rows[ids[j]:ids[j] + HISTORY]
            np.testing.assert_allclose(model.predict(window), window[-1][1] + outputs[j].numpy(),
                                       atol=1e-5, rtol=0)
        report = {
            "station": "VVTS", "train": "2022-2024", "validation": "2025",
            "test": "2026-01-01 to 2026-11-30", "n_hourly_rows": len(rows),
            "n_windows": {"train": len(x), "validation": len(vx), "test": len(tx)},
            "best_epoch": best_epoch, "validation_mae_c": best_mae,
            "test_mae_c": err.mean().item(), "test_mae_c_per_hour": err.mean(0).tolist(),
            "persistence_mae_c": ty.abs().mean().item(),
            "persistence_mae_c_per_hour": ty.abs().mean(0).tolist()
        }
    print(json.dumps(report, indent=2))
    (DATA / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    train()
