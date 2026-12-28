"""Find a VM's IP address, ask for a username and open an SSH session."""
import re
import subprocess
import sys

vm = sys.argv[1]


def find_ip():
    # Ask the guest agent first, then libvirt's DHCP leases
    for source in ("agent", "lease"):
        result = subprocess.run(
            ["virsh", "--connect", "qemu:///system", "domifaddr", vm, "--source", source],
            capture_output=True, text=True, timeout=15)
        for ip in re.findall(r"ipv4\s+([\d.]+)/", result.stdout):
            if not ip.startswith("127."):
                return ip
    return None


ip = find_ip()
if ip:
    user = input(f"SSH username for {vm} ({ip}): ").strip()
    if user:
        subprocess.run(["ssh", "-l", user, ip])
else:
    print(f"Could not find an IP address for {vm}.")

input("\nSession ended. Press Enter to close the terminal.")