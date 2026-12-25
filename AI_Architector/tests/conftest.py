# -*- coding: utf-8 -*-
"""Shared deterministic test configuration."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Python 3.14 can intermittently fail Tcl's automatic library discovery when
# several Tk roots are created in one test process. Point Tcl/Tk at the base
# interpreter's installed libraries when they are available.
_tcl_root = Path(sys.base_prefix) / "tcl"
for _variable, _directory in (("TCL_LIBRARY", "tcl8.6"), ("TK_LIBRARY", "tk8.6")):
    _library_path = _tcl_root / _directory
    if not os.environ.get(_variable) and _library_path.is_dir():
        os.environ[_variable] = str(_library_path)

# Unit tests must never download or start a multi-gigabyte local model.
os.environ.setdefault("NOVA_NO_AUTOSTART", "1")
os.environ.setdefault("NOVA_QWEN_BUDGET", "15")
os.environ.setdefault("NOVA_PYTHON_BUDGET", "15")


@pytest.fixture(autouse=True)
def disable_external_model_generation(monkeypatch):
    """Use the deterministic APK template in tests instead of a local LLM."""
    from generators import apk_generator as apk_generator_module

    monkeypatch.setattr(apk_generator_module, "mobile_model", None)
