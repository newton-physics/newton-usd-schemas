# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Sdf, Usd, UsdGeom, UsdPhysics
from validator_test_case import ValidatorTestCase, run_python

from newton_usd_schemas import (
    CollisionAPI,
    CollisionPipelineAPI,
    MeshCollisionAPI,
    MPMSceneAPI,
    SceneAPI,
    SDFCollisionAPI,
    XpbdSceneAPI,
    validators,
)

ERROR = "AttributeOutsideHardLimits"


class TestAttributeHardLimitsValidator(ValidatorTestCase):
    validator_name = validators.ATTRIBUTE_HARD_LIMITS_VALIDATOR

    def setUp(self):
        super().setUp()
        self.prim: Usd.Prim = UsdGeom.Cube.Define(self.stage, "/Collider").GetPrim()
        self.gap: Usd.Attribute = CollisionAPI.Apply(self.prim).GetContactGapAttr()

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
        attr = XpbdSceneAPI.Apply(scene).GetXpbdSoftBodyRelaxationAttr()
        self.assertEqual(attr.GetHardLimits().GetMaximum(), 1.0)
        attr.Set(1.0)
        self.assertEqual(self.validate(scene), [])

    def test_above_maximum(self):
        scene = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()
        attr = XpbdSceneAPI.Apply(scene).GetXpbdSoftBodyRelaxationAttr()
        attr.Set(1.5)
        self.assertEqual(self.validate(scene), [(ERROR, attr.GetPath())])

    def test_integer_within_limits(self):
        SDFCollisionAPI.Apply(self.prim).GetSdfMaxResolutionAttr().Set(8)
        self.assertEqual(self.validate(self.prim), [])

    def test_integer_outside_limits(self):
        attr = SDFCollisionAPI.Apply(self.prim).GetSdfMaxResolutionAttr()
        attr.Set(0)
        self.assertEqual(self.validate(self.prim), [(ERROR, attr.GetPath())])

    def test_minus_one_sentinels(self):
        """Accept the -1 fallback of the integer attributes that use it as a sentinel, and report values below their minimum."""
        cases = [
            (UsdPhysics.Scene, SceneAPI, SceneAPI.GetMaxSolverIterationsAttr, 0),
            (UsdPhysics.Scene, MPMSceneAPI, MPMSceneAPI.GetMpmMaxActiveCellCountAttr, 1),
            (UsdPhysics.Scene, CollisionPipelineAPI, CollisionPipelineAPI.GetCollisionMaxRigidContactsAttr, 0),
            (UsdPhysics.Scene, CollisionPipelineAPI, CollisionPipelineAPI.GetCollisionMaxSoftContactsAttr, 0),
            (UsdPhysics.Scene, CollisionPipelineAPI, CollisionPipelineAPI.GetCollisionMaxShapePairsAttr, 1),
            (UsdPhysics.Scene, CollisionPipelineAPI, CollisionPipelineAPI.GetCollisionMaxTrianglePairsAttr, 1),
            (UsdGeom.Mesh, MeshCollisionAPI, MeshCollisionAPI.GetMaxHullVerticesAttr, 4),
        ]
        for prim_type, schema, getter, minimum in cases:
            with self.subTest(attribute=getter.__name__):
                stage = Usd.Stage.CreateInMemory()
                prim = prim_type.Define(stage, "/Prim").GetPrim()
                attr = getter(schema.Apply(prim))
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
        margin = CollisionAPI(self.prim).GetContactMarginAttr()
        self.assertEqual(margin.GetSoftLimits().GetMinimum(), 0.0)
        margin.Set(-0.01)
        self.assertEqual(self.validate(self.prim), [])

    def test_inherited_by_mesh_collision_api(self):
        prim = UsdGeom.Mesh.Define(self.stage, "/Mesh").GetPrim()
        MeshCollisionAPI.Apply(prim)
        gap = CollisionAPI(prim).GetContactGapAttr()
        gap.Set(-1.0)
        self.assertEqual(self.validate(prim), [(ERROR, gap.GetPath())])

    def test_inherited_by_sdf_collision_api(self):
        prim = UsdGeom.Mesh.Define(self.stage, "/Mesh").GetPrim()
        SDFCollisionAPI.Apply(prim)
        gap = CollisionAPI(prim).GetContactGapAttr()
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
        resolution = SDFCollisionAPI.Apply(self.prim).GetSdfMaxResolutionAttr()
        self.gap.Set(-1.0)
        resolution.Set(0)
        self.assertEqual(sorted(self.validate(self.prim)), sorted([(ERROR, self.gap.GetPath()), (ERROR, resolution.GetPath())]))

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
