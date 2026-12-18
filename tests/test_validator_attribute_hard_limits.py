# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade
from validator_test_case import ValidatorTestCase, run_python

from newton_usd_schemas import validators

ERROR = "AttributeOutsideHardLimits"


class TestAttributeHardLimitsValidator(ValidatorTestCase):
    validator_name = validators.ATTRIBUTE_HARD_LIMITS_VALIDATOR

    def setUp(self):
        super().setUp()
        self.prim: Usd.Prim = UsdGeom.Cube.Define(self.stage, "/Collider").GetPrim()
        self.prim.ApplyAPI("NewtonCollisionAPI")
        self.gap: Usd.Attribute = self.prim.GetAttribute("newton:contactGap")

    def test_unauthored_value(self):
        self.assertFalse(self.gap.HasAuthoredValue())
        self.assertEqual(self.validate(self.prim), [])

    def test_blocked_value(self):
        self.gap.Block()
        self.assertEqual(self.validate(self.prim), [])

    def test_sentinel_fallback(self):
        self.assertEqual(self.gap.GetHardLimits().GetMinimum(), 0.0)
        self.gap.Set(-math.inf)
        self.assertEqual(self.validate(self.prim), [])

    def test_at_minimum(self):
        self.gap.Set(0.0)
        self.assertEqual(self.validate(self.prim), [])

    def test_above_minimum(self):
        self.gap.Set(0.01)
        self.assertEqual(self.validate(self.prim), [])

    def test_infinity_without_maximum(self):
        self.gap.Set(math.inf)
        self.assertEqual(self.validate(self.prim), [])

    def test_below_minimum(self):
        self.gap.Set(-0.01)
        self.assertEqual(self.validate(self.prim), [(ERROR, self.gap.GetPath())])

    def test_nan(self):
        self.gap.Set(math.nan)
        self.assertEqual(self.validate(self.prim), [(ERROR, self.gap.GetPath())])

    def test_at_maximum(self):
        scene = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()
        scene.ApplyAPI("NewtonXpbdSceneAPI")
        attr = scene.GetAttribute("newton:xpbd:softBodyRelaxation")
        self.assertEqual(attr.GetHardLimits().GetMaximum(), 1.0)
        attr.Set(1.0)
        self.assertEqual(self.validate(scene), [])

    def test_above_maximum(self):
        scene = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()
        scene.ApplyAPI("NewtonXpbdSceneAPI")
        attr = scene.GetAttribute("newton:xpbd:softBodyRelaxation")
        attr.Set(1.5)
        self.assertEqual(self.validate(scene), [(ERROR, attr.GetPath())])

    def test_integer_within_limits(self):
        self.prim.ApplyAPI("NewtonSDFCollisionAPI")
        self.prim.GetAttribute("newton:sdfMaxResolution").Set(8)
        self.assertEqual(self.validate(self.prim), [])

    def test_integer_outside_limits(self):
        self.prim.ApplyAPI("NewtonSDFCollisionAPI")
        attr = self.prim.GetAttribute("newton:sdfMaxResolution")
        attr.Set(0)
        self.assertEqual(self.validate(self.prim), [(ERROR, attr.GetPath())])

    def test_minus_one_sentinels(self):
        """Accept the -1 fallback of the integer attributes that use it as a sentinel, and report values below their minimum."""
        cases = [
            (UsdPhysics.Scene, "NewtonSceneAPI", "newton:maxSolverIterations", 0),
            (UsdPhysics.Scene, "NewtonMPMSceneAPI", "newton:mpm:maxActiveCellCount", 1),
            (UsdPhysics.Scene, "NewtonCollisionPipelineAPI", "newton:collision:maxRigidContacts", 0),
            (UsdPhysics.Scene, "NewtonCollisionPipelineAPI", "newton:collision:maxSoftContacts", 0),
            (UsdPhysics.Scene, "NewtonCollisionPipelineAPI", "newton:collision:maxShapePairs", 1),
            (UsdPhysics.Scene, "NewtonCollisionPipelineAPI", "newton:collision:maxTrianglePairs", 1),
            (UsdGeom.Mesh, "NewtonMeshCollisionAPI", "newton:maxHullVertices", 4),
        ]
        for prim_type, schema, name, minimum in cases:
            with self.subTest(attribute=name):
                stage = Usd.Stage.CreateInMemory()
                prim = prim_type.Define(stage, "/Prim").GetPrim()
                prim.ApplyAPI(schema)
                attr = prim.GetAttribute(name)
                self.assertEqual(attr.Get(), -1)
                self.assertEqual(attr.GetHardLimits().GetMinimum(), minimum)
                attr.Set(-1)
                self.assertEqual(self.validate(prim), [])
                attr.Set(minimum)
                self.assertEqual(self.validate(prim), [])
                # The value below the minimum, other than the -1 sentinel
                attr.Set(minimum - 1 if minimum > 0 else -2)
                self.assertEqual(self.validate(prim), [(ERROR, attr.GetPath())])

    def test_soft_limits_are_not_validated(self):
        margin = self.prim.GetAttribute("newton:contactMargin")
        self.assertEqual(margin.GetSoftLimits().GetMinimum(), 0.0)
        margin.Set(-0.01)
        self.assertEqual(self.validate(self.prim), [])

    def test_inherited_by_mesh_collision_api(self):
        prim = UsdGeom.Mesh.Define(self.stage, "/Mesh").GetPrim()
        prim.ApplyAPI("NewtonMeshCollisionAPI")
        gap = prim.GetAttribute("newton:contactGap")
        gap.Set(-1.0)
        self.assertEqual(self.validate(prim), [(ERROR, gap.GetPath())])

    def test_inherited_by_sdf_collision_api(self):
        prim = UsdGeom.Mesh.Define(self.stage, "/Mesh").GetPrim()
        prim.ApplyAPI("NewtonSDFCollisionAPI")
        gap = prim.GetAttribute("newton:contactGap")
        gap.Set(-1.0)
        self.assertEqual(self.validate(prim), [(ERROR, gap.GetPath())])

    def test_time_samples(self):
        self.gap.Set(0.0, 0.0)
        self.gap.Set(-1.0, 1.0)
        self.gap.Set(-2.0, 2.0)
        errors = self.validator.Validate(self.prim)
        self.assertEqual(len(errors), 1)
        self.assertIn("at time 1.0", errors[0].GetMessage())

    def test_custom_attribute_within_limits(self):
        attr = self.prim.CreateAttribute("custom:value", Sdf.ValueTypeNames.Float)
        attr.GetHardLimits().SetMinimum(0.0)
        attr.GetHardLimits().SetMaximum(1.0)
        attr.Set(0.5)
        self.assertEqual(self.validate(self.prim), [])

    def test_custom_attribute_outside_limits(self):
        attr = self.prim.CreateAttribute("custom:value", Sdf.ValueTypeNames.Float)
        attr.GetHardLimits().SetMinimum(0.0)
        attr.GetHardLimits().SetMaximum(1.0)
        attr.Set(-math.inf)
        self.assertEqual(self.validate(self.prim), [(ERROR, attr.GetPath())])

    def test_multiple_attributes(self):
        self.prim.ApplyAPI("NewtonSDFCollisionAPI")
        self.gap.Set(-1.0)
        resolution = self.prim.GetAttribute("newton:sdfMaxResolution")
        resolution.Set(0)
        self.assertEqual(sorted(self.validate(self.prim)), sorted([(ERROR, self.gap.GetPath()), (ERROR, resolution.GetPath())]))

    def curves_material(self, path: str = "/CableMaterial") -> Usd.Prim:
        material = UsdShade.Material.Define(self.stage, path).GetPrim()
        material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        return material

    def test_vector_within_limits(self):
        """Accept a vector attribute whose components all lie within its hard limits."""
        material = self.curves_material()
        attr = material.GetAttribute("newton:vbd:rod:relaxationTime")
        self.assertEqual(attr.GetHardLimits().GetMinimum(), Gf.Vec4f(0.0))
        attr.Set(Gf.Vec4f(0.0, 0.5, 2.0, math.inf))
        self.assertEqual(self.validate(material), [])

    def test_vector_below_minimum(self):
        """Report a vector attribute when any component falls below its hard minimum."""
        material = self.curves_material()
        attr = material.GetAttribute("newton:vbd:rod:bendRelaxationRatio")
        for bad in (-0.5, -math.inf):
            with self.subTest(bad=bad):
                attr.Set(Gf.Vec4f(1.0, bad, 0.0, 0.0))
                self.assertEqual(self.validate(material), [(ERROR, attr.GetPath())])

    def test_vector_nan(self):
        """Report a vector attribute when any component is NaN."""
        material = self.curves_material()
        attr = material.GetAttribute("newton:vbd:rod:twistRelaxationRatio")
        attr.Set(Gf.Vec4f(0.0, 0.0, math.nan, 0.0))
        self.assertEqual(self.validate(material), [(ERROR, attr.GetPath())])

    def test_vector_above_maximum(self):
        """Compare each component with its own bounds, and report a vector attribute when any component exceeds its hard maximum."""
        attr = self.prim.CreateAttribute("custom:vec3", Sdf.ValueTypeNames.Float3)
        attr.GetHardLimits().SetMinimum(Gf.Vec3f(0.0, -1.0, 0.0))
        attr.GetHardLimits().SetMaximum(Gf.Vec3f(1.0, 0.0, 2.0))
        attr.Set(Gf.Vec3f(1.0, -1.0, 2.0))
        self.assertEqual(self.validate(self.prim), [])
        attr.Set(Gf.Vec3f(1.0, -1.0, 2.5))
        self.assertEqual(self.validate(self.prim), [(ERROR, attr.GetPath())])

    def test_vector_time_samples_after_mismatched_default(self):
        """Ignore a mismatched scalar default and still report the first vector time sample outside its hard limits."""
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            material = UsdShade.Material.Define(self.stage, "/Scalar").GetPrim()
            material.CreateAttribute("newton:vbd:rod:relaxationTime", Sdf.ValueTypeNames.Float).Set(-1.0)
        material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        attr = material.GetAttribute("newton:vbd:rod:relaxationTime")
        self.assertEqual(attr.GetHardLimits().GetMinimum(), Gf.Vec4f(0.0))
        self.assertEqual(attr.Get(), -1.0)
        self.assertEqual(self.validate(material), [])
        attr.Set(Gf.Vec4f(1.0), 0.0)
        attr.Set(Gf.Vec4f(0.0, -1.0, 0.0, 0.0), 1.0)
        attr.Set(Gf.Vec4f(-2.0), 2.0)
        errors = self.validator.Validate(material)
        self.assertEqual(len(errors), 1)
        self.assertIn("at time 1.0", errors[0].GetMessage())

    def test_mismatched_values_and_limits_are_ignored(self):
        """Ignore non-numeric or matrix values and values whose shape differs from that of their hard limits."""
        flag = self.prim.CreateAttribute("custom:flag", Sdf.ValueTypeNames.Bool)
        flag.SetMetadata("limits", {"hard": {"minimum": 1}})
        flag.Set(False)
        matrix = self.prim.CreateAttribute("custom:matrix", Sdf.ValueTypeNames.Matrix2d)
        matrix.SetMetadata("limits", {"hard": {"minimum": Gf.Matrix2d(0.0)}})
        matrix.Set(Gf.Matrix2d(-1.0))
        vec = self.prim.CreateAttribute("custom:vec4", Sdf.ValueTypeNames.Float4)
        vec.SetMetadata("limits", {"hard": {"minimum": 0.0}})
        vec.Set(Gf.Vec4f(-1.0, 0.0, 0.0, 0.0))
        capped = self.prim.CreateAttribute("custom:capped", Sdf.ValueTypeNames.Float4)
        capped.SetMetadata("limits", {"hard": {"maximum": 1.0}})
        capped.Set(Gf.Vec4f(2.0, 0.0, 0.0, 0.0))
        self.assertEqual(self.validate(self.prim), [])

    def test_selected_by_keyword(self):
        self.gap.Set(-1.0)
        self.assertEqual(self.validate_with_keywords("AttributeLimits"), [ERROR])

    def test_defers_to_openusd_validator(self):
        result = run_python("""
            from pxr import Sdf, Usd, UsdGeom, UsdValidation

            def openusd_task(prim, time_range):
                site = UsdValidation.ValidationErrorSite(prim.GetStage(), prim.GetPath())
                return [UsdValidation.ValidationError("FromOpenUSD", UsdValidation.ValidationErrorType.Error, [site], "")]

            registry = UsdValidation.ValidationRegistry()
            registry.RegisterPrimValidator(UsdValidation.ValidatorMetadata(name="usdValidation:AttributeHardLimits"), openusd_task)

            import newton_usd_schemas.validators

            stage = Usd.Stage.CreateInMemory()
            prim = UsdGeom.Cube.Define(stage, "/Cube").GetPrim()
            validator = registry.GetOrLoadValidatorByName(newton_usd_schemas.validators.ATTRIBUTE_HARD_LIMITS_VALIDATOR)
            names = [error.GetName() for error in validator.Validate(prim)]
            assert names == ["FromOpenUSD"], names
            """)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
