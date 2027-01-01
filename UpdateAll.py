"""Update every running VM, one at a time, through the QEMU guest agent."""
import base64
import json
import subprocess
import time
from pathlib import Path

SCRIPT = Path(__file__).parent / "scripts" / "linux" / "UpdateSystem.sh"
VIRSH = ["virsh", "--connect", "qemu:///system"]


def virsh(*args):
    result = subprocess.run(VIRSH + list(args), capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def agent(vm, command, **arguments):
    request = json.dumps({"execute": command, "arguments": arguments})
    return json.loads(virsh("qemu-agent-command", vm, request))["return"]


def update(vm):
    script = base64.b64encode(SCRIPT.read_bytes()).decode()
    pid = agent(vm, "guest-exec", path="/bin/bash", arg=["-s"],
                **{"input-data": script, "capture-output": True})["pid"]
    deadline = time.time() + 3600  # allow up to an hour per VM
    while time.time() < deadline:
        status = agent(vm, "guest-exec-status", pid=pid)
        if status["exited"]:
            return status
        time.sleep(3)
    raise RuntimeError("Still running after an hour. Check inside the VM.")


results = []
for vm in filter(None, virsh("list", "--state-running", "--name").splitlines()):
    print(f"Updating {vm} ...", flush=True)
    try:
        status = update(vm)
        if status.get("exitcode") == 0:
            result = "done"
        else:
            result = "FAILED"
        # Show the end of the output, which holds the summary or the error
        for key in ("out-data", "err-data"):
            text = base64.b64decode(status.get(key, "")).decode(errors="replace")
            print("\n".join(text.splitlines()[-8:]), flush=True)
    except Exception as error:
        result = "FAILED"
        print(error, flush=True)
    results.append(f"{vm}: {result}")
    print(f"{vm}: {result}\n", flush=True)

print("Finished.\n" + ("\n".join(results) or "No running VMs."))