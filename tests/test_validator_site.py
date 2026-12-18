# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import UsdGeom, UsdPhysics
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

COLLISION = "SiteIsCollider"
MASS = "SiteHasMass"


class TestSiteValidator(ValidatorTestCase):
    validator_name = validators.SITE_VALIDATOR

    def setUp(self):
        super().setUp()
        self.prim = UsdGeom.Sphere.Define(self.stage, "/Site").GetPrim()
        self.prim.ApplyAPI("NewtonSiteAPI")

    def test_valid_site(self):
        self.assertEqual(self.validate(self.prim), [])

    def test_physics_collision_api(self):
        UsdPhysics.CollisionAPI.Apply(self.prim)
        self.assertEqual(self.validate(self.prim), [(COLLISION, self.prim.GetPath())])

    def test_disabled_collider(self):
        """Accept a site whose CollisionAPI has collisionEnabled set to False."""
        collision = UsdPhysics.CollisionAPI.Apply(self.prim)
        collision.GetCollisionEnabledAttr().Set(False)
        self.assertEqual(self.validate(self.prim), [])

    def test_blocked_collision_enabled(self):
        """Accept a site whose CollisionAPI has collisionEnabled blocked."""
        collision = UsdPhysics.CollisionAPI.Apply(self.prim)
        collision.GetCollisionEnabledAttr().Block()
        self.assertEqual(self.validate(self.prim), [])

    def test_enabled_collider(self):
        """Report a site whose CollisionAPI has collisionEnabled explicitly set to True."""
        collision = UsdPhysics.CollisionAPI.Apply(self.prim)
        collision.GetCollisionEnabledAttr().Set(True)
        self.assertEqual(self.validate(self.prim), [(COLLISION, self.prim.GetPath())])

    def test_newton_collision_api(self):
        self.prim.ApplyAPI("NewtonCollisionAPI")
        self.assertEqual(self.validate(self.prim), [(COLLISION, self.prim.GetPath())])

    def test_newton_mesh_collision_api(self):
        mesh = UsdGeom.Mesh.Define(self.stage, "/MeshSite").GetPrim()
        mesh.ApplyAPI("NewtonSiteAPI")
        mesh.ApplyAPI("NewtonMeshCollisionAPI")
        self.assertEqual(self.validate(mesh), [(COLLISION, mesh.GetPath())])

    def test_newton_sdf_collision_api(self):
        self.prim.ApplyAPI("NewtonSDFCollisionAPI")
        self.assertEqual(self.validate(self.prim), [(COLLISION, self.prim.GetPath())])

    def test_physics_mass_api(self):
        UsdPhysics.MassAPI.Apply(self.prim)
        self.assertEqual(self.validate(self.prim), [(MASS, self.prim.GetPath())])

    def test_newton_mass_api(self):
        self.prim.ApplyAPI("NewtonMassAPI")
        self.assertEqual(self.validate(self.prim), [(MASS, self.prim.GetPath())])

    def test_collision_and_mass(self):
        self.prim.ApplyAPI("NewtonCollisionAPI")
        self.prim.ApplyAPI("NewtonMassAPI")
        self.assertEqual(
            self.validate(self.prim),
            [(COLLISION, self.prim.GetPath()), (MASS, self.prim.GetPath())],
        )

    def test_message(self):
        UsdPhysics.CollisionAPI.Apply(self.prim)
        UsdPhysics.MassAPI.Apply(self.prim)
        collision_finding, mass_finding = self.validator.Validate(self.prim)
        self.assertEqual(collision_finding.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(collision_finding.GetFixersByErrorName(), [])
        for text in ["/Site", "NewtonSiteAPI", "collider"]:
            self.assertIn(text, collision_finding.GetMessage())
        self.assertEqual(mass_finding.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(mass_finding.GetFixersByErrorName(), [])
        for text in ["/Site", "NewtonSiteAPI", "mass properties"]:
            self.assertIn(text, mass_finding.GetMessage())

    def test_requires_api(self):
        """Ignore a prim without NewtonSiteAPI."""
        prim = UsdGeom.Sphere.Define(self.stage, "/Collider").GetPrim()
        UsdPhysics.CollisionAPI.Apply(prim)
        UsdPhysics.MassAPI.Apply(prim)
        self.assertEqual(self.validate(prim), [])

    def test_selected_by_keywords(self):
        UsdPhysics.CollisionAPI.Apply(self.prim)
        for keyword in ["NewtonSiteAPI", "NewtonSite", "NewtonValidators"]:
            with self.subTest(keyword=keyword):
                self.assertIn(COLLISION, self.validate_with_keywords(keyword))

    def test_mass_selected_by_keywords(self):
        self.prim.ApplyAPI("NewtonMassAPI")
        for keyword in ["NewtonSiteAPI", "NewtonSite", "NewtonValidators"]:
            with self.subTest(keyword=keyword):
                self.assertIn(MASS, self.validate_with_keywords(keyword))


if __name__ == "__main__":
    unittest.main()
