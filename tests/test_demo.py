"""Chạy từ thư mục dự án với python -m unittest discover -s tests -v."""
import os
import unittest
import json
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import numpy as np
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtTest import QTest

from main import application, Dashboard
from room import NAMES, POWER
from weather import Weather, VN, BUNDLED, parse, forecast, read_saved
from PyQt5.QtWidgets import QLabel, QPushButton

APP = application()


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.win = Dashboard(online=False)
        self.win.show()
        APP.processEvents()

    def tearDown(self):
        self.win.close()
        self.win.deleteLater()
        APP.processEvents()

    def test_all_combinations(self):
        w = self.win
        fixed = w.plot.future.copy()
        for states in product([False, True], repeat=3):
            desired = dict(zip(NAMES, states))
            for key, button in w.buttons.items():
                if button.isChecked() != desired[key]:
                    QTest.mouseClick(button, Qt.LeftButton, pos=QPoint(button.width()-40, 36))
            self.assertEqual(w.room.state, desired)
            watts = sum(POWER[k] for k in NAMES if desired[k])
            self.assertEqual(w.room.watts, watts)
            self.assertIn(f"{watts} W", w.total.text())
            self.assertEqual(w.off.isEnabled(), any(states))
            self.assertTrue(np.isfinite(w.plot.future).all())
            self.assertEqual(w.plot.future, fixed)
            self.assertEqual(w.inside.text(), f"{w.conditions.observations[-1][1]:.1f} °C".replace(".", ","))
        QTest.mouseClick(w.off, Qt.LeftButton)
        self.assertTrue(all(not b.isChecked() for b in w.buttons.values()))
        self.assertEqual(w.room.watts, 0)

    def test_identity(self):
        w = self.win
        self.assertFalse(w.logo.pixmap().isNull())
        self.assertFalse(w.windowIcon().isNull())
        self.assertEqual(w.author.text(), "Lê Văn Khải")
        self.assertEqual([x.text() for x in w.findChildren(QLabel)].count("Lê Văn Khải"), 1)
        for size in [(820, 535), (1040, 680), (1350, 780)]:
            w.resize(*size)
            APP.processEvents()
            self.assertLess(w.logo.x(), 55)
            self.assertLess(w.logo.y(), 35)
            self.assertLess(w.logo.geometry().right(), w.author.x())
            self.assertEqual(w.brand.x(), w.author.x())
            self.assertLess(w.brand.geometry().bottom(), w.author.y())
            self.assertLess(w.author.geometry().bottom(), w.titleDevices.y())
            self.assertGreaterEqual(w.author.height(), w.author.fontMetrics().height())

    def test_animation(self):
        fan = self.win.fan
        QTest.qWait(100)
        self.assertNotEqual(fan.angle, 0)
        fan.click()
        old = fan.angle
        QTest.qWait(100)
        self.assertEqual(fan.angle, old)

    def snapshot(self):
        return json.loads(BUNDLED.read_text(encoding="utf-8"))

    def test_forecast_labels(self):
        w = self.win
        end = datetime(2026, 12, 28, 20, 30, tzinfo=VN)
        w.show_weather(parse(self.snapshot(), now=end))
        self.assertEqual(len(w.plot.past), 25)
        self.assertEqual(len(w.plot.future), 6)
        self.assertEqual(w.titleGraph.text(), "Nhiệt độ ngoài trời")
        self.assertEqual(w.plot.past[-1], w.conditions.observations[-1][1])
        self.assertIn("20:30", w.foot.text())
        self.assertIn("Đồng bộ API", w.foot.text())
        self.assertNotIn("METAR", w.foot.text())
        for widget in w.findChildren(QLabel) + w.findChildren(QPushButton):
            self.assertNotIn("lstm", (widget.text() + widget.toolTip()).lower())
        for h in range(1, 7):
            target = end.replace(minute=0) + timedelta(hours=h)
            self.assertIn(target.strftime("%H:%M %d/%m"), w.plot.label_at(24+h))

    def test_half_hour(self):
        rows = self.snapshot()
        end = datetime(2026, 12, 28, 20, 30, tzinfo=VN)
        earlier = parse(rows, now=end - timedelta(minutes=1))
        latest = parse(rows[::-1], now=end)
        self.assertEqual(earlier.stamp.minute, 0)
        self.assertEqual(latest.stamp, end)
        self.assertEqual(latest.samples, earlier.samples)
        self.assertEqual(len(latest.samples), 24)
        self.assertTrue(all(t.minute == 0 for t, _, _ in latest.samples))
        self.assertEqual(latest.observations[-1][1], rows[0]["temp"])
        rows[0]["icaoId"] = "OTHER"
        self.assertEqual(parse(rows, now=end).stamp, earlier.stamp)
        with self.assertRaises(ValueError):
            parse(rows[:1], now=end)

    def test_incomplete_history(self):
        end = datetime(2026, 12, 28, 20, 30, tzinfo=VN)
        obs = parse(self.snapshot()[:1], now=end)
        w = self.win
        w.show_weather(obs)
        self.assertEqual(w.plot.past, [obs.observations[-1][1]])
        self.assertEqual(w.plot.future, [])
        self.assertEqual(w.predicted.text(), "—")
        self.assertFalse(w.grab().isNull())

    def test_poll_timer(self):
        with patch.object(Dashboard, "refresh") as refresh:
            win = Dashboard(True)
            self.assertTrue(win.poll.isActive())
            self.assertEqual(win.poll.interval(), 60_000)
            self.assertEqual(win.poll.timerType(), Qt.PreciseTimer)
            self.assertEqual(refresh.call_count, 1)
            win.poll.timeout.emit()
            self.assertEqual(refresh.call_count, 2)
            win.poll.stop()
            win.close()
            win.deleteLater()
        self.assertFalse(self.win.poll.isActive())

    def test_cached_reports(self):
        rows = json.loads(BUNDLED.read_text(encoding="utf-8"))
        with TemporaryDirectory() as tmp, patch("weather.requests.get") as get:
            file = Path(tmp) / "weather.json"
            file.write_text("bad cache", encoding="utf-8")
            self.assertIsNotNone(read_saved(file))
            now = datetime.now(VN).replace(second=0, microsecond=0)
            now = now.replace(minute=30 if now.minute >= 30 else 0)
            for i, row in enumerate(rows):
                row["obsTime"] = (now - timedelta(hours=i)).timestamp()
            get.return_value.json.return_value = rows
            result = forecast(file)
            self.assertEqual(result.stamp, now)
            self.assertTrue(file.is_file())
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), rows)

    def test_small_window(self):
        w = self.win
        for width, height in [(820, 535), (1040, 680), (1350, 780)]:
            w.resize(width, height)
            APP.processEvents()
            self.assertFalse(w.wallpaper.isNull())
            self.assertFalse(w.grab().isNull())
            self.assertLess(w.ac.geometry().bottom(), w.graph.y())
            self.assertLess(w.graph.geometry().bottom(), w.foot.y())
            self.assertTrue(w.rect().contains(w.foot.geometry()))
            self.assertTrue(w.rect().contains(w.reload.mapTo(w, w.reload.rect().center())))

    def test_network(self):
        w = self.win
        now = datetime.now(VN).replace(minute=0, second=0, microsecond=0)
        samples = tuple((now - timedelta(hours=i), 29, 71) for i in range(23, -1, -1))
        live = Weather(samples, "Có mây", "sun-cloud", samples[-13:])
        for result in [OSError("offline"), live, OSError("offline")]:
            previous = w.conditions
            previous_sync = w.last_sync
            with patch("main.forecast", side_effect=[result]):
                QTest.mouseClick(w.reload, Qt.LeftButton)
                for _ in range(100):
                    QTest.qWait(10)
                    if w.reload.isEnabled():
                        break
                self.assertTrue(w.reload.isEnabled())
                if isinstance(result, OSError):
                    self.assertIn("Bản lưu", w.foot.text())
                    self.assertEqual(w.last_sync, previous_sync)
                    self.assertEqual(w.conditions, previous)
                else:
                    self.assertIsNotNone(w.last_sync)
                    self.assertIn(w.last_sync.strftime("%H:%M:%S"), w.foot.text())
                    self.assertIn("71%", w.humidity.text())
                    self.assertEqual(w.plot.past, [29] * 13)


if __name__ == "__main__":
    unittest.main()
