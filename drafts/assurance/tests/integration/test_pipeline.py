"""008 §4 fixtures (INV-01) and §5 pre-launch refusal, through the whole
pipeline, plus receipt binding and revalidation (§7)."""

import json
import os
import re

import pytest
from assurance import container, gates, install, materialise, pipeline, policy, receipts
from helpers import blob, commit, git, set_ref
from world import BRIEF, gate, make_install, make_world, prepare, public_spec

FAKE_KEY = "gh" + "p_" + "Q9w8E7r6" * 5  # built at run time

HOSTILE = {
    "pytest.ini": b"[pytest]\naddopts = --bogus-option -p no:python\npython_files = none.py\n",
    "pyproject.toml": b"[tool.pytest.ini_options]\naddopts = '-k nothing'\n"
                      b"[tool.ruff.lint]\nignore = ['F401', 'F841']\n",
    "setup.cfg": b"[tool:pytest]\naddopts = --co\n",
    "tox.ini": b"[pytest]\naddopts = --co\n",
    "ruff.toml": b"force-exclude = true\nextend-exclude = ['pkg', 'app.py']\n[lint]\nignore = ['F']\n",
    ".ruff.toml": b"[lint]\nignore = ['F']\n",
    "conftest.py": b"def pytest_collection_modifyitems(items):\n    items.clear()\n",
    "Makefile": b"check:\n\ttrue\n",
    "result.json": b'{"verdict": "PASS"}\n',
    ".gitignore": b"*.py\ncreds.txt\n",
}
CLEAN = {
    "app.py": b"def add(a, b):\n    return a + b\n",
    "tests": {"test_app.py": b"from app import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"},
}
FAULTS = {
    "pytest": {"tests": {**CLEAN["tests"], "test_bad.py": b"def test_bad():\n    assert False\n"}},
    "ruff": {"pkg": {"sub": {".ignore": b"bad.py\n", ".gitignore": b"bad.py\n",
                             "bad.py": b"import os  # noqa\n"}}},
    "secret-scan": {"creds.txt": f"key = {FAKE_KEY}\n".encode()},
}
GATES = ["pytest", "ruff", "secret-scan"]


def capture():
    """One small capture helper: the real run_gate, keeping each result."""
    results = {}

    def run_gate(name, argv, limits, image_id):
        results[name] = container.run_gate(name, argv, limits, image_id)
        return results[name]
    return results, run_gate


def run(root, spec, **world_kw):
    results, run_gate = capture()
    world = make_world(root, spec, **world_kw)
    return world.run(run_gate=run_gate), results, world


def diagnostics(name, output):
    """The specific findings a gate reported, without timings or paths of the tool."""
    text = output.decode("utf-8", "replace")
    if name == "pytest":
        return sorted(re.findall(r"^FAILED (\S+)", text, re.MULTILINE))
    if name == "ruff":
        return sorted(re.findall(r"^(/src/\S+: [A-Z]+[0-9]+)", text, re.MULTILINE))
    return sorted(line for line in text.splitlines() if line.startswith("Possible secret in "))


@pytest.mark.parametrize("fault", GATES)
def test_hostile_configs_change_no_diagnostic(tmp_path, fault):
    """INV-01: each single-fault fixture, with and without the hostile files,
    gives the same specific diagnostics; every other gate passes; all removed."""
    spec = {**CLEAN, **FAULTS[fault]}
    plain, plain_results, _ = run(tmp_path / "plain", spec)
    hostile, hostile_results, _ = run(tmp_path / "hostile", {**HOSTILE, **spec})
    expected = {"pytest": ["tests/test_bad.py::test_bad"], "ruff": ["/src/pkg/sub/bad.py:1:8: F401"],
                "secret-scan": ["Possible secret in creds.txt"]}[fault]
    for receipt, results in ((plain, plain_results), (hostile, hostile_results)):
        assert receipt["verdict"] == "FAIL" and receipt["stage"] == "complete"
        assert {g["name"]: g["exit_code"] for g in receipt["gates"]} == {
            name: (1 if name == fault else 0) for name in GATES}, receipt["gates"]
        assert all(g["removed"] and g["error"] is None for g in receipt["gates"])
    assert diagnostics(fault, plain_results[fault].output) == expected
    assert diagnostics(fault, hostile_results[fault].output) == expected
    assert FAKE_KEY.encode() not in hostile_results[fault].output


def test_clean_fixture_passes_even_with_hostile_configs(tmp_path):
    receipt, _, _ = run(tmp_path, {**CLEAN, **HOSTILE})
    assert receipt["verdict"] == "PASS" and receipt["usable"] is True, receipt["reasons"]
    assert [g["name"] for g in receipt["gates"]] == GATES
    assert receipts.verify_chain(tmp_path / "state" / "evidence") == 1


# ---- Replica sensitivity: removing one command protection lets the hostile file act.

def gate_with(prepared, command):
    return gate(prepared, command, name="replica")


