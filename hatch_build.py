# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import os
import pathlib

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class SchemaBuildHook(BuildHookInterface):
    """Generates the schema plugin from newton_usd_schemas/newton/schema.usda, for every build and editable install."""

    PLUGIN_NAME = "custom"

    def initialize(self, version, build_data):
        try:
            from usdex.schema_dev import genSchema
        except ImportError:
            # usd-exchange has no wheels for some platforms, such as macOS, which build the generated files in the repository
            return

        # usdGenSchema writes the files in the encoding of the locale, which cannot encode all of the docs on Windows, unless Python is in UTF-8 mode
        os.environ["PYTHONUTF8"] = "1"
        package = pathlib.Path(self.root) / "newton_usd_schemas"
        if genSchema(package / "newton" / "schema.usda", package, quiet=True) != 0:
            raise RuntimeError("usdexGenSchema failed to generate the schema plugin from newton_usd_schemas/newton/schema.usda")
