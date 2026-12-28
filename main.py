"""SmartNest • mô phỏng điều khiển ba thiết bị trên máy tính."""
import sys
from datetime import datetime, timedelta
from threading import Thread

from PyQt5.QtCore import Qt, QTimer, QSize, QRectF, pyqtSignal
from PyQt5.QtGui import QPainter, QPixmap, QLinearGradient, QColor, QIcon, QFont, QPainterPath
from PyQt5.QtWidgets import QApplication, QWidget

from build_ui import build, ROOT
from icons import icon
from room import Room, NAMES
from lstm import Forecaster, HISTORY
from weather import VN, read_saved, forecast

# Tự đồng bộ file Python từ dashboard.ui trước khi nạp lớp giao diện.
build()
from ui_dashboard import Ui_Dashboard


def degrees(value):
    return f"{value:.1f} °C".replace(".", ",")


class Dashboard(QWidget, Ui_Dashboard):
    received = pyqtSignal(object)

    def __init__(self, online=True):
        super().__init__()
        self.setupUi(self)
        self.setStyleSheet((ROOT / "style.qss").read_text(encoding="utf-8"))
        self.wallpaper = QPixmap(str(ROOT / "assets/room.png"))
        self.soft = self.wallpaper.scaledToWidth(34, Qt.SmoothTransformation)
        logo = QPixmap(str(ROOT / "assets/smartnest.png"))
        self.setWindowIcon(QIcon(logo))
        # Hiển thị logo ở kích thước 50 px với độ phân giải gấp đôi.
        mark = logo.scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        mark.setDevicePixelRatio(2)
        self.logo.setPixmap(mark)
        self.logo.setAccessibleName("Logo SmartNest")
        self.off.setIcon(QIcon(icon("power", 20)))
        self.off.setIconSize(QSize(18, 18))
        self.reload.setFixedSize(30, 30)
        self.reload.setIcon(QIcon(icon("reload", 20)))
        self.reload.setIconSize(QSize(18, 18))
        self.off.setCursor(Qt.PointingHandCursor)
        self.reload.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFocus()

        self.room = Room()
        self.model = Forecaster()
        self.buttons = {"light": self.light, "fan": self.fan, "ac": self.ac}
        for key, button in self.buttons.items():
            button.setText(NAMES[key])
            button.setAccessibleName(NAMES[key])
            button.setChecked(self.room.state[key])
            button.clicked.connect(lambda checked, k=key: self.change(k, checked))
        self.off.clicked.connect(self.all_off)
        self.update_room()

        self.conditions = read_saved()
        self.last_sync = None
        self.poll = QTimer(self)
        self.poll.setTimerType(Qt.PreciseTimer)
        self.poll.setInterval(60_000)
        self.poll.timeout.connect(self.refresh)
        self.received.connect(self.show_weather)
        self.reload.clicked.connect(self.refresh)
        self.show_weather(None)
        self.show_time()
        self.timer(1000, self.show_time)
        self.timer(40, self.fan.rotate)
        if online:
            self.poll.start()
            self.refresh()

    def timer(self, milliseconds, callback):
        timer = QTimer(self)
        timer.timeout.connect(callback)
        timer.start(milliseconds)

    def change(self, key, on):
        self.room.state[key] = on
        self.update_room()

    def all_off(self):
        for key, button in self.buttons.items():
            self.room.state[key] = False
            button.setChecked(False)
        self.update_room()

    def update_room(self):
        count = sum(self.room.state.values())
        self.total.setText(f"{count}/3 thiết bị đang bật   ·   {self.room.watts} W")
        self.off.setEnabled(count > 0)

    def show_time(self):
        now = datetime.now(VN)
        days = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"]
        self.clock.setText(f"{days[now.weekday()]}, {now:%d/%m}     {now:%H:%M}")

    def refresh(self):
        if not self.reload.isEnabled():
            return
        self.reload.setEnabled(False)
        if self.poll.isActive():
            self.poll.start()  # Nếu vừa bấm làm mới, chờ đủ một phút cho lượt tự động kế.
        if self.last_sync is None:
            self.status_line("Đang đồng bộ…")

        def fetch():
            try:
                weather = forecast()
            except (OSError, KeyError, ValueError, TypeError, OverflowError):
                weather = None
            try:
                self.received.emit(weather)
            except RuntimeError:
                return  # Đã đóng cửa sổ trong lúc đợi mạng.

        # Chỉ tải dữ liệu ở luồng nền. Qt cập nhật các widget trên luồng chính.
        Thread(target=fetch, daemon=True).start()

    def status_line(self, note=""):
        now = datetime.now(VN)

        def clock(stamp, fmt):
            if stamp is None:
                return "—"
            if stamp.date() != now.date():
                fmt += " %d/%m"
            return stamp.strftime(fmt)

        stamp = self.conditions.stamp if self.conditions else None
        measured = clock(stamp, "%H:%M")
        synced = clock(self.last_sync, "%H:%M:%S")
        text = f"Đo lúc {measured}"
        self.foot.setText(text + (f"    ·    {note}" if note else ""))

    def show_weather(self, data):
        self.reload.setEnabled(True)
        if data is not None:
            self.last_sync = datetime.now(VN)
            self.conditions = data
        w = self.conditions
        if w is None:
            self.status_line("Chưa có dữ liệu")
            self.outdoor.setText("—")
            self.inside.setText("—")
            self.predicted.setText("—")
            self.description.setText("Chưa tải được số đo")
            self.humidity.setText("Thử nút cập nhật")
            return

        stamp, temperature, humidity = w.observations[-1]
        self.outdoor.setText(f"{temperature:.0f}°")
        self.symbol.setPixmap(icon(w.symbol, 66))
        self.description.setText(w.description)
        self.humidity.setText(f"Độ ẩm  {humidity:.0f}%")
        self.inside.setText(degrees(temperature))
        note = ""
        if data is None:
            note = "Bản lưu"
        elif self.last_sync - stamp > timedelta(minutes=90):
            note = "Dữ liệu cũ"
        self.status_line(note)

        # Thiếu lịch sử thì vẫn hiển thị số đo mới, không tự điền giá trị giả.
        future = []
        if len(w.samples) == HISTORY:
            future = self.model.predict(w.samples)
            end = w.samples[-1][0] + timedelta(hours=len(future))
            self.predicted.setText(degrees(future[-1]))
            self.forecastTitle.setText(f"Dự báo {end:%H:%M}  ·  {end:%d/%m}")
        else:
            self.predicted.setText("—")
            self.forecastTitle.setText("Chưa đủ dữ liệu")
        self.plot.set_data(w.observations, future)
        self.predicted.setToolTip("Rê chuột trên đồ thị để xem từng giờ")

    def resizeEvent(self, event):
        compact = self.height() < 615 or self.width() < 920
        x, y = (25, 13) if compact else (44, 24)
        self.rootLayout.setContentsMargins(x, y, x, y)
        self.rootLayout.setSpacing(9 if compact else 16)
        for b in self.buttons.values():
            b.setFixedHeight(max(126, min(164, round(self.height() * 0.217))))
        for panel in [self.weather, self.graph]:
            panel.setFixedHeight(max(191, min(250, round(self.height() * 0.33))))
            if compact:
                panel.layout().setContentsMargins(16, 11, 16, 11)
            else:
                panel.layout().setContentsMargins(22, 17, 22, 16)
        super().resizeEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor("#342820"))
        if not self.wallpaper.isNull():
            # Cắt phần thừa từ tâm để ảnh nền không bị kéo méo.
            w, h = self.wallpaper.width(), self.wallpaper.height()
            scale = max(self.width()/w, self.height()/h)
            crop = self.wallpaper.rect()
            crop.setSize(QSize(round(self.width()/scale), round(self.height()/scale)))
            crop.moveCenter(self.wallpaper.rect().center())
            p.drawPixmap(self.rect(), self.wallpaper, crop)
            # Nền mờ trong các ô giúp chữ luôn rõ khi đổi kích thước cửa sổ.
            clip = QPainterPath()
            for card in [*self.buttons.values(), self.weather, self.graph]:
                clip.addRoundedRect(QRectF(card.geometry()).adjusted(1, 1, -1, -1), 21, 21)
            p.save()
            p.setClipPath(clip)
            k = self.soft.width() / w
            src = QRectF(crop.x()*k, crop.y()*k, crop.width()*k, crop.height()*k)
            p.drawPixmap(QRectF(self.rect()), self.soft, src)
            p.restore()
        shade = QLinearGradient(0, 0, 0, self.height())
        for pos, alpha in [(0, 140), (0.25, 24), (0.58, 57), (1, 175)]:
            shade.setColorAt(pos, QColor(12, 9, 7, alpha))
        p.fillRect(self.rect(), shade)


def application():
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI" if sys.platform == "win32" else "Inter"))
    return app


if __name__ == "__main__":
    app = application()
    window = Dashboard(online="--offline" not in sys.argv)
    screen = app.primaryScreen().availableGeometry()
    window.resize(min(1040, screen.width()-30), min(680, screen.height()-55))
    window.show()
    sys.exit(app.exec_())

