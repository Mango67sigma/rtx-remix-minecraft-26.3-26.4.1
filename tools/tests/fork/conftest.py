# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

import pytest

from rtx_tools import loader_registry

from .target import CHECKOUT_PROJECT_STATE, FORK_TARGET


@pytest.fixture(autouse=True)
def fork_target(no_cached_launcher: None, monkeypatch: pytest.MonkeyPatch) -> str:
    """Select the fork's target for code that reads the catalog without naming a version, after tests/conftest.py set
    the 1.21.1 reference target, and the checkout's own catalog, with its architectures, for code that reads it without
    naming a checkout, after tests/conftest.py named a copy declaring NVIDIA's."""
    monkeypatch.setenv("RTXREMIX_MINECRAFT_VERSION", FORK_TARGET)
    monkeypatch.setattr(loader_registry, "PROJECT_STATE_PATH", CHECKOUT_PROJECT_STATE)
    return FORK_TARGET
