"""Run candidate checks with private dependencies and no inherited credentials."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def check(source):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "home"
        home.mkdir()
        env = {"HOME": str(home), "PATH": os.defpath}
        try:
            subprocess.run(["unshare", "-rn", "true"], env=env, check=True)
        except (OSError, subprocess.CalledProcessError):
            sys.exit("Gate refused: unshare -rn unavailable")
        work = source
        if source == Path(".") and Path(".venv").exists():
            work = shutil.copytree(
                source,
                Path(folder) / "check",
                ignore=shutil.ignore_patterns(".venv", "runs"),
                symlinks=True,
            )
        if Path(".venv").is_dir():
            shutil.copytree(".venv", work / ".venv")
        return subprocess.call(["unshare", "-rn", "make", "check"], cwd=work, env=env)


if __name__ == "__main__":
    sys.exit(check(Path(sys.argv[1])))
