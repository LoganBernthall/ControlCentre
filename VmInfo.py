"""Run SysDiscovery.sh inside a VM using the QEMU guest agent."""
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

SCRIPT = Path(__file__).parent / "scripts" / "linux" / "SysDiscovery.sh"


def agent(vm, command, **arguments):
    request = json.dumps({"execute": command, "arguments": arguments})
    result = subprocess.run(
        ["virsh", "--connect", "qemu:///system", "qemu-agent-command", vm, request],
        capture_output=True, text=True, timeout=15,
    )
    if result.returncode != 0:
        sys.exit(f"Could not reach the guest agent:\n{result.stderr.strip()}")
    return json.loads(result.stdout)["return"]


vm = sys.argv[1]
pid = agent(vm, "guest-exec", path="/bin/bash", arg=["-s"],
            **{"input-data": base64.b64encode(SCRIPT.read_bytes()).decode(),
               "capture-output": True})["pid"]

for _ in range(60):  # wait up to about 30 seconds
    status = agent(vm, "guest-exec-status", pid=pid)
    if status["exited"]:
        break
    time.sleep(0.5)
else:
    sys.exit("The script took too long to finish.")

for key in ("out-data", "err-data"):
    print(base64.b64decode(status.get(key, "")).decode(errors="replace"), end="")