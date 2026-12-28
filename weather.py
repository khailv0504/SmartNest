"""Bản tin METAR của trạm VVTS (Tân Sơn Nhất), theo giờ địa phương."""
import json
import math
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from lstm import HISTORY

VN = timezone(timedelta(hours=7))
URL = "https://aviationweather.gov/api/data/metar"
BUNDLED = Path(__file__).resolve().parent / "data" / "vvts_snapshot.json"
CACHE = Path(os.getenv("LOCALAPPDATA", Path.home() / ".cache")) / "SmartNest" / "vvts.json"


@dataclass(frozen=True)
class Weather:
    samples: tuple  # 24 bộ (thời điểm, nhiệt độ °C, độ ẩm %)
    description: str
    symbol: str

    observations: tuple  # Các số đo thực tế trong 12 giờ, gồm cả phút 30.

    @property
    def stamp(self):
        return self.observations[-1][0]


def condition(row, hour):
    weather = row.get("wxString") or ""
    cover = row.get("cover") or ""
    sky = "sun" if 6 <= hour < 18 else "moon"
    if "TS" in weather:
        return "Có dông", "storm"
    if "RA" in weather or "DZ" in weather:
        return "Trời mưa", "rain"
    if "FG" in weather or "BR" in weather:
        return "Sương mù", "cloud"
    if cover in ("BKN", "OVC"):
        return "Nhiều mây", "cloud"
    if cover in ("FEW", "SCT"):
        return "Có mây", sky + "-cloud"
    if cover in ("CLR", "SKC", "CAVOK", "NSC"):
        return "Trời quang" if cover != "CAVOK" else "Tầm nhìn tốt", sky
    return "Tân Sơn Nhất", "cloud"


def humidity(t, dew):
    # Xấp xỉ Magnus, nhiệt độ và điểm sương tính theo °C.
    return min(100.0, 100 * math.exp(17.625 * dew / (243.04 + dew)
                                     - 17.625 * t / (243.04 + t)))


def parse(rows, now=None):
    """Tách quan trắc nửa giờ cho đồ thị và chuỗi tròn giờ cho dự báo."""
    if not isinstance(rows, list):
        raise ValueError("API không trả danh sách quan trắc")
    now = now or datetime.now(VN)
    valid = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("icaoId") != "VVTS":
            continue
        try:
            stamp = datetime.fromtimestamp(row["obsTime"], VN)
            t, dew = float(row["temp"]), float(row["dewp"])
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            continue
        if stamp > now or stamp.minute not in (0, 30) or stamp.second != 0 or not (10 <= t <= 45 and -30 <= dew <= t + 1):
            continue
        valid[stamp] = (t, humidity(t, dew), row)
    if not valid:
        raise ValueError("Chưa có số đo hợp lệ")
    latest = max(valid)
    observations = tuple((t, *valid[t][:2]) for t in sorted(valid)
                         if t >= latest - timedelta(hours=12))
    # Trọng số đã học từ các mốc HH:00. Không đưa mẫu cách 30 phút vào chuỗi này.
    hour = latest.replace(minute=0)
    times = [hour - timedelta(hours=i) for i in reversed(range(HISTORY))]
    samples = tuple((t, *valid[t][:2]) for t in times if t in valid)
    desc, symbol = condition(valid[latest][2], latest.hour)
    return Weather(samples, desc, symbol, observations)


def read_saved(cache=CACHE):
    saved = []
    for path in (BUNDLED, cache):
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            saved.append(parse(rows))
        except (OSError, ValueError):
            continue
    return max(saved, key=lambda w: w.stamp, default=None)


def forecast(cache=CACHE):
    response = requests.get(URL, params={"ids": "VVTS", "format": "json", "hours": 72},
                            headers={"User-Agent": "SmartNest-HCMUTE-Weather/2.0"},
                            timeout=(10, 12))
    response.raise_for_status()
    rows = response.json()
    current = parse(rows)
    old = read_saved(cache)
    if old and old.stamp > current.stamp and old.stamp <= datetime.now(VN):
        raise ValueError("Phản hồi cũ hơn số đo đã lưu")
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache.with_suffix(".tmp")
        tmp.write_text(json.dumps(rows), encoding="utf-8")
        tmp.replace(cache)
    except OSError:
        pass  # Không có quyền lưu cache vẫn hiển thị số đo đã tải.
    return current
