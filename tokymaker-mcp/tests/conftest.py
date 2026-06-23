"""Shared pytest fixtures.

We point the user dir at a tmp path for each test session, so tests don't
touch the developer's real ``~/.tokymaker-mcp/``. We also prime the state
machine so tools are NOT gated on the "first run" welcome banner.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import pytest


@pytest.fixture(scope="session", autouse=True)
def _isolated_user_dir():
    tmp = Path(tempfile.mkdtemp(prefix="tokymaker-mcp-test-"))
    os.environ["TOKYMAKER_MCP_USER_DIR"] = str(tmp)
    # Re-import paths so it sees the env var if anything cached.
    yield tmp
    shutil.rmtree(tmp, ignore_errors=True)
    os.environ.pop("TOKYMAKER_MCP_USER_DIR", None)


@pytest.fixture(autouse=True)
def _prime_state(_isolated_user_dir):
    """Ensure state.json exists with doctor=ok so tools don't return welcome/please_run_doctor."""
    from tokymaker_mcp import state

    # Force a non-first-run state.
    s = {
        "schema_version": 1,
        "first_run": False,
        "first_run_ts": "2026-01-01T00:00:00Z",
        "doctor_last_run": "2026-01-01T00:00:00Z",
        "doctor_last_status": "ok",
        "demo_mode": False,
        "current_board": None,
    }
    state.save_state(s)
    yield


@pytest.fixture
def first_run_state(_isolated_user_dir):
    """Opt-in: remove state.json so a tool call exercises the welcome path."""
    from tokymaker_mcp import paths

    sp = paths.state_path()
    if sp.exists():
        sp.unlink()
    yield
