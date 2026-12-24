"""The vendored security ratchet holds the tree to its committed scanner baseline.

This repo's one verification command is pytest, so the ratchet runs here: ruff's bandit codes,
Semgrep (registry packs plus scripts/security_rules/) , pip-audit and gitleaks. It fails on a new High
finding, or a new finding in a file the change touches, beyond .ratchets/security.json. Exit 3
means a listed scanner is missing or did not answer, which is its own failure, never a pass.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "security_ratchet.py"

# Semgrep and pip-audit take a minute or two and need the network; the bound only turns a hung
# scanner into a failure instead of a stuck test run.
RUN_TIMEOUT_S = 900


def test_the_tree_has_no_new_security_finding() -> None:
    try:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=REPO_ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=RUN_TIMEOUT_S,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
    except subprocess.TimeoutExpired:
        raise AssertionError(f"security ratchet did not finish within {RUN_TIMEOUT_S}s (NOT CONFIRMED)") from None
    assert proc.returncode == 0, (proc.stdout + proc.stderr).strip()
