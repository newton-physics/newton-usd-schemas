# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Sdf, UsdGeom, UsdPhysics
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import MeshCollisionAPI, SDFCollisionAPI, Tokens, validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

MESH_API = "SdfHasNewtonMeshAPI"
APPROXIMATION = "SdfHasMeshApproximation"


class TestSdfCollisionValidator(ValidatorTestCase):
    validator_name = validators.SDF_COLLISION_VALIDATOR

    def setUp(self):
        super().setUp()
        self.prim = UsdGeom.Mesh.Define(self.stage, "/Collider").GetPrim()
        SDFCollisionAPI.Apply(self.prim)

    def test_valid_sdf_collision(self):
        self.assertEqual(self.validate(self.prim), [])

    def test_approximation_none(self):
        mesh_api = UsdPhysics.MeshCollisionAPI.Apply(self.prim)
        mesh_api.CreateApproximationAttr().Set(UsdPhysics.Tokens.none)
        self.assertEqual(self.validate(self.prim), [])

    def test_approximation_blocked(self):
        mesh_api = UsdPhysics.MeshCollisionAPI.Apply(self.prim)
        mesh_api.CreateApproximationAttr().Block()
        self.assertEqual(self.validate(self.prim), [])

    def test_mesh_collision_api(self):
        MeshCollisionAPI.Apply(self.prim)
        self.assertEqual(self.validate(self.prim), [(MESH_API, self.prim.GetPath())])

    def test_approximation_not_none(self):
        mesh_api = UsdPhysics.MeshCollisionAPI.Apply(self.prim)
        attr = mesh_api.CreateApproximationAttr()
        attr.Set(UsdPhysics.Tokens.convexHull)
        self.assertEqual(self.validate(self.prim), [(APPROXIMATION, attr.GetPath())])
        self.assertEqual(self.validate_severities(self.prim), [(APPROXIMATION, "Warn")])

    def test_mesh_collision_api_and_approximation(self):
        MeshCollisionAPI.Apply(self.prim)
        attr = UsdPhysics.MeshCollisionAPI(self.prim).GetApproximationAttr()
        attr.Set(UsdPhysics.Tokens.convexDecomposition)
        self.assertEqual(
            self.validate(self.prim),
            [(MESH_API, self.prim.GetPath()), (APPROXIMATION, attr.GetPath())],
        )

    def test_message(self):
        MeshCollisionAPI.Apply(self.prim)
        UsdPhysics.MeshCollisionAPI(self.prim).GetApproximationAttr().Set(UsdPhysics.Tokens.convexHull)
        mesh_finding, approx_finding = self.validator.Validate(self.prim)
        self.assertEqual(mesh_finding.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(mesh_finding.GetFixersByErrorName(), [])
        for text in ["/Collider", Tokens.NewtonSDFCollisionAPI, Tokens.NewtonMeshCollisionAPI]:
            self.assertIn(text, mesh_finding.GetMessage())
        self.assertEqual(approx_finding.GetType(), UsdValidation.ValidationErrorType.Warn)
        self.assertEqual(approx_finding.GetFixersByErrorName(), [])
        for text in ["/Collider", UsdPhysics.Tokens.physicsApproximation, UsdPhysics.Tokens.convexHull, Tokens.NewtonSDFCollisionAPI]:
            self.assertIn(text, approx_finding.GetMessage())

    def test_requires_api(self):
        """Ignore a prim without NewtonSDFCollisionAPI."""
        prim = UsdGeom.Mesh.Define(self.stage, "/Mesh").GetPrim()
        MeshCollisionAPI.Apply(prim)
        UsdPhysics.MeshCollisionAPI(prim).GetApproximationAttr().Set(UsdPhysics.Tokens.convexHull)
        self.assertEqual(self.validate(prim), [])

    def test_approximation_ignored_on_non_mesh(self):
        """Newton reads physics:approximation only for mesh shapes, so it is not reported on another Gprim."""
        cube = UsdGeom.Cube.Define(self.stage, "/Cube").GetPrim()
        SDFCollisionAPI.Apply(cube)
        cube.CreateAttribute(UsdPhysics.Tokens.physicsApproximation, Sdf.ValueTypeNames.Token).Set(UsdPhysics.Tokens.convexHull)
        self.assertEqual(self.validate(cube), [])

    def test_selected_by_keywords(self):
        MeshCollisionAPI.Apply(self.prim)
        for keyword in ["NewtonSDFCollisionAPI", "NewtonCollision", "NewtonValidators"]:
            with self.subTest(keyword=keyword):
                self.assertIn(MESH_API, self.validate_with_keywords(keyword))


if __name__ == "__main__":
    unittest.main()
