import os
import sys

# Embedding another program's window needs X11 (XWayland on a Wayland desktop)
os.environ["QT_QPA_PLATFORM"] = "xcb"

from PySide6.QtCore import QProcess, QSize, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QDialog, QFrame, QGridLayout, QLabel, QMessageBox, QPushButton, QPlainTextEdit, QSizePolicy, QToolButton, QVBoxLayout, QWidget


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
    info.setStyleSheet("background-color: #1e293b; color: white; border: none;")

    layout = QGridLayout(dialog)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    layout.addWidget(ssh_panel, 0, 0)
    # Right-hand column: a title with the system information below it
    title = QLabel("System Information")  # placeholder title
    title.setAlignment(Qt.AlignCenter)
    title.setStyleSheet(
        "background-color: #0f766e; color: white;"
        "font-size: 16px; font-weight: bold; padding: 10px;")

    right_column = QVBoxLayout()
    right_column.setSpacing(0)
    right_column.addWidget(title)
    right_column.addWidget(info)
    layout.addLayout(right_column, 0, 1)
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
    icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "res", "images", "Server.svg")
    card = QToolButton()
    card.setText(name.replace("&", "&&"))
    card.setIcon(QIcon(icon))
    card.setIconSize(QSize(72, 72))
    card.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
    card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    card.setFixedHeight(110)
    card.setCursor(Qt.PointingHandCursor)
    card.setStyleSheet(
        "QToolButton { background: transparent; color: white; border: none; }"
        "QToolButton:hover { background-color: #0f766e; border-radius: 6px; }")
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
    grid.setContentsMargins(24, 8, 24, 24)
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


def update_all(button):
    window = button.window()
    answer = QMessageBox.question(
        window, "Update All",
        "Install updates on all running VMs?\nNo snapshot is taken first.")
    if answer != QMessageBox.Yes:
        return

    dialog = QDialog(window)
    dialog.setWindowTitle("Update All")
    dialog.resize(700, 450)
    log = QPlainTextEdit()
    log.setReadOnly(True)
    QVBoxLayout(dialog).addWidget(log)

    # Owned by the main window, so closing the log doesn't stop the run
    process = QProcess(window)
    process.setProcessChannelMode(QProcess.MergedChannels)
    process.readyReadStandardOutput.connect(lambda: log.appendPlainText(
        bytes(process.readAllStandardOutput()).decode(errors="replace").rstrip()))
    process.finished.connect(lambda: (button.setEnabled(True), dialog.show()))

    button.setEnabled(False)  # stops a second run starting on top of this one
    folder = os.path.dirname(os.path.abspath(__file__))
    process.start(sys.executable, ["-u", os.path.join(folder, "UpdateAll.py")])
    dialog.show()

def reboot_all(button):
    window = button.window()
    answer = QMessageBox.question(
        window, "Reboot All",
        "Reboot VMs?")
    if answer != QMessageBox.Yes:
        return

    dialog = QDialog(window)
    dialog.setWindowTitle("Reboot All")
    dialog.resize(700, 450)
    log = QPlainTextEdit()
    log.setReadOnly(True)
    QVBoxLayout(dialog).addWidget(log)

    # Owned by the main window, so closing the log doesn't stop the run
    process = QProcess(window)
    process.setProcessChannelMode(QProcess.MergedChannels)
    process.readyReadStandardOutput.connect(lambda: log.appendPlainText(
        bytes(process.readAllStandardOutput()).decode(errors="replace").rstrip()))
    process.finished.connect(lambda: (button.setEnabled(True), dialog.show()))

    button.setEnabled(False)  # stops a second run starting on top of this one
    folder = os.path.dirname(os.path.abspath(__file__))
    process.start(sys.executable, ["-u", os.path.join(folder, "RebootAll.py")])
    dialog.show()

