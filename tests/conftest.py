"""conftest — make src/ importable without installing the package first.

This lets `pytest` work straight after `git clone` with zero install steps,
which keeps the verification loop fast.
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
