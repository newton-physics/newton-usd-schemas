# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Gf, Plug, Sdf, Usd, UsdShade

import newton_usd_schemas  # noqa: F401

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonCurvesDeformableMaterialAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.material = UsdShade.Material.Define(self.stage, "/CableMaterial").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsCurvesDeformableMaterialAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsCurvesDeformableMaterialAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsCurvesDeformableMaterialAPI")
        self.assertEqual(schema_type, "NewtonCurvesDeformableMaterialAPI")

    def test_api_application(self):
        self.assertFalse(self.material.HasAPI("NewtonCurvesDeformableMaterialAPI"))
        self.material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        self.assertTrue(self.material.HasAPI("PhysicsMaterialAPI"))
        self.assertTrue(self.material.HasAPI("NewtonCurvesDeformableMaterialAPI"))

        for name in (
            "newton:curvesStretchDamping",
            "newton:curvesShearDamping",
            "newton:curvesBendDamping",
            "newton:curvesTwistDamping",
            "newton:curvesRelaxationTime",
            "newton:curvesBendRelaxationRatio",
            "newton:curvesTwistRelaxationRatio",
            "newton:curvesStretchRelaxationRatio",
            "newton:curvesBendRelaxationStiffness",
            "newton:curvesTwistRelaxationStiffness",
            "newton:curvesStretchRelaxationStiffness",
            "newton:curvesDahlMaxPersistentCurvature",
            "newton:curvesDahlTransitionCurvature",
        ):
            self.assertTrue(self.material.HasAttribute(name), name)

    def test_api_limitations(self):
        prim = self.stage.DefinePrim("/NotMaterial", "Xform")
        self.assertFalse(prim.CanApplyAPI("NewtonCurvesDeformableMaterialAPI"))
        self.assertTrue(self.material.CanApplyAPI("NewtonCurvesDeformableMaterialAPI"))

    def test_curves_stretch_damping(self):
        self.assertFalse(self.material.HasAttribute("newton:curvesStretchDamping"))

        self.material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        attr = self.material.GetAttribute("newton:curvesStretchDamping")
        self.assertIsNotNone(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.01)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.01)

        if USD_HAS_LIMITS:
            soft = attr.GetSoftLimits()
            self.assertTrue(soft.IsValid())
            self.assertAlmostEqual(soft.GetMinimum(), 0.0)
            self.assertIsNone(soft.GetMaximum())

    def test_curves_shear_damping(self):
        self.assertFalse(self.material.HasAttribute("newton:curvesShearDamping"))

        self.material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        attr = self.material.GetAttribute("newton:curvesShearDamping")
        self.assertIsNotNone(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.02)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.02)

        if USD_HAS_LIMITS:
            soft = attr.GetSoftLimits()
            self.assertTrue(soft.IsValid())
            self.assertAlmostEqual(soft.GetMinimum(), 0.0)
            self.assertIsNone(soft.GetMaximum())

    def test_curves_bend_damping(self):
        self.assertFalse(self.material.HasAttribute("newton:curvesBendDamping"))

        self.material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        attr = self.material.GetAttribute("newton:curvesBendDamping")
        self.assertIsNotNone(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.03)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.03)

        if USD_HAS_LIMITS:
            soft = attr.GetSoftLimits()
            self.assertTrue(soft.IsValid())
            self.assertAlmostEqual(soft.GetMinimum(), 0.0)
            self.assertIsNone(soft.GetMaximum())

    def test_curves_twist_damping(self):
        self.assertFalse(self.material.HasAttribute("newton:curvesTwistDamping"))

        self.material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        attr = self.material.GetAttribute("newton:curvesTwistDamping")
        self.assertIsNotNone(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.04)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.04)

        if USD_HAS_LIMITS:
            soft = attr.GetSoftLimits()
            self.assertTrue(soft.IsValid())
            self.assertAlmostEqual(soft.GetMinimum(), 0.0)
            self.assertIsNone(soft.GetMaximum())

    def check_coefficient(self, suffix: str, type_name: Sdf.ValueTypeName, zero, value) -> None:
        name = f"newton:curves{suffix}"
        self.assertFalse(self.material.HasAttribute(name))

        self.material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        attr = self.material.GetAttribute(name)
        self.assertIsNotNone(attr)
        self.assertEqual(attr.GetTypeName(), type_name)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), zero)

        self.assertTrue(attr.Set(value))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), value)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), zero)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), zero)

    def test_curves_relaxation_time(self):
        """Author per-branch relaxation times with nonnegative hard limits."""
        self.check_coefficient("RelaxationTime", Sdf.ValueTypeNames.Float4, Gf.Vec4f(0.0), Gf.Vec4f(1.0, 0.5, 0.0, 0.0))

    def test_curves_bend_relaxation_ratio(self):
        """Author per-branch bend stiffness ratios with nonnegative hard limits."""
        self.check_coefficient("BendRelaxationRatio", Sdf.ValueTypeNames.Float4, Gf.Vec4f(0.0), Gf.Vec4f(1.0, 0.5, 0.0, 0.0))

    def test_curves_twist_relaxation_ratio(self):
        """Author per-branch twist stiffness ratios with nonnegative hard limits."""
        self.check_coefficient("TwistRelaxationRatio", Sdf.ValueTypeNames.Float4, Gf.Vec4f(0.0), Gf.Vec4f(1.0, 0.5, 0.0, 0.0))

    def test_curves_stretch_relaxation_ratio(self):
        """Author per-branch stretch stiffness ratios with nonnegative hard limits."""
        self.check_coefficient("StretchRelaxationRatio", Sdf.ValueTypeNames.Float4, Gf.Vec4f(0.0), Gf.Vec4f(1.0, 0.5, 0.0, 0.0))

    def test_curves_bend_relaxation_stiffness(self):
        """Author per-branch absolute bend stiffnesses with nonnegative hard limits."""
        self.check_coefficient("BendRelaxationStiffness", Sdf.ValueTypeNames.Float4, Gf.Vec4f(0.0), Gf.Vec4f(0.0, 0.25, 0.0, 0.5))

    def test_curves_twist_relaxation_stiffness(self):
        """Author per-branch absolute twist stiffnesses with nonnegative hard limits."""
        self.check_coefficient("TwistRelaxationStiffness", Sdf.ValueTypeNames.Float4, Gf.Vec4f(0.0), Gf.Vec4f(0.0, 0.25, 0.0, 0.5))

    def test_curves_stretch_relaxation_stiffness(self):
        """Author per-branch absolute stretch stiffnesses with nonnegative hard limits."""
        self.check_coefficient("StretchRelaxationStiffness", Sdf.ValueTypeNames.Float4, Gf.Vec4f(0.0), Gf.Vec4f(0.0, 0.25, 0.0, 0.5))

    def test_curves_dahl_max_persistent_curvature(self):
        """Author the curvature scale used to compute the saturation moment."""
        self.check_coefficient("DahlMaxPersistentCurvature", Sdf.ValueTypeNames.Float, 0.0, 0.25)

    def test_curves_dahl_transition_curvature(self):
        """Author the curvature scale for loading and reversal."""
        self.check_coefficient("DahlTransitionCurvature", Sdf.ValueTypeNames.Float, 0.0, 0.125)


if __name__ == "__main__":
    unittest.main()
