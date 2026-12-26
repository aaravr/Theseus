"""008 §3-§4: container settings and the approved commands, as argv."""

import time

import pytest
from assurance import container, gates, policy
from assurance import materialise as m
from assurance.container import GateResult, _observe, _Output

LIMITS = policy.Limits(deadline_seconds=5, output_bytes=4096, pids=64, memory_mb=256,
                       cpus=1.0, tmpfs_mb=32)
MOUNTS = container.Mounts(source="/s/src", policy="/s/policy", manifest_dir="/s/manifest")
IMAGE = "a" * 64


@pytest.fixture
def argv(monkeypatch):
    monkeypatch.setattr(container, "podman", lambda: "/usr/bin/podman")
    return container.run_argv("theseus-gate-x-pytest", IMAGE, LIMITS, MOUNTS, ["python", "-c", "0"])


def test_required_settings_are_present(argv):
    for flag in ("--pull=never", "--network=none", "--read-only", "--cap-drop=ALL",
                 "--security-opt=no-new-privileges", "--user=65534:65534", "--pids-limit=64",
                 "--memory=256m", "--cpus=1.0", "--http-proxy=false", "--image-volume=ignore",
                 "--read-only-tmpfs=false", "--unsetenv-all", "--no-hosts", "--memory-swap=256m"):
        assert flag in argv, flag
    assert argv[argv.index(IMAGE) + 1:] == ["python", "-c", "0"]


def test_mounts_are_read_only_and_only_these(argv):
    mounts = [argv[i + 1] for i, a in enumerate(argv) if a == "--mount"]
    assert mounts == [
        "type=bind,source=/s/src,destination=/src,ro=true,bind-propagation=rprivate",
        "type=bind,source=/s/policy,destination=/policy,ro=true,bind-propagation=rprivate",
        "type=bind,source=/s/manifest,destination=/manifest,ro=true,bind-propagation=rprivate",
    ]
    assert [a for a in argv if a.startswith("--tmpfs=")] == [
        "--tmpfs=/tmp:rw,nosuid,nodev,size=32m,mode=1777",
        "--tmpfs=/scratch:rw,nosuid,nodev,size=32m,mode=1777",
    ]


def test_environment_is_exactly_the_allowlist(argv):
    env = [a[len("--env="):] for a in argv if a.startswith("--env=")]
    assert env == [f"{k}={v}" for k, v in sorted(container.GATE_ENV.items())]


def test_forbidden_options_are_absent(argv):
    head = argv[:argv.index(IMAGE)]
    for bad in ("--privileged", "--cap-add", "--device", "-v", "--volume", "--env-host",
                "--preserve-fds", "--env-file", "--secret", "--userns=host", "--pid=host",
                "--ipc=host", "--uts=host", "--security-opt=seccomp=unconfined", "--rm"):
        assert not any(a == bad or a.startswith(bad + "=") for a in head), bad


def test_commas_in_mount_paths_are_refused(monkeypatch):
    monkeypatch.setattr(container, "podman", lambda: "/usr/bin/podman")
    bad = container.Mounts(source="/s/src,destination=/etc", policy="/p", manifest_dir="/m")
    with pytest.raises(ValueError):
        container.run_argv("n", IMAGE, LIMITS, bad, ["true"])


def manifest(*paths):
    return m.Manifest(tuple(m.Entry(mode, "0" * 40, path, 0) for path, mode in paths))


def test_pytest_command_ignores_candidate_configuration():
    gate = policy.Gate("pytest", "pytest", test_roots=("tests",))
    assert gates.command(gate, manifest()) == [
        "python", "-I", "-B", "-m", "pytest", "-c", "/policy/pytest.ini", "--rootdir=/src",
        "--noconftest", "-p", "no:cacheprovider", "/src/tests",
    ]


def test_ruff_names_files_explicitly_including_ignored_ones():
    gate = policy.Gate("ruff", "ruff", select=("F",), suffixes=(".py",))
    files = manifest(("pkg/sub/bad.py", m.REGULAR), ("pkg/sub/.ignore", m.REGULAR),
                     (".gitignore", m.REGULAR), ("tool.py", m.EXECUTABLE), ("link.py", m.SYMLINK))
    argv = gates.command(gate, files)
    assert argv[:argv.index("--") + 1] == [
        "ruff", "check", "--isolated", "--no-respect-gitignore", "--no-cache", "--ignore-noqa",
        "--output-format", "concise", "--select", "F", "--",
    ]
    assert argv[argv.index("--") + 1:] == ["/src/pkg/sub/bad.py", "/src/tool.py"]


def test_ruff_with_no_files_is_refused_not_discovered():
    gate = policy.Gate("ruff", "ruff", select=("F",), suffixes=(".py",))
    with pytest.raises(policy.GateConfigError):
        gates.command(gate, manifest(("README.md", m.REGULAR)))


def test_secret_scan_walks_the_manifest():
    assert gates.command(policy.Gate("secret-scan", "secret_scan"), manifest()) == [
        "python", "-I", "-B", "/policy/secret_scan.py", "/manifest/source.json", "/src",
    ]


def good_inspect():
    return {
        "Image": IMAGE,
        "Config": {"User": container.GATE_USER,
                   "Env": [f"{k}={v}" for k, v in {**container.GATE_ENV, **container.PODMAN_ENV}.items()]},
        "HostConfig": {"NetworkMode": "none", "ReadonlyRootfs": True, "PidsLimit": 64,
                       "Memory": 256 * 1024 * 1024, "SecurityOpt": ["no-new-privileges"]},
        "Mounts": [{"Destination": d, "RW": False} for d in container.READ_ONLY_MOUNTS],
    }


def test_inspected_settings_match():
    assert container.settings_problems(good_inspect(), IMAGE, LIMITS) == []


@pytest.mark.parametrize("change, label", [
    (lambda i: i.update(Image="b" * 64), "image"),
    (lambda i: i["Config"].update(User="0:0"), "user"),
    (lambda i: i["Config"]["Env"].append("PYTHON_VERSION=3.12.11"), "environment"),
    (lambda i: i["Config"].update(Env=[e.replace("C.UTF-8", "C") for e in i["Config"]["Env"]]), "environment"),
    (lambda i: i["HostConfig"].update(NetworkMode="slirp4netns"), "network"),
    (lambda i: i["HostConfig"].update(ReadonlyRootfs=False), "read-only root"),
    (lambda i: i["HostConfig"].update(PidsLimit=0), "pids limit"),
    (lambda i: i["HostConfig"].update(Memory=0), "memory"),
    (lambda i: i["HostConfig"].update(SecurityOpt=[]), "no-new-privileges"),
    (lambda i: i["Mounts"][0].update(RW=True), "/src is not mounted read-only"),
    (lambda i: i["Mounts"].pop(), "/manifest is not mounted read-only"),
])
def test_each_inspected_difference_is_reported(change, label):
    info = good_inspect()
    change(info)
    problems = container.settings_problems(info, IMAGE, LIMITS)
    assert len(problems) == 1 and label in problems[0], problems


class FakeProcess:
    def __init__(self, exits_at):
        self.exits_at = exits_at

    def poll(self):
        return 0 if time.monotonic() >= self.exits_at else None


def test_exit_seen_after_the_deadline_is_a_timeout():
    now = time.monotonic()
    result = GateResult("g")
    _observe(result, FakeProcess(now - 1), _Output(10), LIMITS, now - 0.5)
    assert result.timed_out is True
    result = GateResult("g")
    _observe(result, FakeProcess(now - 1), _Output(10), LIMITS, now + 5)
    assert result.timed_out is False
