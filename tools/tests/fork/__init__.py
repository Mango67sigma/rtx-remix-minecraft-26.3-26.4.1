# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""What the fork asserts about its own Minecraft targets: 26.3 on Fabric (*_26_3.py), 26.4, which inherits the sources
of 26.3 (*_26_4.py), and the rules that hold for any version of the fork, in files named for neither, such as
test_source_inheritance.py, test_dev_instances.py and test_ci_built_versions.py. Every test here selects its version
explicitly, 26.3 unless it names another, and holds whichever of those versions the catalog's builtVersions lists: one
that needs a version to be built reads a catalog copy that builds it (target.catalog_building). The rest of the suite
runs against upstream's 1.21.1 reference target (tests/conftest.py)."""
