# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import SceneAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonSceneAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.scene: Usd.Prim = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonSceneAPI")
        self.assertEqual(plug_type.typeName, "NewtonSceneAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonSceneAPI")
        self.assertEqual(schema_type, Tokens.NewtonSceneAPI)

    def test_api_application(self):
        self.assertTrue(SceneAPI.Apply(self.scene))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonSceneAPI))

    def test_api_limitations(self):
        prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotScene").GetPrim()
        self.assertFalse(SceneAPI.CanApply(prim))

    def test_max_solver_iterations(self):
        self.assertFalse(SceneAPI(self.scene).GetMaxSolverIterationsAttr())

        attr = SceneAPI.Apply(self.scene).GetMaxSolverIterationsAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        success = attr.Set(10)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 10)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0)
            self.assertIsNone(hard.GetMaximum())

    def test_time_steps_per_second(self):
        self.assertFalse(SceneAPI(self.scene).GetTimeStepsPerSecondAttr())

        attr = SceneAPI.Apply(self.scene).GetTimeStepsPerSecondAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 1000)

        success = attr.Set(10000)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 10000)

        # Test rounding down to the nearest integer
        success = attr.Set(0.9)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 1)
            self.assertIsNone(hard.GetMaximum())

    def test_enable_gravity(self):
        self.assertFalse(SceneAPI(self.scene).GetGravityEnabledAttr())

        attr = SceneAPI.Apply(self.scene).GetGravityEnabledAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        success = attr.Set(False)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_deterministic(self):
        self.assertFalse(SceneAPI(self.scene).GetDeterministicAttr())

        attr = SceneAPI.Apply(self.scene).GetDeterministicAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.inherit)

        for token in (Tokens.notGuaranteed, Tokens.runToRun, Tokens.gpuToGpu):
            self.assertTrue(attr.Set(token))
            self.assertTrue(attr.HasAuthoredValue())
            self.assertEqual(attr.Get(), token)


if __name__ == "__main__":
    unittest.main()
