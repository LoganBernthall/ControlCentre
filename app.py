import os
import sys

# Embedding another program's window needs X11 (XWayland on a Wayland desktop)
os.environ["QT_QPA_PLATFORM"] = "xcb"

from PySide6.QtCore import QProcess, Qt, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QFrame, QGridLayout, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget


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


VM_COLUMNS = 4


def show_vm_window(name, parent):
    folder = os.path.dirname(os.path.abspath(__file__))
    dialog = QDialog(parent)
    dialog.setAttribute(Qt.WA_DeleteOnClose)
    dialog.setWindowTitle(name)
    dialog.resize(1100, 650)

    ssh_panel = make_panel("#000000")
    info = QPlainTextEdit("Collecting information...")
    info.setReadOnly(True)
    info.setStyleSheet("background-color: #b3161b; color: white; border: none;")

    layout = QGridLayout(dialog)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    layout.addWidget(ssh_panel, 0, 0)
    layout.addWidget(info, 0, 1)
    layout.setColumnStretch(0, 4)
    layout.setColumnStretch(1, 1)

    # System information, collected without freezing the window
    collector = QProcess(dialog)
    collector.setProcessChannelMode(QProcess.MergedChannels)
    collector.finished.connect(lambda: info.setPlainText(
        bytes(collector.readAll()).decode(errors="replace")))
    collector.start(sys.executable, [os.path.join(folder, "VmInfo.py"), name])

    dialog.show()

    # SSH session in an embedded terminal
    terminal = QProcess(dialog)
    ssh_panel.setAttribute(Qt.WA_NativeWindow)
    terminal.start("xterm", [
        "-into", str(int(ssh_panel.winId())),
        "-bg", "black", "-fg", "white",
        "-fa", "Monospace", "-fs", "10",
        "-e", sys.executable, os.path.join(folder, "VmSsh.py"), name,
    ])

    def fit():
        if terminal.state() == QProcess.Running:
            fit_terminal(terminal, ssh_panel)

    timer = QTimer(dialog)
    timer.timeout.connect(fit)
    timer.start(100)
    dialog.finished.connect(timer.stop)
    dialog.finished.connect(terminal.terminate)


def make_vm_card(name):
    card = QPushButton(name.replace("&", "&&"))
    card.setFixedHeight(110)
    card.setCursor(Qt.PointingHandCursor)
    card.setStyleSheet(
        "QPushButton { background-color: #18a303; color: white; border: none; }"
        "QPushButton:hover { background-color: #1fc204; }")
    card.clicked.connect(lambda: show_vm_window(name, card.window()))
    return card


def show_vms(grid, names):
    # Clear the old cards, then make one per running VM
    while grid.count():
        widget = grid.takeAt(0).widget()
        widget.hide()
        widget.deleteLater()
    for index, name in enumerate(names):
        grid.addWidget(make_vm_card(name), index // VM_COLUMNS, index % VM_COLUMNS)


def watch_vms(panel):
    grid = QGridLayout(panel)
    grid.setContentsMargins(24, 24, 24, 24)
    grid.setSpacing(24)
    grid.setAlignment(Qt.AlignTop)
    for column in range(VM_COLUMNS):
        grid.setColumnStretch(column, 1)

    virsh = QProcess(panel)
    shown = []

    def finished(exit_code, exit_status):
        if exit_code != 0:
            error = bytes(virsh.readAllStandardError()).decode(errors="replace")
            print("virsh failed:", error.strip(), file=sys.stderr)
            return
        output = bytes(virsh.readAllStandardOutput()).decode(errors="replace")
        names = sorted(line.strip() for line in output.splitlines() if line.strip())
        if names != shown:  # only redraw when something changes
            shown[:] = names
            show_vms(grid, names)

    def refresh():
        if virsh.state() == QProcess.NotRunning:
            virsh.start("virsh", ["--connect", "qemu:///system",
                                  "list", "--state-running", "--name"])

    virsh.finished.connect(finished)
    timer = QTimer(panel)
    timer.timeout.connect(refresh)
    timer.start(2000)
    refresh()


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

watch_vms(main_area)

window.show()
monitor = start_monitor(bottom_bar)

# Check the size ten times a second so the terminal follows window resizes
timer = QTimer()
timer.timeout.connect(lambda: fit_terminal(monitor, bottom_bar))
timer.start(100)

app.aboutToQuit.connect(monitor.terminate)
sys.exit(app.exec())