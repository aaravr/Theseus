.PHONY: check
check:
	.venv/bin/python -m pytest -q
	.venv/bin/ruff check .
	.venv/bin/python tools/scan.py
