"""Các biểu tượng vector vẽ bằng Qt, không cần font icon hoặc Internet."""
from PyQt5.QtCore import Qt, QPointF, QRectF
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QPolygonF


def pen(color, width):
    return QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def polygon(*points):
    return QPolygonF([QPointF(x, y) for x, y in points])


def device(p, key, angle):
    """Vẽ bên trong hình tròn bán kính 24, tâm (0, 0)."""
    p.setPen(Qt.NoPen)
    p.setBrush(Qt.white)
    if key == "light":
        p.drawEllipse(QRectF(-8, -10, 16, 16))
        p.drawRoundedRect(QRectF(-4.5, 1, 9, 7), 1.8, 1.8)
        p.setPen(pen("white", 2))
        p.drawLine(-3, 11, 3, 11)
        for _ in range(5):
            p.drawLine(12, -1, 14, -1)
            p.rotate(-45)
    elif key == "fan":
        p.rotate(angle)
        blade = QPainterPath(QPointF(0, -3))
        blade.cubicTo(-3, -13, 5, -17, 10, -12)
        blade.cubicTo(16, -6, 7, -7, 3, -2)
        blade.closeSubpath()
        for _ in range(4):
            p.drawPath(blade)
            p.rotate(90)
        p.drawEllipse(QPointF(0, 0), 2.6, 2.6)
    else:
        p.setPen(pen("white", 2.1))
        for _ in range(6):
            p.drawLine(0, 0, 0, -14)
            p.drawPolyline(polygon((-4, -11), (0, -7), (4, -11)))
            p.rotate(60)


def icon(kind, size):
    """Dùng lưới 32 đơn vị và tăng độ phân giải cho màn hình HiDPI."""
    pix = QPixmap(size * 2, size * 2)
    pix.setDevicePixelRatio(2)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 32, size / 32)
    p.setPen(Qt.NoPen)
    if kind == "power":
        p.setPen(pen("white", 2.8))
        p.drawArc(QRectF(5, 6, 22, 22), 126 * 16, 288 * 16)
        p.drawLine(16, 3, 16, 15)
    elif kind == "reload":
        p.setPen(pen("white", 2.5))
        p.drawArc(QRectF(5, 6, 21, 21), 40 * 16, 308 * 16)
        p.drawPolyline(polygon((25, 4), (25, 11), (18, 11)))
    else:
        weather(p, kind)
    p.end()
    return pix


def weather(p, kind):
    if "sun" in kind:
        p.save()
        p.translate(*((20, 11) if "cloud" in kind else (16, 16)))
        p.setBrush(QColor("#ffcb48"))
        p.drawEllipse(QPointF(), 6.8, 6.8)
        p.setPen(pen("#ffcb48", 1.6))
        for _ in range(8):
            p.drawLine(0, 9, 0, 11)
            p.rotate(45)
        p.restore()
    if "moon" in kind:
        p.setBrush(QColor("#ffe2a0"))
        moon, shade = QPainterPath(), QPainterPath()
        x, y = (20, 12) if "cloud" in kind else (16, 16)
        moon.addEllipse(QPointF(x, y), 10, 10)
        shade.addEllipse(QPointF(x + 5, y - 4), 9, 9)
        p.drawPath(moon.subtracted(shade))
    if kind not in ("sun", "moon"):
        p.setBrush(QColor("#fcfcff"))
        p.drawEllipse(QRectF(8, 9, 15, 15))
        p.drawRoundedRect(QRectF(2, 15, 27, 10), 5, 5)
        if kind == "rain":
            p.setPen(pen("#8ad5ff", 1.6))
            for x in (10, 16, 22):
                p.drawLine(x, 27, x - 1, 30)
        elif kind == "storm":
            p.setBrush(QColor("#ffbd45"))
            p.drawPolygon(polygon((17, 18), (12, 25), (16, 25), (14, 32), (21, 23), (17, 23)))
