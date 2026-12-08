#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thin CLI wrapper delegating to `careflow-rag-indexing/cli.py`."""

from __future__ import annotations

import sys
from pathlib import Path

INDEXING_DIR = Path(__file__).resolve().parent.parent / "careflow-rag-indexing"
if str(INDEXING_DIR) not in sys.path:
    sys.path.insert(0, str(INDEXING_DIR))

from cli import run_pipeline  # noqa: E402

if __name__ == "__main__":
    sys.exit(run_pipeline())
