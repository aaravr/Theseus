"""One fresh rootless Podman container per gate (008 §3).

The runner enforces the deadline itself, independently of the output pipe,
kills and removes the container, and then checks that it is gone. Output is
size-bounded; only its digest leaves this module in a receipt.
"""

import hashlib
import json
import os
import pwd
import subprocess
import threading
import time
from dataclasses import dataclass, field

from . import pathguard

GATE_USER = "65534:65534"

# The complete environment inside a gate.
GATE_ENV = {
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "HOME": "/tmp",
    "LANG": "C.UTF-8",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONHASHSEED": "0",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
}

KILL_GRACE_SECONDS = 30
READ_CHUNK = 65536


@dataclass(frozen=True)
class Mounts:
    source: str
    policy: str
    manifest_dir: str


@dataclass
class GateResult:
    name: str
    launched: bool = False
    exit_code: int | None = None
    timed_out: bool = False
    overflow: bool = False
    removed: bool = False
    output_digest: str | None = None
    output_bytes: int = 0
    error: str | None = None
    seconds: float = 0.0
    output: bytes = field(default=b"", repr=False)  # bounded; never put in a receipt

    def evidence(self):
        return {
            "name": self.name, "launched": self.launched, "exit_code": self.exit_code,
            "timed_out": self.timed_out, "overflow": self.overflow, "removed": self.removed,
            "output_digest": self.output_digest, "output_bytes": self.output_bytes,
            "error": self.error, "seconds": round(self.seconds, 3),
        }


def podman():
    return pathguard.require_trusted_executable("podman")


def client_env():
    """The Podman client's own environment: the runner user's, nothing inherited."""
    uid = os.geteuid()
    return {
        "PATH": pathguard.SAFE_PATH,
        "HOME": pwd.getpwuid(uid).pw_dir,
        "XDG_RUNTIME_DIR": f"/run/user/{uid}",
        "LC_ALL": "C",
    }


def podman_run(*args, timeout=60):
    return subprocess.run(
        [podman(), *args], env=client_env(), cwd="/", stdin=subprocess.DEVNULL,
        capture_output=True, close_fds=True, timeout=timeout, check=False,
    )


def _bind(source, target):
    return f"type=bind,source={source},destination={target},ro=true,bind-propagation=rprivate"


def run_argv(name, image_id, limits, mounts, command):
    """The full `podman run` argv. The image ID comes before the command."""
    if "," in mounts.source + mounts.policy + mounts.manifest_dir:
        raise ValueError("mount paths must not contain commas")
    tmpfs = f"rw,nosuid,nodev,size={limits.tmpfs_mb}m,mode=1777"
    return [
        podman(), "run",
        "--name", name,
        "--pull=never",
        "--network=none",
        "--read-only",
        "--read-only-tmpfs=false",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        f"--user={GATE_USER}",
        f"--pids-limit={limits.pids}",
        f"--memory={limits.memory_mb}m",
        f"--memory-swap={limits.memory_mb}m",
        f"--cpus={limits.cpus}",
        f"--tmpfs=/tmp:{tmpfs}",
        f"--tmpfs=/scratch:{tmpfs}",
        "--mount", _bind(mounts.source, "/src"),
        "--mount", _bind(mounts.policy, "/policy"),
        "--mount", _bind(mounts.manifest_dir, "/manifest"),
        "--workdir=/src",
        "--http-proxy=false",
        "--image-volume=ignore",
        "--no-hosts",
        "--hostname=gate",
        "--ipc=private",
        "--cgroupns=private",
        "--detach-keys=",
        *[f"--env={key}={value}" for key, value in sorted(GATE_ENV.items())],
        image_id,
        *command,
    ]


def inspect_state(name):
    result = podman_run("inspect", "--type", "container", "--format", "{{json .State}}", name)
    if result.returncode != 0:
        return None
    return json.loads(result.stdout)


def remove_and_confirm(name):
    podman_run("rm", "--force", name, timeout=120)
    exists = podman_run("container", "exists", name)
    return exists.returncode == 1  # 0: still there; anything else: unknown


def kill(name):
    podman_run("kill", "--signal", "KILL", name)


def run_gate(name, argv, limits):
    """Run one gate container and always try to remove it."""
    result = GateResult(name=name)
    container = argv[argv.index("--name") + 1]
    digest = hashlib.sha256()
    kept = bytearray()
    stop = threading.Event()
    started = time.monotonic()
    try:
        process = subprocess.Popen(
            argv, env=client_env(), cwd="/", stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, close_fds=True,
        )
    except OSError as error:
        result.error = f"launch failed: {error}"
        result.removed = remove_and_confirm(container)
        return result

    def drain():
        while True:
            chunk = process.stdout.read1(READ_CHUNK)
            if not chunk:
                return
            digest.update(chunk)
            result.output_bytes += len(chunk)
            room = limits.output_bytes - len(kept)
            if room > 0:
                kept.extend(chunk[:room])
            if result.output_bytes > limits.output_bytes:
                result.overflow = True
                stop.set()

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    deadline = started + limits.deadline_seconds
    while process.poll() is None:
        if time.monotonic() >= deadline:
            result.timed_out = True
            break
        if stop.wait(timeout=0.1):
            break
    if process.poll() is None:
        kill(container)
        try:
            process.wait(timeout=KILL_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    reader.join(timeout=KILL_GRACE_SECONDS)
    result.seconds = time.monotonic() - started

    state = inspect_state(container)
    if state is None:
        result.error = f"container never created (podman exit {process.returncode})"
    else:
        result.launched = True
        if state.get("OOMKilled"):
            result.error = "killed: out of memory"
        elif state.get("Status") != "exited":
            result.error = f"container status {state.get('Status')!r}"
        else:
            result.exit_code = state.get("ExitCode")
            if not result.timed_out and not result.overflow and process.returncode != result.exit_code:
                result.error = (
                    f"podman exit {process.returncode} differs from container exit {result.exit_code}"
                )
    result.removed = remove_and_confirm(container)
    result.output_digest = digest.hexdigest()
    result.output = bytes(kept)
    return result
