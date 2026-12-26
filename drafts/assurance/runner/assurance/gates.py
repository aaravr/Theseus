"""The approved in-container commands (008 §4). Policy chooses parameters only.

Inside every gate: /src is the candidate (read-only), /policy the policy
snapshot (read-only), /manifest/source.json the candidate manifest
(read-only). Candidate configuration files have no effect on any command.
"""

from . import materialise
from .policy import GateConfigError

SOURCE = "/src"
POLICY = "/policy"
MANIFEST = "/manifest/source.json"


def pytest_command(gate):
    return [
        "python", "-I", "-B", "-m", "pytest",
        "-c", f"{POLICY}/pytest.ini",
        f"--rootdir={SOURCE}",
        "--noconftest",
        "-p", "no:cacheprovider",
        *[f"{SOURCE}/{root}" for root in gate.test_roots],
    ]


def ruff_command(gate, manifest):
    files = [
        f"{SOURCE}/{entry.path}"
        for entry in manifest.entries
        if entry.mode in (materialise.REGULAR, materialise.EXECUTABLE)
        and any(entry.path.endswith(suffix) for suffix in gate.suffixes)
    ]
    if not files:
        # Ruff given no paths would discover files itself; refuse instead.
        raise GateConfigError(f"{gate.name}: no files match {list(gate.suffixes)}")
    return [
        "ruff", "check",
        "--isolated",
        "--no-respect-gitignore",
        "--no-cache",
        "--ignore-noqa",
        "--output-format", "concise",
        "--select", ",".join(gate.select),
        "--",
        *files,
    ]


def secret_scan_command():
    return ["python", "-I", "-B", f"{POLICY}/secret_scan.py", MANIFEST, SOURCE]


def command(gate, manifest):
    if gate.kind == "pytest":
        return pytest_command(gate)
    if gate.kind == "ruff":
        return ruff_command(gate, manifest)
    if gate.kind == "secret_scan":
        return secret_scan_command()
    raise GateConfigError(f"unknown gate kind {gate.kind!r}")
