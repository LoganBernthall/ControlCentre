"""Reboot every running VM, one at a time, and check each one comes back."""
import base64
import json
import subprocess
import time

VIRSH = ["virsh", "--connect", "qemu:///system"]


def virsh(*args):
    result = subprocess.run(VIRSH + list(args), capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def agent(vm, command, **arguments):
    request = json.dumps({"execute": command, "arguments": arguments})
    return json.loads(virsh("qemu-agent-command", vm, request))["return"]


def boot_id(vm):
    # This ID changes every time the VM boots
    pid = agent(vm, "guest-exec", path="/bin/cat",
                arg=["/proc/sys/kernel/random/boot_id"],
                **{"capture-output": True})["pid"]
    time.sleep(1)
    status = agent(vm, "guest-exec-status", pid=pid)
    if not status.get("out-data"):
        raise RuntimeError("Could not read the boot ID.")
    return base64.b64decode(status["out-data"]).decode().strip()


def reboot(vm):
    before = boot_id(vm)
    try:
        virsh("reboot", vm, "--mode", "agent")
    except RuntimeError:
        pass  # the agent may disconnect before replying

    deadline = time.time() + 180
    while time.time() < deadline:
        time.sleep(5)
        try:
            if boot_id(vm) != before:
                return True
        except RuntimeError:
            pass  # still rebooting
    return False


results = []
for vm in filter(None, virsh("list", "--state-running", "--name").splitlines()):
    print(f"Rebooting {vm} ...", flush=True)
    try:
        result = "done" if reboot(vm) else "FAILED"
    except Exception as error:
        result = "FAILED"
        print(error, flush=True)
    results.append(f"{vm}: {result}")
    print(f"{vm}: {result}\n", flush=True)

print("Finished.\n" + ("\n".join(results) or "No running VMs."))