"""Tải lại quan trắc VVTS từ IEM nếu muốn tái lập bộ dữ liệu."""
import csv
import io
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
OUT = Path(__file__).resolve().parent / "data" / "vvts_hourly.csv"
VN = timezone(timedelta(hours=7))


def parse_year(text):
    rows = {}
    for row in csv.DictReader(io.StringIO(text)):
        if row["station"] != "VVTS":
            continue
        utc = datetime.strptime(row["valid"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        local = utc.astimezone(VN)
        if local.minute or local.date().isoformat() >= "2026-12-01":
            continue
        try:
            temp = (float(row["tmpf"]) - 32) / 1.8
            rh = float(row["relh"])
        except (ValueError, TypeError):
            continue
        if 10 <= temp <= 45 and 0 <= rh <= 100:
            rows[local.isoformat(timespec="minutes")] = (round(temp, 2), round(rh, 2))
    if len(rows) < 7000:
        raise ValueError("Dữ liệu năm không đủ. Kiểm tra API và thử lại sau.")
    return rows


def download(year):
    response = requests.get(URL, params={
        "station": "VVTS", "data": ["tmpf", "relh", "skyc1", "wxcodes"],
        "year1": year, "month1": 1, "day1": 1,
        "year2": year + 1, "month2": 1, "day2": 1,
        "tz": "Etc/UTC", "format": "onlycomma", "latlon": "no",
        "missing": "M", "trace": "T", "direct": "no", "report_type": 3
    }, timeout=(6, 75))
    response.raise_for_status()
    return response.text


def prepare(loader=download):
    series = {}
    for year in range(2022, 2027):
        if year > 2022 and loader is download:
            time.sleep(10)
        rows = parse_year(loader(year))
        print(year, len(rows), "hours")
        series.update(rows)
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["time_vn", "temperature_c", "humidity_pct"])
        for stamp, values in sorted(series.items()):
            writer.writerow([stamp, *values])
    print(len(series), "hours ->", OUT.name)


if __name__ == "__main__":
    prepare()
