# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import SceneAPI, Tokens, VbdSceneAPI

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonVbdSceneAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.scene: Usd.Prim = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonVbdSceneAPI")
        self.assertEqual(plug_type.typeName, "NewtonVbdSceneAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonVbdSceneAPI")
        self.assertEqual(schema_type, Tokens.NewtonVbdSceneAPI)

    def test_api_application(self):
        self.assertTrue(VbdSceneAPI.CanApply(self.scene))
        self.assertTrue(VbdSceneAPI.Apply(self.scene))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonSceneAPI))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonVbdSceneAPI))
        self.assertTrue(SceneAPI(self.scene).GetMaxSolverIterationsAttr())
        self.assertFalse(self.scene.HasAttribute("newton:vbd:iterations"))

    def test_api_limitations(self):
        prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotScene").GetPrim()
        self.assertFalse(VbdSceneAPI.CanApply(prim))

    # -- rigid / compliant ALM ---------------------------------------------

    def test_rigid_contact_history(self):
        attr = VbdSceneAPI.Apply(self.scene).GetVbdRigidContactHistoryAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

        self.assertTrue(attr.Set(True))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

    def test_rigid_joint_linear_stiffness(self):
        attr = VbdSceneAPI.Apply(self.scene).GetVbdRigidJointLinearStiffnessAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 100000.0, places=1)

        self.assertTrue(attr.Set(50000.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 50000.0, places=1)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_rigid_joint_angular_stiffness(self):
        attr = VbdSceneAPI.Apply(self.scene).GetVbdRigidJointAngularStiffnessAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 100000.0, places=1)

        self.assertTrue(attr.Set(50000.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 50000.0, places=1)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_rigid_joint_linear_damping(self):
        attr = VbdSceneAPI.Apply(self.scene).GetVbdRigidJointLinearDampingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        self.assertTrue(attr.Set(1.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_rigid_joint_angular_damping(self):
        attr = VbdSceneAPI.Apply(self.scene).GetVbdRigidJointAngularDampingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        self.assertTrue(attr.Set(1.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())


if __name__ == "__main__":
    unittest.main()
