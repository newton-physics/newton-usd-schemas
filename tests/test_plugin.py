# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import pathlib
import unittest

from pxr import Plug, Tf, Usd

import newton_usd_schemas


class TestNewtonPlugin(unittest.TestCase):
    def test_newton_plugin_registered(self):
        plugin = Plug.Registry().GetPluginWithName("newton")
        self.assertIsInstance(plugin, Plug.Plugin)
        self.assertEqual(plugin.resourcePath, (pathlib.Path(newton_usd_schemas.__file__).parent / "resources").as_posix())

    def test_type_names_match_schema_names(self):
        # a className other than the schema name without its Newton prefix would name the TfType differently,
        # and the validators' schemaTypes, which OpenUSD matches against TfType names, would miss it
        plugin = Plug.Registry().GetPluginWithName("newton")
        tf_types = [tf_type for tf_type in Tf.Type.Find(Usd.SchemaBase).GetAllDerivedTypes() if plugin.DeclaresType(tf_type)]
        self.assertTrue(tf_types)
        for tf_type in tf_types:
            with self.subTest(tf_type.typeName):
                self.assertEqual(tf_type.typeName, Usd.SchemaRegistry.GetSchemaTypeName(tf_type))


if __name__ == "__main__":
    unittest.main()
