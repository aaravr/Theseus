#!/usr/bin/python3 -I
"""Entry point. `-I` drops the script directory from sys.path, so this file
adds its own (trusted, checked) directory back explicitly."""

import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from assurance.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
