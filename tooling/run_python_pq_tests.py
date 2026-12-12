#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run python-bitshares PQ unit tests without the real ``graphenelib``.

The build environment has no network and no ``graphenelib`` wheel, so
``import bitsharesbase.pq.variants`` fails at ``bitsharesbase.pq.__init__``,
which pulls the whole SDK. This runner stubs the package chain and loads the
modules under test by file path. It is a development aid only.

Usage::

    python3 tooling/run_python_pq_tests.py [pytest args...]

Defaults to ``tests/test_pq_variants.py`` in repos/python-bitshares.
"""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent.parent
REPO = WORKSPACE / "repos" / "python-bitshares"
SHIM = WORKSPACE / "tooling" / "py_pq_shim"


def _stub_package(name: str, path: Path) -> None:
    module = types.ModuleType(name)
    module.__path__ = [str(path)]
    sys.modules[name] = module


def preload_variants() -> None:
    """Load ``bitsharesbase.pq.variants`` without executing package __init__."""
    sys.path.insert(0, str(SHIM))
    sys.path.insert(0, str(REPO))
    _stub_package("bitsharesbase", REPO / "bitsharesbase")
    _stub_package("bitsharesbase.pq", REPO / "bitsharesbase" / "pq")

    spec = importlib.util.spec_from_file_location(
        "bitsharesbase.pq.variants", REPO / "bitsharesbase" / "pq" / "variants.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["bitsharesbase.pq.variants"] = module
    spec.loader.exec_module(module)


def main(argv: list[str]) -> int:
    preload_variants()
    import pytest

    args = argv or [
        str(REPO / "tests" / "test_pq_variants.py"),
        "-q",
    ]
    return pytest.main(args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
