import os
import sys

# Embedding another program's window needs X11 (XWayland on a Wayland desktop)
os.environ["QT_QPA_PLATFORM"] = "xcb"

from PySide6.QtCore import QProcess, Qt, QTimer
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QWidget


def make_panel(colour):
    panel = QFrame()
    panel.setStyleSheet(f"background-color: {colour};")
    return panel


def start_monitor(panel):
    panel.setAttribute(Qt.WA_NativeWindow)
    terminal = QProcess(panel)
    terminal.start("xterm", [
        "-into", str(int(panel.winId())),
        "-fa", "Monospace", "-fs", "10",
        "-e", "podman", "run", "--rm", "-it", "--pid=host",
        "--read-only", "--cap-drop=all", "htop-monitor",
    ])
    return terminal


def fit_terminal(terminal, panel):
    # xterm doesn't follow the panel's size by itself
    scale = panel.devicePixelRatioF()
    QProcess.startDetached("xdotool", [
        "search", "--all", "--pid", str(terminal.processId()), "--name", "",
        "windowsize", str(int(panel.width() * scale)), str(int(panel.height() * scale)),
    ])


app = QApplication(sys.argv)

window = QWidget()
window.setWindowTitle("Control Centre")
window.resize(1000, 700)

main_area = make_panel("#8e1d75")   # purple
bottom_bar = make_panel("#18a303")  # green
side_bar = make_panel("#729fcf")    # blue

grid = QGridLayout(window)
grid.setContentsMargins(0, 0, 0, 0)
grid.setSpacing(0)

# addWidget(widget, row, column, row_span, column_span)
grid.addWidget(main_area, 0, 0)
grid.addWidget(bottom_bar, 1, 0)
grid.addWidget(side_bar, 0, 1, 2, 1)  # spans both rows

# Relative sizes, matching your drawing
side_bar.setFixedWidth(160)
grid.setRowStretch(0, 65)
grid.setRowStretch(1, 35)

window.show()
monitor = start_monitor(bottom_bar)

# Check the size ten times a second so the terminal follows window resizes
timer = QTimer()
timer.timeout.connect(lambda: fit_terminal(monitor, bottom_bar))
timer.start(100)

app.aboutToQuit.connect(monitor.terminate)
sys.exit(app.exec())