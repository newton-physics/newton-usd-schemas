# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import CollisionAPI, MeshCollisionAPI, SDFCollisionAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonCollisionAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = UsdGeom.Cube.Define(self.stage, "/Collider").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonCollisionAPI")
        self.assertEqual(plug_type.typeName, "NewtonCollisionAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonCollisionAPI")
        self.assertEqual(schema_type, Tokens.NewtonCollisionAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(UsdPhysics.CollisionAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonCollisionAPI))
        api = CollisionAPI.Apply(self.prim)
        self.assertTrue(api)
        self.assertTrue(self.prim.HasAPI(UsdPhysics.CollisionAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonCollisionAPI))

        self.assertTrue(UsdPhysics.CollisionAPI(self.prim).GetCollisionEnabledAttr())
        self.assertTrue(api.GetContactMarginAttr())
        self.assertTrue(api.GetContactGapAttr())
        # SDF/hydro attrs should NOT be present on bare NewtonCollisionAPI
        self.assertFalse(SDFCollisionAPI(self.prim).GetSdfMaxResolutionAttr())
        self.assertFalse(SDFCollisionAPI(self.prim).GetHydroelasticStiffnessAttr())

    def test_api_limitations(self):
        xform: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/InvalidType").GetPrim()
        self.assertFalse(CollisionAPI.CanApply(xform))

    def test_contact_margin(self):
        self.assertFalse(CollisionAPI(self.prim).GetContactMarginAttr())

        attr = CollisionAPI.Apply(self.prim).GetContactMarginAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        success = attr.Set(0.2)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.2)

        if USD_HAS_LIMITS:
            soft = attr.GetSoftLimits()
            self.assertTrue(soft.IsValid())
            self.assertAlmostEqual(soft.GetMinimum(), 0.0)
            self.assertIsNone(soft.GetMaximum())

    def test_contact_gap(self):
        self.assertFalse(CollisionAPI(self.prim).GetContactGapAttr())

        attr = CollisionAPI.Apply(self.prim).GetContactGapAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.1)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.1)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())


class TestNewtonSDFCollisionAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = UsdGeom.Cube.Define(self.stage, "/Collider").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonSDFCollisionAPI")
        self.assertEqual(plug_type.typeName, "NewtonSDFCollisionAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonSDFCollisionAPI")
        self.assertEqual(schema_type, Tokens.NewtonSDFCollisionAPI)

    def test_api_application(self):
        api = SDFCollisionAPI.Apply(self.prim)
        self.assertTrue(api)
        # Should inherit NewtonCollisionAPI and PhysicsCollisionAPI
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonSDFCollisionAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonCollisionAPI))
        self.assertTrue(self.prim.HasAPI(UsdPhysics.CollisionAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonMeshCollisionAPI))

        # SDF attrs
        self.assertTrue(api.GetSdfMaxResolutionAttr())
        self.assertTrue(api.GetSdfTargetVoxelSizeAttr())
        self.assertTrue(api.GetSdfNarrowBandInnerAttr())
        self.assertTrue(api.GetSdfNarrowBandOuterAttr())
        self.assertTrue(api.GetSdfTextureFormatAttr())
        self.assertTrue(api.GetSdfPaddingAttr())
        # Hydroelastic attrs are folded into this API
        self.assertTrue(api.GetHydroelasticEnabledAttr())
        self.assertTrue(api.GetHydroelasticStiffnessAttr())
        # Inherited from NewtonCollisionAPI
        self.assertTrue(CollisionAPI(self.prim).GetContactMarginAttr())
        self.assertTrue(CollisionAPI(self.prim).GetContactGapAttr())

    def test_api_limitations(self):
        xform: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/InvalidType").GetPrim()
        self.assertFalse(SDFCollisionAPI.CanApply(xform))

    def test_sdf_max_resolution(self):
        attr = SDFCollisionAPI.Apply(self.prim).GetSdfMaxResolutionAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 64)

        attr.Set(128)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 128)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 8)
            self.assertIsNone(hard.GetMaximum())

    def test_sdf_target_voxel_size(self):
        attr = SDFCollisionAPI.Apply(self.prim).GetSdfTargetVoxelSizeAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        attr.Set(0.005)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.005)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_sdf_narrow_band_inner(self):
        attr = SDFCollisionAPI.Apply(self.prim).GetSdfNarrowBandInnerAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), -0.1)

        attr.Set(-0.02)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), -0.02)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertIsNone(hard.GetMinimum())
            self.assertAlmostEqual(hard.GetMaximum(), 0.0)

    def test_sdf_narrow_band_outer(self):
        attr = SDFCollisionAPI.Apply(self.prim).GetSdfNarrowBandOuterAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.1)

        attr.Set(0.02)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.02)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_sdf_texture_format(self):
        attr = SDFCollisionAPI.Apply(self.prim).GetSdfTextureFormatAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.uint16)

        attr.Set(Tokens.float32)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.float32)

    def test_sdf_padding(self):
        attr = SDFCollisionAPI.Apply(self.prim).GetSdfPaddingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        attr.Set(0.05)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.05)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_hydroelastic_enabled(self):
        attr = SDFCollisionAPI.Apply(self.prim).GetHydroelasticEnabledAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertFalse(attr.Get())  # opt-in: defaults to false

        attr.Set(True)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertTrue(attr.Get())

    def test_hydroelastic_stiffness(self):
        attr = SDFCollisionAPI.Apply(self.prim).GetHydroelasticStiffnessAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        attr.Set(1e7)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())


class TestNewtonMeshCollisionAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = UsdGeom.Mesh.Define(self.stage, "/Collider").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonMeshCollisionAPI")
        self.assertEqual(plug_type.typeName, "NewtonMeshCollisionAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonMeshCollisionAPI")
        self.assertEqual(schema_type, Tokens.NewtonMeshCollisionAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(UsdPhysics.CollisionAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonCollisionAPI))
        self.assertFalse(self.prim.HasAPI(UsdPhysics.MeshCollisionAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonMeshCollisionAPI))
        api = MeshCollisionAPI.Apply(self.prim)
        self.assertTrue(api)
        self.assertTrue(self.prim.HasAPI(UsdPhysics.CollisionAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonCollisionAPI))
        self.assertTrue(self.prim.HasAPI(UsdPhysics.MeshCollisionAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonMeshCollisionAPI))

        self.assertTrue(UsdPhysics.CollisionAPI(self.prim).GetCollisionEnabledAttr())
        self.assertTrue(CollisionAPI(self.prim).GetContactMarginAttr())
        self.assertTrue(CollisionAPI(self.prim).GetContactGapAttr())
        self.assertTrue(UsdPhysics.MeshCollisionAPI(self.prim).GetApproximationAttr())
        self.assertTrue(api.GetMaxHullVerticesAttr())

    def test_api_limitations(self):
        sphere: Usd.Prim = UsdGeom.Sphere.Define(self.stage, "/Sphere").GetPrim()
        self.assertFalse(MeshCollisionAPI.CanApply(sphere))

    def test_max_hull_vertices(self):
        self.assertFalse(MeshCollisionAPI(self.prim).GetMaxHullVerticesAttr())
        attr = MeshCollisionAPI.Apply(self.prim).GetMaxHullVerticesAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        success = attr.Set(100)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 100)

        # Test rounding down to the nearest integer
        success = attr.Set(0.9)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 0)

        # Test setting to -1
        success = attr.Set(-1)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 4)
            self.assertIsNone(hard.GetMaximum())


if __name__ == "__main__":
    unittest.main()
