# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import pathlib

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class SchemaBuildHook(BuildHookInterface):
    """Generates the schema plugin from newton_usd_schemas/resources/newton/schema.usda, for every build and editable install."""

    PLUGIN_NAME = "custom"

    def initialize(self, version, build_data):
        try:
            from usdex.schema_dev import genSchema
        except ImportError:
            # usd-exchange has no wheels for some platforms, such as macOS, which build the generated files in the repository
            return

        resources = pathlib.Path(self.root) / "newton_usd_schemas" / "resources"
        if genSchema(resources / "newton" / "schema.usda", resources, quiet=True) != 0:
            raise RuntimeError("usdexGenSchema failed to generate the schema plugin from newton_usd_schemas/resources/newton/schema.usda")
