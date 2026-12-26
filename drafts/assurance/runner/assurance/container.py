"""One fresh rootless Podman container per gate (008 §3).

Fail-closed rules this module enforces:
- the exit must be observed by the deadline; an exit seen after it is a timeout;
- output counts only if it was read to end-of-file without error, within the bound;
- the container's actual settings and image are checked from `podman inspect`;
- on every exit path, including interruption, the container is killed, the
  client reaped, the container removed, and its absence checked independently.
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

# The complete environment inside a gate. `--unsetenv-all` drops the image's
# defaults; Podman itself adds only these two.
GATE_ENV = {
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "HOME": "/tmp",
    "LANG": "C.UTF-8",
    "PYTHONHASHSEED": "0",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
}
PODMAN_ENV = {"container": "podman", "HOSTNAME": "gate"}
READ_ONLY_MOUNTS = ("/src", "/policy", "/manifest")

KILL_GRACE_SECONDS = 30
POLL_SECONDS = 0.05
READ_CHUNK = 65536


@dataclass(frozen=True)
class Mounts:
    source: str
    policy: str
    manifest_dir: str


@dataclass
class GateResult:
    name: str
    container: str = ""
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
        "--unsetenv-all",
        *[f"--env={key}={value}" for key, value in sorted(GATE_ENV.items())],
        image_id,
        *command,
    ]


def settings_problems(info, image_id, limits):
    """What `podman container inspect` shows that differs from the approved settings."""
    problems = []
    host = info.get("HostConfig") or {}
    config = info.get("Config") or {}

    def expect(label, actual, wanted):
        if actual != wanted:
            problems.append(f"{label}: expected {wanted!r}, found {actual!r}")

    expect("image", info.get("Image"), image_id)
    expect("user", config.get("User"), GATE_USER)
    expect("environment", sorted(config.get("Env") or []),
           sorted(f"{k}={v}" for k, v in {**GATE_ENV, **PODMAN_ENV}.items()))
    expect("network", host.get("NetworkMode"), "none")
    expect("read-only root", host.get("ReadonlyRootfs"), True)
    expect("pids limit", host.get("PidsLimit"), limits.pids)
    expect("memory", host.get("Memory"), limits.memory_mb * 1024 * 1024)
    if "no-new-privileges" not in (host.get("SecurityOpt") or []):
        problems.append("no-new-privileges not in effect")
    mounts = {m.get("Destination"): m for m in info.get("Mounts") or []}
    for target in READ_ONLY_MOUNTS:
        if target not in mounts or mounts[target].get("RW") is not False:
            problems.append(f"{target} is not mounted read-only")
    return problems


class _Output:
    """Drains the client's output; counts, hashes and keeps a bounded prefix."""

    def __init__(self, bound):
        self.bound = bound
        self.digest = hashlib.sha256()
        self.kept = bytearray()
        self.size = 0
        self.eof = False
        self.error = None
        self.overflow = threading.Event()

    def drain(self, pipe):
        try:
            while True:
                chunk = pipe.read1(READ_CHUNK)
                if not chunk:
                    self.eof = True
                    return
                self.digest.update(chunk)
                self.size += len(chunk)
                room = self.bound - len(self.kept)
                if room > 0:
                    self.kept.extend(chunk[:room])
                if self.size > self.bound:
                    self.overflow.set()
        except Exception as error:  # noqa: BLE001 - any read failure is recorded and fails the gate
            self.error = f"{type(error).__name__}: {error}"


def inspect(container):
    result = podman_run("container", "inspect", container)
    if result.returncode != 0:
        return None
    data = json.loads(result.stdout)
    if not isinstance(data, list) or len(data) != 1 or not isinstance(data[0], dict):
        raise ValueError("unexpected inspect output")
    return data[0]


def dispose(container, process):
    """Kill, reap, remove; True only if Podman then reports the container absent."""
    try:
        podman_run("kill", "--signal", "KILL", container, timeout=KILL_GRACE_SECONDS)
    except (OSError, subprocess.SubprocessError):
        pass
    if process is not None and process.poll() is None:
        try:
            process.wait(timeout=KILL_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            try:
                process.wait(timeout=KILL_GRACE_SECONDS)
            except subprocess.TimeoutExpired:
                pass
    try:
        podman_run("rm", "--force", container, timeout=120)
        return podman_run("container", "exists", container).returncode == 1
    except (OSError, subprocess.SubprocessError):
        return False


def _observe(result, process, output, limits, deadline):
    while True:
        now = time.monotonic()
        if process.poll() is not None:
            result.timed_out = now > deadline  # an exit seen late is not timely
            return
        if now >= deadline:
            result.timed_out = True
            return
        if output.overflow.wait(timeout=min(POLL_SECONDS, deadline - now)):
            return


def run_gate(name, argv, limits, image_id):
    """Run one gate container. The result is a PASS candidate only if every
    observation succeeded; anything uncertain is recorded as an error."""
    container = argv[argv.index("--name") + 1]
    result = GateResult(name=name, container=container)
    output = _Output(limits.output_bytes)
    started = time.monotonic()
    process = None
    interrupted = None
    try:
        process = subprocess.Popen(
            argv, env=client_env(), cwd="/", stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, close_fds=True,
        )
        reader = threading.Thread(target=output.drain, args=(process.stdout,), daemon=True)
        reader.start()
        _observe(result, process, output, limits, started + limits.deadline_seconds)
        if process.poll() is None:
            podman_run("kill", "--signal", "KILL", container, timeout=KILL_GRACE_SECONDS)
            process.wait(timeout=KILL_GRACE_SECONDS)
        reader.join(timeout=KILL_GRACE_SECONDS)
        result.overflow = output.overflow.is_set()
        if reader.is_alive():
            result.error = "output not fully observed: the pipe stayed open"
        elif output.error:
            result.error = f"output read failed: {output.error}"
        elif not output.eof:
            result.error = "output not read to end of file"
        info = inspect(container)
        if info is None:
            result.error = result.error or f"container never created (podman exit {process.returncode})"
        else:
            result.launched = True
            state = info.get("State") or {}
            problems = settings_problems(info, image_id, limits)
            if problems:
                result.error = result.error or "settings: " + "; ".join(problems)
            if state.get("OOMKilled"):
                result.error = result.error or "killed: out of memory"
            elif state.get("Status") != "exited":
                result.error = result.error or f"container status {state.get('Status')!r}"
            else:
                result.exit_code = state.get("ExitCode")
                if not (result.timed_out or result.overflow) and process.returncode != result.exit_code:
                    result.error = result.error or (
                        f"podman exit {process.returncode} differs from container exit {result.exit_code}")
    except BaseException as error:  # noqa: BLE001 - fail closed; interrupts are re-raised after disposal
        result.error = result.error or f"runner error: {type(error).__name__}: {error}"
        if not isinstance(error, Exception):
            interrupted = error
    finally:
        result.removed = dispose(container, process)
        result.seconds = time.monotonic() - started
        result.output_digest = output.digest.hexdigest()
        result.output_bytes = output.size
        result.output = bytes(output.kept)
    if interrupted is not None:
        raise interrupted
    return result
