"""Run git with no system, global or replacement configuration (008 §2.2)."""

import subprocess
import tempfile
import threading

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
# `core.fsmonitor=` is empty, not `false`: before git 2.36 the value is a hook
# path, so `false` would name a program; empty disables it in every version.
OPTIONS = (
    "-c", "core.hooksPath=/dev/null",
    "-c", "core.fsmonitor=",
    "-c", "credential.helper=",
    "-c", "core.askPass=",
    "-c", "protocol.allow=never",
    "-c", "protocol.https.allow=always",
    "-c", "protocol.file.allow=always",
    "-c", "fetch.fsckObjects=true",
    "-c", "transfer.fsckObjects=true",
)

DEFAULT_TIMEOUT = 600


class GitError(Exception):
    pass


class OutputTooLarge(GitError):
    pass


def executable():
    return pathguard.require_trusted_executable("git")


def argv(git_dir, *args):
    return [executable(), f"--git-dir={git_dir}", *OPTIONS, *args]


def _run(command, name, limit, timeout):
    """stdout is read on a thread so the timeout holds even if git never closes it;
    stderr goes to a file so it can never block stdout."""
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(
            command, env=dict(ENV), cwd="/", stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=errors, close_fds=True,
        )
        chunks, size, over = [], [0], threading.Event()

        def read():
            while True:
                chunk = process.stdout.read1(65536)
                if not chunk:
                    return
                size[0] += len(chunk)
                if limit is not None and size[0] > limit:
                    over.set()
                    process.kill()
                    return
                chunks.append(chunk)

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        try:
            process.wait(timeout=timeout)
            reader.join(timeout=30)
        except subprocess.TimeoutExpired as error:
            raise GitError(f"git {name} timed out after {timeout} s") from error
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
        if over.is_set():
            raise OutputTooLarge(f"git {name} output exceeds {limit} bytes")
        if reader.is_alive():
            raise GitError(f"git {name}: output not fully read")
        process.stdout.close()
        if process.returncode != 0:
            errors.seek(0)
            message = errors.read(4096).decode("utf-8", "replace").strip()
            raise GitError(f"git {name} failed ({process.returncode}): {message}")
    return b"".join(chunks)


def run(git_dir, *args, limit=None, timeout=DEFAULT_TIMEOUT):
    """Run git against a bare repository and return stdout, bounded by `limit` bytes."""
    return _run(argv(git_dir, *args), args[0], limit, timeout)


def init_bare(git_dir):
    _run([executable(), *OPTIONS, "init", "--bare", "--quiet", str(git_dir)], "init", None,
         DEFAULT_TIMEOUT)


def rev_parse(git_dir, spec):
    return run(git_dir, "rev-parse", "--verify", "--quiet", spec).decode("ascii").strip()


def object_type(git_dir, oid):
    return run(git_dir, "cat-file", "-t", oid).decode("ascii").strip()
