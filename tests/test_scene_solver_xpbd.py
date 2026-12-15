# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import Tokens, XpbdSceneAPI

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonXpbdSceneAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.scene: Usd.Prim = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonXpbdSceneAPI")
        self.assertEqual(plug_type.typeName, "NewtonXpbdSceneAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonXpbdSceneAPI")
        self.assertEqual(schema_type, Tokens.NewtonXpbdSceneAPI)

    def test_api_application(self):
        self.assertTrue(XpbdSceneAPI.Apply(self.scene))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonSceneAPI))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonXpbdSceneAPI))

    def test_api_limitations(self):
        prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotScene").GetPrim()
        self.assertFalse(XpbdSceneAPI.CanApply(prim))

    def test_soft_body_relaxation(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdSoftBodyRelaxationAttr()
        self.assertTrue(attr)
        self.assertAlmostEqual(attr.Get(), 0.9, places=5)

        success = attr.Set(0.8)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), 0.8, places=5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_soft_contact_relaxation(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdSoftContactRelaxationAttr()
        self.assertTrue(attr)
        self.assertAlmostEqual(attr.Get(), 0.9, places=5)

        success = attr.Set(0.75)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), 0.75, places=5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_joint_linear_relaxation(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdJointLinearRelaxationAttr()
        self.assertTrue(attr)
        self.assertAlmostEqual(attr.Get(), 0.7, places=5)

        success = attr.Set(0.5)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), 0.5, places=5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_joint_angular_relaxation(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdJointAngularRelaxationAttr()
        self.assertTrue(attr)
        self.assertAlmostEqual(attr.Get(), 0.4, places=5)

        success = attr.Set(0.3)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), 0.3, places=5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_joint_linear_compliance(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdJointLinearComplianceAttr()
        self.assertTrue(attr)
        self.assertAlmostEqual(attr.Get(), 0.0, places=5)

        success = attr.Set(0.001)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), 0.001, places=5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_joint_angular_compliance(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdJointAngularComplianceAttr()
        self.assertTrue(attr)
        self.assertAlmostEqual(attr.Get(), 0.0, places=5)

        success = attr.Set(0.002)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), 0.002, places=5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_rigid_contact_relaxation(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdRigidContactRelaxationAttr()
        self.assertTrue(attr)
        self.assertAlmostEqual(attr.Get(), 0.8, places=5)

        success = attr.Set(0.9)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), 0.9, places=5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_rigid_contact_con_weighting(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdRigidContactConWeightingAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.Get(), True)

        success = attr.Set(False)
        self.assertTrue(success)
        self.assertEqual(attr.Get(), False)

    def test_angular_damping(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdAngularDampingAttr()
        self.assertTrue(attr)
        self.assertAlmostEqual(attr.Get(), 0.0, places=5)

        success = attr.Set(0.1)
        self.assertTrue(success)
        self.assertAlmostEqual(attr.Get(), 0.1, places=5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_restitution_enabled(self):
        attr = XpbdSceneAPI.Apply(self.scene).GetXpbdRestitutionEnabledAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.Get(), False)

        success = attr.Set(True)
        self.assertTrue(success)
        self.assertEqual(attr.Get(), True)


if __name__ == "__main__":
    unittest.main()
