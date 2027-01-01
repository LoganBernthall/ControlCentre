#!/bin/bash
# DEPRECATED: not currently used by Control Centre.
# RebootAll.py now reboots VMs from the host with "virsh reboot".
# Kept for rebooting a VM by hand (run as root inside the VM).

if command -v systemctl >/dev/null; then
    systemctl reboot
elif command -v reboot >/dev/null; then
    reboot
else
    shutdown -r now
fi