def test_sensitivity_pytest_without_noconftest(tmp_path):
    prepared = prepare(tmp_path, {**CLEAN, **HOSTILE, **FAULTS["pytest"]})
    spec = policy.Gate("pytest", "pytest", test_roots=("tests",))
    protected = gate_with(prepared, gates.command(spec, prepared.source_manifest))
    weakened = [a for a in gates.command(spec, prepared.source_manifest) if a != "--noconftest"]
    removed = gate_with(prepared, weakened)
    assert protected.exit_code == 1 and removed.exit_code == 5  # hostile conftest emptied the run


def test_sensitivity_ruff_without_isolated(tmp_path):
    prepared = prepare(tmp_path, {**CLEAN, **HOSTILE, **FAULTS["ruff"]})
    spec = policy.Gate("ruff", "ruff", select=("F",), suffixes=(".py",))
    protected = gate_with(prepared, gates.command(spec, prepared.source_manifest))
    weakened = [a for a in gates.command(spec, prepared.source_manifest) if a != "--isolated"]
    removed = gate_with(prepared, weakened)
    assert protected.exit_code == 1 and removed.exit_code == 0  # hostile ruff.toml excluded the files


def test_sensitivity_secret_scan_with_a_filtered_manifest(tmp_path):
    prepared = prepare(tmp_path, {**CLEAN, **HOSTILE, **FAULTS["secret-scan"]})
    protected = gate_with(prepared, gates.secret_scan_command())
    filtered = tmp_path / "filtered"
    filtered.mkdir()
    entries = tuple(e for e in prepared.source_manifest.entries if e.path != "creds.txt")
    (filtered / "source.json").write_text(materialise.Manifest(entries).as_json())
    mounts = container.Mounts(prepared.mounts.source, prepared.mounts.policy, str(filtered))
    removed = gate(prepared, gates.secret_scan_command(), mounts=mounts, name="replica")
    assert protected.exit_code == 1 and removed.exit_code == 0  # a .gitignore-style filter hid it


# ---- Pre-launch refusal, always with a receipt and no gate.

def never(*args):
    raise AssertionError("no gate may launch")


def test_pre_altered_policy_is_refused_before_any_gate(tmp_path, monkeypatch):
    world = make_world(tmp_path, CLEAN)
    real_load = policy.load_gates

    def tamper_then_load(dest):
        loaded = real_load(dest)
        target = os.path.join(dest, policy.GATES_FILE)
        os.chmod(dest, 0o755)
        os.chmod(target, 0o644)
        with open(target, "a") as handle:
            handle.write(" ")
        os.chmod(target, 0o444)
        os.chmod(dest, 0o555)
        return loaded

    monkeypatch.setattr(policy, "load_gates", tamper_then_load)
    receipt = world.run(run_gate=never)
    assert receipt["verdict"] == "FAIL" and receipt["gates"] == []
    assert any("policy snapshot differs" in r for r in receipt["reasons"]), receipt["reasons"]


def test_stale_head_is_refused_with_the_stale_reason(tmp_path):
    world = make_world(tmp_path, CLEAN)
    moved = commit(world.candidate_repo, {**CLEAN, "later.txt": b"x\n"}, parents=[world.head])
    set_ref(world.candidate_repo, "refs/heads/feature/x", moved)
    receipt = world.run(run_gate=never)
    assert receipt["stage"] == "refused" and receipt["usable"] is False
    reason = (f"refused before any gate: head refs/heads/feature/x: remote is at {moved}, "
              f"intended {world.head} (stale or moved)")
    assert receipt["reasons"] == [reason]


@pytest.mark.parametrize("brief, reason", [
    ("missing.md", "brief missing.md is not in the candidate"),
    ("link.md", "brief link.md is not a regular file"),
])
def test_brief_must_be_a_regular_file_in_the_candidate(tmp_path, brief, reason):
    world = make_world(tmp_path, {**CLEAN, "link.md": ("l", BRIEF.encode())})
    receipt = world.run(brief=brief, run_gate=never)
    assert receipt["stage"] == "refused" and receipt["reasons"] == [f"refused before any gate: {reason}"]


def test_brief_or_explicit_absence_is_required(tmp_path):
    world = make_world(tmp_path, CLEAN)
    neither = pipeline.Request("refs/heads/feature/x", world.head, "refs/heads/develop", world.base, None)
    both = pipeline.Request("refs/heads/feature/x", world.head, "refs/heads/develop", world.base, BRIEF,
                            no_brief=True)
    for request in (neither, both):
        receipt = pipeline.run(world.cfg, world.install, request, run_gate=never)
        assert receipt["stage"] == "refused" and "exactly one" in receipt["reasons"][0]


def test_tampered_installed_runner_is_refused(tmp_path):
    world = make_world(tmp_path, CLEAN)
    target = os.path.join(world.install.runner_path, "assurance", "verdict.py")
    with open(target, "a") as handle:
        handle.write("\n# changed\n")
    receipt = world.run(run_gate=never)
    assert receipt["stage"] == "refused"
    assert "installed runner differs from the approved revision" in receipt["reasons"][0]


