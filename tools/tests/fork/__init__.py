# SPDX-FileCopyrightText: Copyright (c) 2026 the rtx-remix-minecraft-26.3 contributors.
# SPDX-License-Identifier: Apache-2.0

"""What the fork asserts about its own Minecraft targets: 26.3 on Fabric (*_26_3.py), 26.4, which inherits the sources
of 26.3 (*_26_4.py), and the rules that hold for any such pair of versions (test_source_inheritance.py). Every test
here selects its version explicitly, 26.3 unless it names another; the rest of the suite runs against upstream's
1.21.1 reference target (tests/conftest.py)."""
