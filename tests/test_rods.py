# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Gf, Plug, Sdf, Usd, UsdGeom, UsdShade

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


class TestNewtonVbdRodAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.curve: Usd.Prim = UsdGeom.BasisCurves.Define(self.stage, "/Cable").GetPrim()

    def test_api_registered(self):
        """Register the VBD rod plugin type and schema identifier."""
        name = "NewtonPhysicsVbdRodAPI"
        self.assertEqual(Plug.Registry().FindTypeByName(name).typeName, name)
        self.assertEqual(Usd.SchemaRegistry().GetSchemaTypeName(name), "NewtonVbdRodAPI")

    def test_api_application(self):
        """Apply the VBD rod API to BasisCurves and expose only its four relaxation properties."""
        self.assertFalse(self.curve.HasAPI("NewtonVbdRodAPI"))
        self.assertTrue(self.curve.CanApplyAPI("NewtonVbdRodAPI"))
        self.assertTrue(self.curve.ApplyAPI("NewtonVbdRodAPI"))
        self.assertTrue(self.curve.HasAPI("NewtonVbdRodAPI"))
        names = [name for name in self.curve.GetPropertyNames() if name.startswith("newton:")]
        self.assertEqual(
            sorted(names),
            [
                "newton:vbd:rod:bendRelaxationRatio",
                "newton:vbd:rod:relaxationTime",
                "newton:vbd:rod:stretchRelaxationRatio",
                "newton:vbd:rod:twistRelaxationRatio",
            ],
        )

    def test_api_limitations(self):
        """Restrict the VBD rod API to BasisCurves prims."""
        for type_name in ("Xform", "Material", "NurbsCurves", "Mesh", "Points", "PhysicsRevoluteJoint"):
            with self.subTest(type_name=type_name):
                prim = self.stage.DefinePrim("/NotBasisCurves", type_name)
                self.assertFalse(prim.CanApplyAPI("NewtonVbdRodAPI"))
                self.stage.RemovePrim("/NotBasisCurves")

    def check_coefficient(self, suffix: str) -> None:
        name = f"newton:vbd:rod:{suffix}"
        self.assertFalse(self.curve.HasAttribute(name))

        self.curve.ApplyAPI("NewtonVbdRodAPI")
        attr = self.curve.GetAttribute(name)
        self.assertIsNotNone(attr)
        self.assertFalse(attr.IsCustom())
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float4)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Gf.Vec4f(0.0))

        value = Gf.Vec4f(1.0, 0.5, 0.0, 0.0)
        self.assertTrue(attr.Set(value))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), value)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), Gf.Vec4f(0.0))
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Gf.Vec4f(0.0))

    def test_relaxation_time(self):
        """Author per-branch relaxation times with nonnegative hard limits."""
        self.check_coefficient("relaxationTime")

    def test_bend_relaxation_ratio(self):
        """Author per-branch bend stiffness ratios with nonnegative hard limits."""
        self.check_coefficient("bendRelaxationRatio")

    def test_twist_relaxation_ratio(self):
        """Author per-branch twist stiffness ratios with nonnegative hard limits."""
        self.check_coefficient("twistRelaxationRatio")

    def test_stretch_relaxation_ratio(self):
        """Author per-branch stretch stiffness ratios with nonnegative hard limits."""
        self.check_coefficient("stretchRelaxationRatio")


if __name__ == "__main__":
    unittest.main()
