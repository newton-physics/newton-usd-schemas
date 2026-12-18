# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest
import warnings

__all__ = ["ignore_deprecations"]


def ignore_deprecations(test: unittest.TestCase) -> None:
    """Ignore the warnings of the deprecated schemas & properties for the rest of the test.

    `test_schema_classes.py` checks the warnings, which the other tests ignore where they use the deprecated schemas & properties as
    they use any other.
    """
    catcher = warnings.catch_warnings()
    catcher.__enter__()
    test.addCleanup(catcher.__exit__, None, None, None)
    warnings.filterwarnings("ignore", message=r".* is deprecated\. Use ", category=DeprecationWarning)
