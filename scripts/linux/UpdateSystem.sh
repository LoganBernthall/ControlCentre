#!/bin/bash
# Install all updates. Runs as root inside the VM.
export PATH="$PATH:/usr/sbin:/usr/bin:/sbin:/bin" LC_ALL=C
. /etc/os-release

if command -v apt-get >/dev/null; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update --error-on=any && apt-get -y -o Dpkg::Options::=--force-confold upgrade
elif command -v zypper >/dev/null; then
    action=update
    [ "$ID" = "opensuse-tumbleweed" ] && action=dup   # Tumbleweed upgrades with dup
    zypper --non-interactive refresh && zypper --non-interactive "$action"
    code=$?
    # 102 and 103 mean success, but a reboot or a second run is needed
    [ "$code" -eq 102 ] && echo "Reboot needed." && exit 0
    [ "$code" -eq 103 ] && echo "Package manager updated: run Update All again." && exit 0
    exit "$code"
else
    echo "Unsupported system: no apt or zypper found."
    exit 1
fi