# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import MimicAPI, Tokens


class TestNewtonMimicAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.joint: Usd.Prim = UsdPhysics.RevoluteJoint.Define(self.stage, "/Joint").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonMimicAPI")
        self.assertEqual(plug_type.typeName, "NewtonMimicAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonMimicAPI")
        self.assertEqual(schema_type, Tokens.NewtonMimicAPI)

    def test_api_application(self):
        self.assertFalse(self.joint.HasAPI(Tokens.NewtonMimicAPI))
        mimic = MimicAPI.Apply(self.joint)
        self.assertTrue(mimic)
        self.assertTrue(self.joint.HasAPI(Tokens.NewtonMimicAPI))

        self.assertTrue(mimic.GetMimicEnabledAttr())
        self.assertTrue(mimic.GetMimicJointRel())
        self.assertTrue(mimic.GetMimicCoef0Attr())
        self.assertTrue(mimic.GetMimicCoef1Attr())

    def test_api_application_prismatic(self):
        prismatic = UsdPhysics.PrismaticJoint.Define(self.stage, "/Prismatic").GetPrim()
        self.assertTrue(MimicAPI.CanApply(prismatic))
        self.assertTrue(MimicAPI.Apply(prismatic))
        self.assertTrue(prismatic.HasAPI(Tokens.NewtonMimicAPI))

    def test_api_application_spherical(self):
        spherical = UsdPhysics.SphericalJoint.Define(self.stage, "/Spherical").GetPrim()
        self.assertTrue(MimicAPI.CanApply(spherical))
        self.assertTrue(MimicAPI.Apply(spherical))
        self.assertTrue(spherical.HasAPI(Tokens.NewtonMimicAPI))

    def test_api_application_d6(self):
        d6 = UsdPhysics.Joint.Define(self.stage, "/D6").GetPrim()
        self.assertTrue(MimicAPI.CanApply(d6))
        self.assertTrue(MimicAPI.Apply(d6))
        self.assertTrue(d6.HasAPI(Tokens.NewtonMimicAPI))

    def test_api_limitations(self):
        xform: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotJoint").GetPrim()
        self.assertFalse(MimicAPI.CanApply(xform))

    def test_enabled(self):
        self.assertFalse(MimicAPI(self.joint).GetMimicEnabledAttr())

        attr = MimicAPI.Apply(self.joint).GetMimicEnabledAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        success = attr.Set(False)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_coef0(self):
        self.assertFalse(MimicAPI(self.joint).GetMimicCoef0Attr())

        attr = MimicAPI.Apply(self.joint).GetMimicCoef0Attr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        success = attr.Set(1.5)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.5)

        # Negative offsets are valid
        success = attr.Set(-0.5)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), -0.5)

    def test_coef1(self):
        self.assertFalse(MimicAPI(self.joint).GetMimicCoef1Attr())

        attr = MimicAPI.Apply(self.joint).GetMimicCoef1Attr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0)

        success = attr.Set(2.0)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 2.0)

        # Negative scale factors are valid (reverse direction)
        success = attr.Set(-1.0)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), -1.0)

        # Zero is valid (constant position/angle)
        success = attr.Set(0.0)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), 0.0)


if __name__ == "__main__":
    unittest.main()
