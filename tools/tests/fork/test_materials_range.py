# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""The Materials zip of a release, whichever versions the catalog builds: one zip serves every built version, so its
pack.mcmeta declares the range of their resource pack formats, min_format the lowest and max_format the highest. A game
drops a pack whose range leaves its own format out, as 26.4 drops one declaring 26.3's 97 alone. The developer tools
stage each version's own format instead (test_art_pack_26_3.py, test_art_pack_26_4.py)."""

import json
import re
from typing import Any

from .target import CHECKOUT_PROJECT_STATE, FORK_TARGET, REPO_ROOT, catalog_building

BOTH = (FORK_TARGET, "26.4")


def built_formats(state: dict[str, Any]) -> list[int]:
    return [state["versions"][version]["minecraft"]["resourcePackFormat"] for version in state["builtVersions"]]


def test_the_materials_zip_declares_the_range_of_every_built_versions_format():
    # One zip serves every version of the release, and a game drops a pack whose range leaves its own format out: 26.4
    # turns off a pack that declares 26.3's 97 alone.
    build = (REPO_ROOT / "build.gradle").read_text(encoding="utf-8")
    state = json.loads(CHECKOUT_PROJECT_STATE.read_text(encoding="utf-8"))

    assert (min(built_formats(catalog_building(*BOTH))), max(built_formats(catalog_building(*BOTH)))) == (97, 104)
    # The formats are those of builtVersions and of the selected version, whichever is selected.
    assert "gradle.ext.projectCatalog.builtVersions" in build
    assert "+ [gradle.ext.minecraftVersionId]" in build
    assert "minecraft?.resourcePackFormat" in build
    for statement in (
        "[min_format: materialsPackFormats.min(), max_format: materialsPackFormats.max()]",
        "meta.pack.remove('pack_format')",
        "meta.pack.remove('supported_formats')",
        "meta.pack.min_format = materialsPackFormat.min_format",
        "meta.pack.max_format = materialsPackFormat.max_format",
    ):
        assert statement in build, statement
    # The range is a task input, so a catalog change rewrites the pack.mcmeta the Materials zip carries.
    meta = re.search(r"(?ms)^def materialsPackMetaTask = tasks\.register\('materialsPackMeta'\) \{(.+?)^\}", build)
    assert meta is not None, "build.gradle registers no materialsPackMeta task"
    assert "inputs.property('resourcePackFormat', materialsPackFormat)" in meta.group(1)
    assert "declareMaterialsPackFormat(meta)" in meta.group(1)
    # Every built version declares a format, so the range is never left to the pack's own 1.21.1 declaration.
    assert all(isinstance(value, int) for value in built_formats(state))
