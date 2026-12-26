"""Run git with no system, global or replacement configuration (008 §2.2)."""

import subprocess

from . import pathguard

ENV = {
    "PATH": pathguard.SAFE_PATH,
    "HOME": "/nonexistent",
    "LC_ALL": "C",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_NO_REPLACE_OBJECTS": "1",
    "GIT_ATTR_NOSYSTEM": "1",
    "GIT_TERMINAL_PROMPT": "0",
    "GIT_OPTIONAL_LOCKS": "0",
}

# Applied to every invocation, after the repository's own (trusted) config.
OPTIONS = (
    "-c", "core.hooksPath=/dev/null",
    "-c", "core.fsmonitor=false",
    "-c", "credential.helper=",
    "-c", "core.askPass=",
    "-c", "protocol.allow=never",
    "-c", "protocol.https.allow=always",
    "-c", "protocol.file.allow=always",
    "-c", "fetch.fsckObjects=true",
    "-c", "transfer.fsckObjects=true",
)


class GitError(Exception):
    pass


def executable():
    return pathguard.require_trusted_executable("git")


def argv(git_dir, *args):
    return [executable(), f"--git-dir={git_dir}", *OPTIONS, *args]


def run(git_dir, *args):
    """Run git against a bare repository and return its stdout bytes."""
    result = subprocess.run(
        argv(git_dir, *args),
        env=dict(ENV),
        cwd="/",
        stdin=subprocess.DEVNULL,
        capture_output=True,
        close_fds=True,
        check=False,
    )
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise GitError(f"git {args[0]} failed ({result.returncode}): {message}")
    return result.stdout


def init_bare(git_dir):
    result = subprocess.run(
        [executable(), *OPTIONS, "init", "--bare", "--quiet", str(git_dir)],
        env=dict(ENV),
        cwd="/",
        stdin=subprocess.DEVNULL,
        capture_output=True,
        close_fds=True,
        check=False,
    )
    if result.returncode != 0:
        raise GitError(result.stderr.decode("utf-8", "replace").strip())


def rev_parse(git_dir, spec):
    return run(git_dir, "rev-parse", "--verify", "--quiet", spec).decode("ascii").strip()


def object_type(git_dir, oid):
    return run(git_dir, "cat-file", "-t", oid).decode("ascii").strip()
