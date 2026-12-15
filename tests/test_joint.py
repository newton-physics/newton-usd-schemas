# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import JointAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonJointAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.revolute: Usd.Prim = UsdPhysics.RevoluteJoint.Define(self.stage, "/Revolute").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonJointAPI")
        self.assertEqual(plug_type.typeName, "NewtonJointAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonJointAPI")
        self.assertEqual(schema_type, Tokens.NewtonJointAPI)

    def test_api_application(self):
        self.assertFalse(self.revolute.HasAPI(Tokens.NewtonJointAPI))
        joint = JointAPI.Apply(self.revolute)
        self.assertTrue(joint)
        self.assertTrue(self.revolute.HasAPI(Tokens.NewtonJointAPI))

        self.assertTrue(joint.GetArmatureAttr())
        self.assertTrue(joint.GetDampingAttr())
        self.assertTrue(joint.GetFrictionAttr())
        self.assertTrue(joint.GetVelocityLimitAttr())
        self.assertTrue(joint.GetLimitStiffnessAttr())
        self.assertTrue(joint.GetLimitDampingAttr())

    def test_api_application_prismatic(self):
        prismatic = UsdPhysics.PrismaticJoint.Define(self.stage, "/Prismatic").GetPrim()
        self.assertTrue(JointAPI.CanApply(prismatic))
        self.assertTrue(JointAPI.Apply(prismatic))
        self.assertTrue(prismatic.HasAPI(Tokens.NewtonJointAPI))

    def test_api_application_spherical(self):
        spherical = UsdPhysics.SphericalJoint.Define(self.stage, "/Spherical").GetPrim()
        self.assertTrue(JointAPI.CanApply(spherical))
        self.assertTrue(JointAPI.Apply(spherical))
        self.assertTrue(spherical.HasAPI(Tokens.NewtonJointAPI))

    def test_api_application_d6(self):
        d6 = UsdPhysics.Joint.Define(self.stage, "/D6").GetPrim()
        self.assertTrue(JointAPI.CanApply(d6))
        self.assertTrue(JointAPI.Apply(d6))
        self.assertTrue(d6.HasAPI(Tokens.NewtonJointAPI))

    def test_api_limitations(self):
        xform: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotJoint").GetPrim()
        self.assertFalse(JointAPI.CanApply(xform))

    def test_armature(self):
        attr = JointAPI.Apply(self.revolute).GetArmatureAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        success = attr.Set(0.01)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.01)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_damping(self):
        attr = JointAPI.Apply(self.revolute).GetDampingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        success = attr.Set(5.0)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 5.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_friction(self):
        attr = JointAPI.Apply(self.revolute).GetFrictionAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        success = attr.Set(0.5)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_velocity_limit(self):
        attr = JointAPI.Apply(self.revolute).GetVelocityLimitAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        success = attr.Set(360.0)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 360.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_limit_stiffness(self):
        attr = JointAPI.Apply(self.revolute).GetLimitStiffnessAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(174.5)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 174.5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_limit_damping(self):
        attr = JointAPI.Apply(self.revolute).GetLimitDampingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.1745)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.1745)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())


if __name__ == "__main__":
    unittest.main()
