"""Hai widget tùy biến dùng trong dashboard.ui."""
from datetime import timedelta

from PyQt5.QtCore import Qt, QRectF, QPointF
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QLinearGradient, QFont
from PyQt5.QtWidgets import QPushButton, QWidget, QToolTip

from icons import device, pen
from room import POWER


def font(size, bold=False):
    f = QFont()
    f.setPixelSize(size)
    f.setWeight(QFont.DemiBold if bold else QFont.Normal)
    return f


class DeviceButton(QPushButton):
    """Toàn bộ ô là một nút checkable, bao gồm cả hình công tắc."""
    angle = 0
    colors = {"light": "#ffa718", "fan": "#16afa1", "ac": "#3597f5"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(110)

    def rotate(self):
        if self.isChecked():
            self.angle = (self.angle + 6) % 360
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on, key = self.isChecked(), self.objectName()
        w, h = self.width(), self.height()
        rect = QRectF(1, 1, w-2, h-2)
        if self.isDown():
            rect.adjust(2, 2, -2, -2)
        # Trạng thái có cả độ tương phản, chữ và vị trí công tắc.
        fill = QColor(255, 255, 255, 253 if self.underMouse() else 243) if on else QColor(24, 22, 21, 183)
        p.setBrush(fill)
        p.setPen(pen("#ffbf58", 2) if self.hasFocus() else pen(QColor(255,255,255,55), 1))
        p.drawRoundedRect(rect, 21, 21)

        p.save()
        side = min(51, h * 0.36)
        p.translate(21 + side / 2, 16 + side / 2)
        p.scale(side / 48, side / 48)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.colors[key]) if on else QColor(255, 255, 255, 50))
        p.drawEllipse(QPointF(), 24, 24)
        device(p, key, self.angle)
        p.restore()

        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#32ba61") if on else QColor(255,255,255,75))
        p.drawRoundedRect(QRectF(w-67, 21, 46, 27), 13.5, 13.5)
        p.setBrush(Qt.white)
        p.drawEllipse(QPointF(w-34.5 if on else w-53.5, 34.5), 11, 11)

        p.setPen(QColor("#212125") if on else Qt.white)
        p.setFont(font(19, True))
        p.drawText(QRectF(21, h-65, w-40, 30), Qt.AlignVCenter, self.text())
        p.setFont(font(14))
        p.setPen(QColor("#626268") if on else QColor("#e0dddc"))
        status = f"Bật  ·  {POWER[key]} W" if on else "Tắt"
        p.drawText(QRectF(21, h-37, w-40, 22), Qt.AlignVCenter, status)


class Trend(QWidget):
    """Đường trắng là số đo, đường vàng là 6 mốc dự báo theo giờ."""
    past = []

    def set_data(self, observations, future):
        self.setMouseTracking(True)
        self.past = [row[1] for row in observations]
        self.future = list(future)
        self.stamp = observations[-1][0]
        self.start = self.stamp - timedelta(hours=12)
        hour = self.stamp.replace(minute=0)
        self.times = [row[0] for row in observations]
        self.times += [hour + timedelta(hours=h + 1) for h in range(len(future))]
        # Tính vị trí từ giờ đo thật để mốc :30 nằm giữa hai mốc :00.
        self.offsets = [(t - self.start).total_seconds() / 3600 for t in self.times]
        self.span_hours = self.offsets[-1] if self.future else 18
        self.update()

    def label_at(self, i):
        values = self.past + self.future
        stamp = self.times[i]
        hours = i - len(self.past) + 1
        kind = "Dự báo" if hours > 0 else "Quan trắc"
        return f"{kind} {stamp:%H:%M %d/%m}   ·   {values[i]:.1f} °C".replace(".", ",")

    def mouseMoveEvent(self, event):
        if self.past:
            target = (event.x() - 6) * self.span_hours / max(1, self.width() - 51)
            index = min(range(len(self.times)), key=lambda i: abs(self.offsets[i] - target))
            QToolTip.showText(event.globalPos(), self.label_at(index), self)

    def leaveEvent(self, event):
        QToolTip.hideText()

    def paintEvent(self, event):
        if not self.past:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(font(12))
        values = self.past + self.future
        low, high = min(values), max(values)
        mid, span = (low + high) / 2, max(1.0, (high - low) / 2 + 0.25)
        x0, y0, x1, y1 = 6, 9, self.width() - 45, self.height() - 26

        def point(i, value):
            x = x0 + self.offsets[i] * (x1 - x0) / self.span_hours
            y = (y0 + y1) / 2 - (value - mid) * (y1 - y0) / (2 * span)
            return QPointF(x, y)

        for value in (mid+span, mid, mid-span):
            y = point(0, value).y()
            p.setPen(pen(QColor(255,255,255,42), 1))
            p.drawLine(QPointF(x0, y), QPointF(x1, y))
            p.setPen(QColor("#e2e0df"))
            label = f"{value:.1f}°".replace(".", ",")
            p.drawText(QRectF(x1+2, y-9, 42, 18), Qt.AlignRight | Qt.AlignVCenter, label)

        line = QPainterPath(point(0, values[0]))
        for i, v in enumerate(self.past[1:], 1):
            line.lineTo(point(i, v))
        now = line.currentPosition()
        area = QPainterPath(line)
        area.lineTo(now.x(), y1)
        area.lineTo(x0, y1)
        gradient = QLinearGradient(0, y0, 0, y1)
        gradient.setColorAt(0, QColor(255,255,255,55))
        gradient.setColorAt(1, QColor(255,255,255,0))
        p.fillPath(area, gradient)
        p.strokePath(line, pen("white", 2.5))
        p.setPen(pen(QColor(255,255,255,85), 1))
        p.drawLine(QPointF(now.x(), y0), QPointF(now.x(), y1))
        future = QPainterPath(now)
        for i, v in enumerate(self.future, len(self.past)):
            future.lineTo(point(i, v))
        gold = "#ffcb73"
        dashed = pen(gold, 2.6)
        dashed.setDashPattern([2.4, 2.5])
        p.strokePath(future, dashed)
        p.setPen(Qt.NoPen)
        p.setBrush(Qt.white)
        p.drawEllipse(now, 4.6, 4.6)
        p.setBrush(QColor(gold))
        for i, value in enumerate(self.future, len(self.past)):
            radius = 4.6 if i == len(values) - 1 else 3.1
            p.drawEllipse(point(i, value), radius, radius)

        # Giờ địa phương, kể cả khi sáu mốc dự báo đi qua nửa đêm.
        for offset in (-12, -6, 0, 3, 6):
            stamp = self.stamp + timedelta(hours=offset)
            if offset > 0:
                if not self.future:
                    continue
                stamp = stamp.replace(minute=0)
            hours = (stamp - self.start).total_seconds() / 3600
            x = x0 + hours * (x1 - x0) / self.span_hours
            left = max(x0, x - 25)
            p.setPen(QColor(gold if offset > 0 else "#e1dfde"))
            align = Qt.AlignLeft if offset == -12 else Qt.AlignHCenter
            p.drawText(QRectF(left, y1+6, 50, 20), align, stamp.strftime("%H:%M"))
