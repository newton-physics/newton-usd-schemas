# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics, UsdShade

from newton_usd_schemas import CurvesDeformableMaterialAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonCurvesDeformableMaterialAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.material = UsdShade.Material.Define(self.stage, "/CableMaterial").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonCurvesDeformableMaterialAPI")
        self.assertEqual(plug_type.typeName, "NewtonCurvesDeformableMaterialAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonCurvesDeformableMaterialAPI")
        self.assertEqual(schema_type, Tokens.NewtonCurvesDeformableMaterialAPI)

    def test_api_application(self):
        self.assertFalse(self.material.HasAPI(Tokens.NewtonCurvesDeformableMaterialAPI))
        material = CurvesDeformableMaterialAPI.Apply(self.material)
        self.assertTrue(material)
        self.assertTrue(self.material.HasAPI(UsdPhysics.MaterialAPI))
        self.assertTrue(self.material.HasAPI(Tokens.NewtonCurvesDeformableMaterialAPI))

        for attr in (
            material.GetCurvesStretchDampingAttr(),
            material.GetCurvesShearDampingAttr(),
            material.GetCurvesBendDampingAttr(),
            material.GetCurvesTwistDampingAttr(),
        ):
            self.assertTrue(attr, attr.GetName())

    def test_api_limitations(self):
        prim = UsdGeom.Xform.Define(self.stage, "/NotMaterial").GetPrim()
        self.assertFalse(CurvesDeformableMaterialAPI.CanApply(prim))
        self.assertTrue(CurvesDeformableMaterialAPI.CanApply(self.material))

    def test_curves_stretch_damping(self):
        self.assertFalse(CurvesDeformableMaterialAPI(self.material).GetCurvesStretchDampingAttr())

        attr = CurvesDeformableMaterialAPI.Apply(self.material).GetCurvesStretchDampingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.01)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.01)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_curves_shear_damping(self):
        self.assertFalse(CurvesDeformableMaterialAPI(self.material).GetCurvesShearDampingAttr())

        attr = CurvesDeformableMaterialAPI.Apply(self.material).GetCurvesShearDampingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.02)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.02)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_curves_bend_damping(self):
        self.assertFalse(CurvesDeformableMaterialAPI(self.material).GetCurvesBendDampingAttr())

        attr = CurvesDeformableMaterialAPI.Apply(self.material).GetCurvesBendDampingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.03)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.03)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_curves_twist_damping(self):
        self.assertFalse(CurvesDeformableMaterialAPI(self.material).GetCurvesTwistDampingAttr())

        attr = CurvesDeformableMaterialAPI.Apply(self.material).GetCurvesTwistDampingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.04)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.04)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())


if __name__ == "__main__":
    unittest.main()
