"""Tương đương pyuic5 dashboard.ui -o ui_dashboard.py, không cần mở Designer."""
from io import StringIO
from pathlib import Path

from PyQt5 import uic

ROOT = Path(__file__).resolve().parent


def build():
    source = ROOT / "dashboard.ui"
    output = ROOT / "ui_dashboard.py"
    stream = StringIO()
    with source.open(encoding="utf-8") as file:
        uic.compileUi(file, stream)
    code = stream.getvalue().replace(str(source), source.name)
    if not output.exists() or output.read_text(encoding="utf-8") != code:
        output.write_text(code, encoding="utf-8")


if __name__ == "__main__":
    build()
    print("dashboard.ui -> ui_dashboard.py OK")