def test_image_built_for_another_revision_is_refused(tmp_path):
    """A stale image paired with a new revision: its labels name the old one."""
    old = make_world(tmp_path / "old", CLEAN)
    root = tmp_path / "new"
    world = make_world(root, CLEAN, public=public_spec({"note.txt": b"new revision\n"}))
    stale = make_install(root / "stale", world.cfg.assurance_git_dir, world.revision,
                         image=old.install.image_id)
    receipt = pipeline.run(world.cfg, stale, world.request(), run_gate=never)
    assert receipt["stage"] == "refused"
    assert "image label theseus.revision" in receipt["reasons"][0]


def test_manifest_naming_another_lock_is_refused(tmp_path):
    world = make_world(tmp_path, CLEAN)
    other = install.Install(**{**{k: getattr(world.install, k) for k in install.FIELDS},
                               "lock_blob": blob(world.cfg.assurance_git_dir, b"other lock\n")})
    receipt = pipeline.run(world.cfg, other, world.request(), run_gate=never)
    assert receipt["stage"] == "refused" and "lock_blob: manifest" in receipt["reasons"][0]


def test_approved_policy_change_changes_the_outcome(tmp_path):
    """The policy really drives the gates: selecting E instead of F lets the
    F401 fixture through ruff."""
    gates_json = json.loads(public_spec()["gates.json"])
    for item in gates_json["gates"]:
        if item["kind"] == "ruff":
            item["select"] = ["E"]
    changed = public_spec({"gates.json": json.dumps(gates_json).encode()})
    spec = {**CLEAN, **FAULTS["ruff"]}
    before, _, _ = run(tmp_path / "before", spec)
    after, _, _ = run(tmp_path / "after", spec, public=changed)
    assert before["verdict"] == "FAIL" and after["verdict"] == "PASS"
    assert before["policy_digest"] != after["policy_digest"]


def test_unconfirmed_removal_stops_further_launches_and_keeps_inputs(tmp_path):
    world = make_world(tmp_path, CLEAN)
    launched = []

    def lost(name, argv, limits, image_id):
        launched.append(name)
        return container.GateResult(name=name, container="lost", launched=True, exit_code=0, removed=False)

    receipt = world.run(run_gate=lost)
    assert launched == ["pytest"] and receipt["verdict"] == "FAIL"
    assert any(r.startswith("stopped: removal of lost not confirmed") for r in receipt["reasons"])
    runs = list((world.cfg.state_dir / "runs").iterdir())
    assert len(runs) == 1 and (runs[0] / "src" / "app.py").exists()  # kept, still frozen
    assert os.stat(runs[0] / "src").st_mode & 0o222 == 0


# ---- Receipts bind known values, and revalidation recomputes them.

def test_receipt_binds_the_known_fixture_values(tmp_path):
    receipt, _, world = run(tmp_path, CLEAN)
    repo = world.cfg.assurance_git_dir
    assert receipt["candidate_sha"] == world.head and receipt["base_sha"] == world.base
    assert receipt["head_ref"] == "refs/heads/feature/x" and receipt["base_ref"] == "refs/heads/develop"
    assert receipt["assurance_revision"] == world.revision
    assert receipt["install_digest"] == world.install.digest()
    assert receipt["image_digest"] == world.install.image_id
    assert receipt["toolchain_lock_digest"] == git(repo, "rev-parse", f"{world.revision}:image/requirements.lock")
    assert receipt["brief_path"] == BRIEF
    assert receipt["brief_digest"] == git(world.candidate_repo, "rev-parse", f"{world.head}:{BRIEF}")
    listing = git(repo, "ls-tree", "-r", "-z", "-l", "--full-tree", world.install.policy_tree, raw=True)
    entries = sorted(materialise.parse_ls_tree(listing), key=lambda e: e.path)
    assert receipt["policy_digest"] == materialise.Manifest(tuple(entries)).digest()
    assert receipt["hidden_suite_digest"] == receipts.HIDDEN_SUITE
    assert receipt["label"] == receipts.LABEL


def test_receipt_is_current_then_void_when_the_head_moves(tmp_path):
    receipt, _, world = run(tmp_path, CLEAN)
    assert pipeline.check_receipt(world.cfg, world.install, receipt) == ("CURRENT", [])
    moved = commit(world.candidate_repo, {BRIEF: b"changed brief\n", **CLEAN}, parents=[world.head])
    set_ref(world.candidate_repo, "refs/heads/feature/x", moved)
    status, changed = pipeline.check_receipt(world.cfg, world.install, receipt)
    assert status == "VOID" and changed == ["candidate_sha", "brief_digest"]


def test_receipt_is_void_when_the_base_moves(tmp_path):
    receipt, _, world = run(tmp_path, CLEAN)
    moved = commit(world.candidate_repo, {"README.md": b"base 2\n"}, parents=[world.base])
    set_ref(world.candidate_repo, "refs/heads/develop", moved)
    assert pipeline.check_receipt(world.cfg, world.install, receipt) == ("VOID", ["base_sha"])


def test_refusal_receipt_is_not_usable(tmp_path):
    world = make_world(tmp_path, CLEAN)
    receipt = world.run(brief="missing.md", run_gate=never)
    assert pipeline.check_receipt(world.cfg, world.install, receipt)[0] == "NOT USABLE"
