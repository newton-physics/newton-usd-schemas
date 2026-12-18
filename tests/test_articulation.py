# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import ArticulationRootAPI, Tokens


class TestNewtonArticulationRootAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/Articulation").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonArticulationRootAPI")
        self.assertEqual(plug_type.typeName, "NewtonArticulationRootAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonArticulationRootAPI")
        self.assertEqual(schema_type, Tokens.NewtonArticulationRootAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(UsdPhysics.ArticulationRootAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonArticulationRootAPI))
        articulation = ArticulationRootAPI.Apply(self.prim)
        self.assertTrue(articulation)
        self.assertTrue(self.prim.HasAPI(UsdPhysics.ArticulationRootAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonArticulationRootAPI))

        self.assertTrue(articulation.GetSelfCollisionEnabledAttr())

    def test_self_collision_enabled(self):
        self.assertFalse(ArticulationRootAPI(self.prim).GetSelfCollisionEnabledAttr())

        attr = ArticulationRootAPI.Apply(self.prim).GetSelfCollisionEnabledAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        success = attr.Set(False)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_joints_add_mobility_default(self):
        attr = ArticulationRootAPI.Apply(self.prim).GetJointsAddMobilityAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_joints_add_mobility_enabled(self):
        attr = ArticulationRootAPI.Apply(self.prim).GetJointsAddMobilityAttr()
        success = attr.Set(True)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)


if __name__ == "__main__":
    unittest.main()
