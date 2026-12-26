"""`gate`: started only by Z0, as theseus-launcher, from a terminal (008 §1).

    sudo -u theseus-launcher /opt/theseus/runner-<rev>/gate.py run \
        --head-ref refs/pull/3/head --head <sha> --base-ref refs/heads/develop --base <sha> \
        (--brief docs/increments/003-x.md | --no-brief)
    sudo -u theseus-launcher .../gate.py check-receipt --seq <n>
    sudo -u theseus-launcher .../gate.py verify-chain
    sudo -u theseus-launcher .../gate.py describe-install --revision <sha> --image-id <id> \
        --base <image>@sha256:<digest>        (prints values for Z0 to check; writes nothing)
"""

import argparse
import json
import os
import pwd
import sys

from . import config, install, pipeline, receipts
from .verdict import PASS

RUNNER_USER = "theseus-launcher"
CONFIG_PATH = "/etc/theseus/runner.json"


def require_runner_identity():
    user = pwd.getpwuid(os.geteuid())
    if user.pw_name != RUNNER_USER or os.getuid() != os.geteuid():
        raise SystemExit(f"gate must run as {RUNNER_USER}, not {user.pw_name}")
    if not os.isatty(0):
        # Bootstrap use is manual: Z0 starts it from a terminal, never an agent or timer.
        raise SystemExit("gate must be started by Z0 from a terminal")


def parser():
    top = argparse.ArgumentParser(prog="gate")
    sub = top.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--head-ref", required=True)
    run.add_argument("--head", required=True)
    run.add_argument("--base-ref", required=True)
    run.add_argument("--base", required=True)
    brief = run.add_mutually_exclusive_group(required=True)
    brief.add_argument("--brief")
    brief.add_argument("--no-brief", action="store_true")
    check = sub.add_parser("check-receipt")
    check.add_argument("--seq", type=int, required=True)
    sub.add_parser("verify-chain")
    describe = sub.add_parser("describe-install")
    describe.add_argument("--revision", required=True)
    describe.add_argument("--image-id", required=True)
    describe.add_argument("--base", required=True)
    return top


def main(argv=None, runner_dir=None):
    args = parser().parse_args(argv)
    require_runner_identity()
    cfg = config.load(CONFIG_PATH)
    evidence = os.path.join(cfg.state_dir, "evidence")
    if args.command == "describe-install":
        described = install.describe(cfg.assurance_git_dir, args.revision, args.image_id,
                                     args.base, runner_dir)
        print(json.dumps({k: getattr(described, k) for k in install.FIELDS}, indent=2))
        return 0
    if args.command == "verify-chain":
        print(f"{receipts.verify_chain(evidence)} receipts, chain intact")
        return 0
    installed = install.load()
    if os.path.realpath(runner_dir) != installed.runner_path:
        raise SystemExit(f"this runner is not the installed one ({installed.runner_path})")
    log = os.path.join(evidence, receipts.FILE)
    if not os.path.exists(log) or not receipts.append_only(log):
        raise SystemExit(f"{log} must exist with the append-only attribute (chattr +a)")
    if args.command == "check-receipt":
        chain = receipts.read_chain(evidence)
        if not 0 <= args.seq < len(chain):
            raise SystemExit(f"no receipt {args.seq}")
        status, details = pipeline.check_receipt(cfg, installed, chain[args.seq])
        print(status, json.dumps(details))
        return 0 if status == "CURRENT" else 1
    request = pipeline.Request(args.head_ref, args.head, args.base_ref, args.base,
                               args.brief, no_brief=args.no_brief)
    receipt = pipeline.run(cfg, installed, request)
    print(pipeline.summary(receipt))
    return 0 if receipt["verdict"] == PASS else 1


if __name__ == "__main__":
    sys.exit("run gate.py, not this module")
