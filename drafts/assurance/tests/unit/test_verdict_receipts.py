"""008 §3 PASS rule and §7 receipts."""

import json
import os

import pytest
from assurance import cli, config, install, pipeline, receipts
from assurance.container import GateResult
from assurance.verdict import FAIL, PASS, decide

NAMES = ["pytest", "ruff", "secret-scan"]


def ok(name):
    return GateResult(name=name, launched=True, exit_code=0, removed=True)


def test_all_gates_once_and_clean_is_pass():
    assert decide(NAMES, [ok(n) for n in NAMES]) == (PASS, [])


@pytest.mark.parametrize("results, reason", [
    ([ok("pytest"), ok("ruff")], "secret-scan: ran 0 times"),
    ([ok(n) for n in NAMES] + [ok("ruff")], "ruff: ran 2 times"),
    ([ok(n) for n in NAMES] + [ok("extra")], "extra: not in policy"),
    ([ok("pytest"), ok("ruff"), GateResult("secret-scan", launched=True, exit_code=1, removed=True)],
     "exit status 1"),
    ([ok("pytest"), ok("ruff"), GateResult("secret-scan", launched=True, exit_code=-9, removed=True)],
     "exit status -9"),
    ([ok("pytest"), ok("ruff"), GateResult("secret-scan", launched=True, exit_code=0, timed_out=True,
                                           removed=True)], "deadline"),
    ([ok("pytest"), ok("ruff"), GateResult("secret-scan", launched=True, exit_code=0, overflow=True,
                                           removed=True)], "output exceeded"),
    ([ok("pytest"), ok("ruff"), GateResult("secret-scan", launched=True, exit_code=0)], "removal"),
    ([ok("pytest"), ok("ruff"), GateResult("secret-scan", removed=True, error="launch failed")],
     "not launched"),
])
def test_anything_else_is_fail(results, reason):
    verdict, reasons = decide(NAMES, results)
    assert verdict == FAIL and any(reason in r for r in reasons), reasons


def test_integrity_failure_is_fail():
    verdict, reasons = decide(NAMES, [ok(n) for n in NAMES], ["candidate tree changed: x"])
    assert verdict == FAIL and reasons == ["candidate tree changed: x"]


def test_empty_policy_is_fail():
    assert decide([], [])[0] == FAIL


def body(**over):
    base = {key: f"v-{key}" for key in receipts.BOUND_FIELDS}
    base.update(verdict=PASS, hidden_suite_digest=receipts.HIDDEN_SUITE)
    base.update(over)
    return base


def test_chain_appends_and_verifies(tmp_path):
    first = receipts.append(tmp_path, body())
    second = receipts.append(tmp_path, body(candidate_sha="other"))
    assert first["prev"] == receipts.GENESIS and second["prev"] == first["hash"]
    assert first["label"] == "boundary revalidation receipt, not admission"
    assert first["hidden_suite_digest"] == "not applicable: Z2b not yet built"
    assert receipts.verify_chain(tmp_path) == 2
    assert os.stat(tmp_path / receipts.FILE).st_mode & 0o777 == 0o600


def rewrite(tmp_path, change):
    path = tmp_path / receipts.FILE
    lines = path.read_text().splitlines()
    path.write_text("\n".join(change(lines)) + "\n")


@pytest.mark.parametrize("change", [
    lambda ls: [ls[0].replace('"verdict":"PASS"', '"verdict":"FAIL"'), *ls[1:]],
    lambda ls: ls[1:],
    lambda ls: [ls[1], ls[0], *ls[2:]],
    lambda ls: [ls[0], ls[2]],
])
def test_tampering_breaks_the_chain(tmp_path, change):
    for n in range(3):
        receipts.append(tmp_path, body(candidate_sha=f"c{n}"))
    rewrite(tmp_path, change)
    with pytest.raises(receipts.ChainBroken):
        receipts.verify_chain(tmp_path)
    with pytest.raises(receipts.ChainBroken):
        receipts.append(tmp_path, body())


def test_missing_bound_field_is_refused(tmp_path):
    incomplete = body()
    incomplete.pop("toolchain_lock_digest")
    with pytest.raises(ValueError):
        receipts.append(tmp_path, incomplete)


def test_receipt_is_void_when_a_bound_value_changes(tmp_path):
    receipt = receipts.append(tmp_path, body())
    current = {key: receipt[key] for key in receipts.BOUND_FIELDS}
    assert pipeline.changed_bindings(receipt, current) == []
    for key in receipts.BOUND_FIELDS:
        assert pipeline.changed_bindings(receipt, {**current, key: "changed"}) == [key]


def test_receipt_holds_no_output(tmp_path):
    result = GateResult("pytest", launched=True, exit_code=0, removed=True, output=b"secret-ish")
    receipt = receipts.append(tmp_path, body(gates=[result.evidence()]))
    assert "secret-ish" not in json.dumps(receipt)


def test_blank_line_is_rejected(tmp_path):
    receipts.append(tmp_path, body())
    path = tmp_path / receipts.FILE
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(receipts.ChainBroken, match="empty line"):
        receipts.verify_chain(tmp_path)


def test_partial_last_line_is_rejected(tmp_path):
    receipts.append(tmp_path, body())
    receipts.append(tmp_path, body(candidate_sha="c1"))
    path = tmp_path / receipts.FILE
    path.write_bytes(path.read_bytes()[:-10])
    with pytest.raises(receipts.ChainBroken, match="partial line"):
        receipts.verify_chain(tmp_path)


def test_whole_line_tail_loss_is_why_append_only_is_required(tmp_path):
    """Chain verification alone accepts a valid prefix. This is the documented
    limit; the append-only attribute is what prevents it, and the runner
    refuses a receipts file without it."""
    receipts.append(tmp_path, body())
    receipts.append(tmp_path, body(candidate_sha="c1"))
    path = tmp_path / receipts.FILE
    path.write_bytes(path.read_bytes().split(b"\n")[0] + b"\n")
    assert receipts.verify_chain(tmp_path) == 1
    assert receipts.append_only(path) is False


def test_cli_refuses_a_receipts_file_without_append_only(tmp_path, monkeypatch):
    state = tmp_path / "state"
    (state / "evidence").mkdir(parents=True)
    receipts.append(state / "evidence", body())
    cfg = config.Config("file:///x", state, tmp_path, 1, 1)
    installed = install.Install(1, "0" * 40, "0" * 40, "0" * 40, "0" * 40, "0" * 40,
                                "x@sha256:" + "0" * 64, "0" * 64, str(tmp_path))
    monkeypatch.setattr(cli, "require_runner_identity", lambda: None)
    monkeypatch.setattr(cli.config, "load", lambda path: cfg)
    monkeypatch.setattr(cli.install, "load", lambda: installed)
    with pytest.raises(SystemExit, match="append-only"):
        cli.main(["check-receipt", "--seq", "0"], runner_dir=str(tmp_path))
