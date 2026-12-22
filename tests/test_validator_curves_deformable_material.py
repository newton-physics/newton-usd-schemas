# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Sdf, Usd, UsdShade
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import CurvesDeformableMaterialAPI, Tokens, validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

PHYSICS_API = "PhysicsCurvesDeformableMaterialAPI"
ERROR = "CurvesDeformableMaterialWithoutPhysicsAPI"


class TestCurvesDeformableMaterialValidator(ValidatorTestCase):
    validator_name = validators.CURVES_DEFORMABLE_MATERIAL_VALIDATOR

    def setUp(self):
        super().setUp()
        self.prim = UsdShade.Material.Define(self.stage, "/World/Material").GetPrim()
        CurvesDeformableMaterialAPI.Apply(self.prim)

    def test_with_physics_api(self):
        self.prim.AddAppliedSchema(PHYSICS_API)
        self.assertEqual(self.validate(self.prim), [])

    def test_without_physics_api(self):
        self.assertEqual(self.validate(self.prim), [(ERROR, self.prim.GetPath())])

    def test_message(self):
        (finding,) = self.validator.Validate(self.prim)
        self.assertEqual(finding.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(finding.GetFixersByErrorName(), [])
        for text in [Tokens.NewtonCurvesDeformableMaterialAPI, "/World/Material", PHYSICS_API]:
            self.assertIn(text, finding.GetMessage())

    def test_physics_api_on_parent(self):
        """Report a material whose parent has the physics schema, which must be on the material itself."""
        self.prim.GetParent().AddAppliedSchema(PHYSICS_API)
        self.assertEqual(self.validate(self.prim), [(ERROR, self.prim.GetPath())])

    def test_other_deformable_material(self):
        """Report a material that has only the physics schema for another kind of deformable."""
        self.prim.AddAppliedSchema("PhysicsVolumeDeformableMaterialAPI")
        self.assertEqual(self.validate(self.prim), [(ERROR, self.prim.GetPath())])

    def test_composed(self):
        """Find the physics schema applied in a weaker layer, and not one that a stronger layer deletes."""
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            self.prim.AddAppliedSchema(PHYSICS_API)
        self.assertEqual(self.validate(self.prim), [])
        order = Sdf.TokenListOp.Create(prependedItems=[Tokens.NewtonCurvesDeformableMaterialAPI], deletedItems=[PHYSICS_API])
        self.prim.SetMetadata("apiSchemas", order)
        self.assertEqual(self.validate(self.prim), [(ERROR, self.prim.GetPath())])

    def test_requires_api(self):
        """Ignore a material without NewtonCurvesDeformableMaterialAPI."""
        prim = UsdShade.Material.Define(self.stage, "/Other").GetPrim()
        self.assertEqual(self.validate(prim), [])

    def test_selected_by_keywords(self):
        for keyword in ["NewtonCurvesDeformableMaterialAPI", "NewtonDeformable", "NewtonValidators"]:
            with self.subTest(keyword=keyword):
                self.assertEqual(self.validate_with_keywords(keyword), [ERROR])


if __name__ == "__main__":
    unittest.main()
