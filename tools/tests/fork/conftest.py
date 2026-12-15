# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest

from rtx_tools import client, loader_registry, prism
from rtx_tools import config as tools_config
from rtx_tools.benchmark import util

from .target import CHECKOUT_PROJECT_STATE, FORK_TARGET


@pytest.fixture(autouse=True)
def fork_target(no_cached_launcher: None, monkeypatch: pytest.MonkeyPatch) -> str:
    """Select the fork's target for code that reads the catalog without naming a version, after tests/conftest.py set
    the 1.21.1 reference target, and the checkout's own catalog, with its architectures, default version and built
    versions, for code that reads it without naming a checkout, after tests/conftest.py named a copy declaring
    NVIDIA's."""
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", FORK_TARGET)
    monkeypatch.setattr(loader_registry, "PROJECT_STATE_PATH", CHECKOUT_PROJECT_STATE)
    return FORK_TARGET


@pytest.fixture
def portable_prism_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A portable Prism for the commands under test: client.active() builds a new PrismLauncher over it, which keeps
    its instances under the returned data folder in tmp_path, as a checkout's run-prism/ does. No tools configuration
    or .env of this machine is read."""
    data_dir = tmp_path / "run-prism"
    exe = tmp_path / "prism" / "prismlauncher.exe"
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_bytes(b"")
    (exe.parent / "portable.txt").write_text("")
    monkeypatch.setattr(util, "PRISM_DATA_DIR", data_dir)
    monkeypatch.setattr(util, "load_env_file", lambda: None)
    monkeypatch.setattr(tools_config, "load_config", lambda: {})
    monkeypatch.setattr(prism, "find_executable", lambda config: exe)
    monkeypatch.setattr(client, "_active", None)
    return data_dir
