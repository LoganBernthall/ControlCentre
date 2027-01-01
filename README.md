# Control Centre

A Linux desktop app for managing libvirt virtual machines, built with Python and PySide6.

## Features

- Shows running VMs as server icons, updating automatically
- Opens an SSH terminal and system information for each VM
- Updates all running VMs with one button (`apt` and `zypper`)
- Runs a containerised `htop` as a system monitor

## Project structure

```
control-centre/
├── app.py              Main window
├── VmInfo.py           Collects a VM's system information
├── VmSsh.py            Opens the SSH session
├── UpdateAll.py        Updates all running VMs
├── Containerfile       htop container image
├── res/images/
│   └── Server.svg      VM icon
└── scripts/linux/
    ├── SysDiscovery.sh
    ├── UpdateSystem.sh
    └── install.sh
```

## Requirements

### Host

- Python 3 with `venv`
- libvirt (`virsh`)
- Podman, `xterm`, `xdotool`, `libxcb-cursor0` (Debian/Ubuntu name) and an SSH client

### Each VM

- QEMU guest agent, with `guest-exec` allowed
- SSH server
- Bash

## Installation

```bash
sh scripts/linux/install.sh
podman build -t htop-monitor .
```

`scripts/linux/install.sh` creates the virtual environment and adds the launcher.

## Usage

```bash
source venv/bin/activate
python app.py
```

Click a VM to open its terminal and information window. Keep the mouse over the terminal while typing.

## Troubleshooting

| Problem | What to check |
|---|---|
| VM not listed | `virsh --connect qemu:///system list` |
| Guest agent unreachable | The agent is running and the VM has its channel |
| `guest-exec has been disabled` | Allow `guest-exec` and `guest-exec-status` in the agent's configuration |
| SSH fails | The SSH server is running and the firewall allows it |

## Security notes

`guest-exec` lets anyone who controls libvirt run commands as root inside a VM. Updates do not take a snapshot first.

## Limitations

- Windows VMs are listed, but scripts and updates are not supported
- VMs are not rebooted after updating

## Roadmap

- [ ] Snapshot all
- [X] Reboot all
- [ ] Shut down all
- [ ] Start all