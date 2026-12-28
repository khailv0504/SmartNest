"""Dự báo trực tiếp sáu mốc giờ. Chỉ cần NumPy để chạy mô hình."""
from math import cos, sin, tau
from pathlib import Path

import numpy as np

WEIGHTS = Path(__file__).resolve().parent / "assets" / "vvts.npz"
HISTORY, HORIZON = 24, 6


def features(stamp, temp, humidity):
    # Hai cặp sin/cos mô tả chu kỳ ngày và năm theo giờ Việt Nam.
    hour = tau * stamp.hour / 24
    year = tau * (stamp.timetuple().tm_yday - 1) / 365.25
    return [(temp - 28) / 5, (humidity - 75) / 20,
            sin(hour), cos(hour), sin(year), cos(year)]


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


class Forecaster:
    def __init__(self, path=WEIGHTS):
        with np.load(path, allow_pickle=False) as data:
            self.W, self.b = data["W"], data["b"]
            self.readout, self.bias = data["readout"], data["bias"]

    def predict(self, samples):
        """samples gồm 24 bộ (thời điểm, nhiệt độ °C, độ ẩm %) liên tiếp."""
        if len(samples) != HISTORY:
            raise ValueError("Cần đủ 24 quan trắc")
        h = np.zeros(self.readout.shape[0], dtype=np.float32)
        c = np.zeros_like(h)
        for sample in samples:
            x = np.asarray(features(*sample), dtype=np.float32)
            gates = np.concatenate([x, h]) @ self.W + self.b
            i, f, g, o = np.split(gates, 4)
            c = sigmoid(f) * c + sigmoid(i) * np.tanh(g)
            h = sigmoid(o) * np.tanh(c)
        # Mô hình học chênh lệch so với nhiệt độ đo cuối cùng.
        return samples[-1][1] + h @ self.readout + self.bias
