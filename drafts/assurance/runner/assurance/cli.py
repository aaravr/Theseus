"""`gate`: started only by Z0, as theseus-launcher (008 §1).

    sudo -u theseus-launcher gate run --head-ref refs/pull/3/head --head <sha> \
        --base-ref refs/heads/develop --base <sha> [--brief docs/increments/003-x.md]
    sudo -u theseus-launcher gate verify-chain
"""

import argparse
import os
import pwd
import sys
from pathlib import Path

from . import config, pathguard, pipeline, receipts
from .verdict import PASS

RUNNER_USER = "theseus-launcher"


def require_runner_identity():
    user = pwd.getpwuid(os.geteuid())
    if user.pw_name != RUNNER_USER or os.getuid() != os.geteuid():
        raise SystemExit(f"gate must run as {RUNNER_USER}, not {user.pw_name}")
    if sys.stdin is None or not os.isatty(0):
        # Bootstrap use is manual: Z0 starts it from a terminal, never an agent or timer.
        raise SystemExit("gate must be started by Z0 from a terminal")
    package = Path(__file__).resolve().parent
    pathguard.require_trusted_tree(package)
    pathguard.require_trusted_file(sys.executable)
    return Path(user.pw_dir)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="gate")
    parser.add_argument("--config", help="default: ~theseus-launcher/etc/runner.json")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--head-ref", required=True)
    run.add_argument("--head", required=True)
    run.add_argument("--base-ref", required=True)
    run.add_argument("--base", required=True)
    run.add_argument("--brief")
    sub.add_parser("verify-chain")
    args = parser.parse_args(argv)

    home = require_runner_identity()
    cfg = config.load(args.config or home / "etc" / "runner.json")
    evidence = os.path.join(cfg.state_dir, "evidence")
    if args.command == "verify-chain":
        print(f"{receipts.verify_chain(evidence)} receipts, chain intact")
        return 0
    request = pipeline.Request(args.head_ref, args.head, args.base_ref, args.base, args.brief)
    receipt = pipeline.run(cfg, request)
    print(pipeline.summary(receipt))
    return 0 if receipt["verdict"] == PASS else 1