def shutdown_all(button):
    window = button.window()
    answer = QMessageBox.question(
        window, "Shutdown All",
        "Shutdown VMs?")
    if answer != QMessageBox.Yes:
        return

    dialog = QDialog(window)
    dialog.setWindowTitle("Shutdown All")
    dialog.resize(700, 450)
    log = QPlainTextEdit()
    log.setReadOnly(True)
    QVBoxLayout(dialog).addWidget(log)

    # Owned by the main window, so closing the log doesn't stop the run
    process = QProcess(window)
    process.setProcessChannelMode(QProcess.MergedChannels)
    process.readyReadStandardOutput.connect(lambda: log.appendPlainText(
        bytes(process.readAllStandardOutput()).decode(errors="replace").rstrip()))
    process.finished.connect(lambda: (button.setEnabled(True), dialog.show()))

    button.setEnabled(False)  # stops a second run starting on top of this one
    folder = os.path.dirname(os.path.abspath(__file__))
    process.start(sys.executable, ["-u", os.path.join(folder, "ShutdownAll.py")])
    dialog.show()

app = QApplication(sys.argv)

window = QWidget()
window.setWindowTitle("Control Centre")
window.resize(1000, 700)

main_area = make_panel("#1e293b")   # deep slate
bottom_bar = make_panel("#000000")  # black
side_bar = make_panel("#334155")    # lighter slate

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

# Title at the top of the blue column
side_title = QLabel("Group Commands")  # placeholder title
side_title.setAlignment(Qt.AlignCenter)
side_title.setStyleSheet("color: white; font-size: 16px; font-weight: bold; padding: 10px 0;")

side_layout = QVBoxLayout(side_bar)
side_layout.setContentsMargins(4, 0, 4, 4)
side_layout.addWidget(side_title)

update_button = QPushButton("Update All")
update_button.setStyleSheet(
    "QPushButton { background-color: #0f766e; color: white; border: none;"
    " border-radius: 4px; padding: 8px; }"
    "QPushButton:hover { background-color: #0d9488; }"
    "QPushButton:disabled { background-color: #475569; }")
update_button.clicked.connect(lambda: update_all(update_button))
side_layout.addWidget(update_button)
#side_layout.addStretch()  # keeps the title (and later buttons) at the top

reboot_button = QPushButton("Reboot All")
reboot_button.setStyleSheet(
    "QPushButton { background-color: #0f766e; color: white; border: none;"
    " border-radius: 4px; padding: 8px; }"
    "QPushButton:hover { background-color: #0d9488; }"
    "QPushButton:disabled { background-color: #475569; }")
reboot_button.clicked.connect(lambda: reboot_all(reboot_button))
side_layout.addWidget(reboot_button)
#side_layout.addStretch()

shutdown_button = QPushButton("Shutdown All")
shutdown_button.setStyleSheet(
    "QPushButton { background-color: #0f766e; color: white; border: none;"
    " border-radius: 4px; padding: 8px; }"
    "QPushButton:hover { background-color: #0d9488; }"
    "QPushButton:disabled { background-color: #475569; }")
shutdown_button.clicked.connect(lambda: shutdown_all(shutdown_button))
side_layout.addWidget(shutdown_button)
side_layout.addStretch()

# Title above the VM boxes
vm_title = QLabel("Virtual Machines")  # placeholder title
vm_title.setAlignment(Qt.AlignCenter)
vm_title.setStyleSheet("color: white; font-size: 16px; font-weight: bold; padding: 10px;")

vm_area = QWidget()  # holds the boxes, below the title
main_layout = QVBoxLayout(main_area)
main_layout.setContentsMargins(0, 0, 0, 0)
main_layout.setSpacing(0)
main_layout.addWidget(vm_title)
main_layout.addWidget(vm_area, 1)

watch_vms(vm_area)

window.show()
monitor = start_monitor(bottom_bar)

# Check the size ten times a second so the terminal follows window resizes
timer = QTimer()
timer.timeout.connect(lambda: fit_terminal(monitor, bottom_bar))
timer.start(100)

app.aboutToQuit.connect(monitor.terminate)
sys.exit(app.exec())