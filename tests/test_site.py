# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import SiteAPI, Tokens


class TestNewtonSiteAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = UsdGeom.Sphere.Define(self.stage, "/Site").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonSiteAPI")
        self.assertEqual(plug_type.typeName, "NewtonSiteAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonSiteAPI")
        self.assertEqual(schema_type, Tokens.NewtonSiteAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonSiteAPI))
        self.assertTrue(SiteAPI.Apply(self.prim))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonSiteAPI))

    def test_presence_only(self):
        SiteAPI.Apply(self.prim)
        site_attrs = [a for a in self.prim.GetAttributes() if a.GetName().startswith("newton:")]
        self.assertEqual(len(site_attrs), 0)

    def test_does_not_inherit_collision(self):
        SiteAPI.Apply(self.prim)
        self.assertFalse(self.prim.HasAPI(UsdPhysics.CollisionAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonCollisionAPI))

    def test_api_limitations(self):
        xform: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/InvalidType").GetPrim()
        self.assertFalse(SiteAPI.CanApply(xform))

    def test_applies_to_various_gprims(self):
        cube = UsdGeom.Cube.Define(self.stage, "/Cube").GetPrim()
        self.assertTrue(SiteAPI.CanApply(cube))
        self.assertTrue(SiteAPI.Apply(cube))
        self.assertTrue(cube.HasAPI(Tokens.NewtonSiteAPI))

        mesh = UsdGeom.Mesh.Define(self.stage, "/Mesh").GetPrim()
        self.assertTrue(SiteAPI.CanApply(mesh))

        capsule = UsdGeom.Capsule.Define(self.stage, "/Capsule").GetPrim()
        self.assertTrue(SiteAPI.CanApply(capsule))

    def test_removal(self):
        SiteAPI.Apply(self.prim)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonSiteAPI))
        self.prim.RemoveAPI(Tokens.NewtonSiteAPI)
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonSiteAPI))


if __name__ == "__main__":
    unittest.main()
