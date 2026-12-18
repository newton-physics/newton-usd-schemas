# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import pathlib
import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics, UsdShade, Vt

from newton_usd_schemas import MPMMaterialAPI, MPMSceneAPI, PointsDeformableSimAPI, SceneAPI, Tokens


class TestNewtonPointsDeformableSimAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.points: Usd.Prim = UsdGeom.Points.Define(self.stage, "/Particles").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPointsDeformableSimAPI")
        self.assertEqual(plug_type.typeName, "NewtonPointsDeformableSimAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPointsDeformableSimAPI")
        self.assertEqual(schema_type, Tokens.NewtonPointsDeformableSimAPI)

    def test_api_application(self):
        self.assertTrue(PointsDeformableSimAPI.CanApply(self.points))
        sim = PointsDeformableSimAPI.Apply(self.points)
        self.assertTrue(sim)
        self.assertTrue(self.points.HasAPI(Tokens.NewtonPointsDeformableSimAPI))
        self.assertTrue(sim.GetMassesAttr())
        self.assertFalse(self.points.HasAttribute("physics:masses"))
        self.assertFalse(self.points.HasRelationship(UsdPhysics.Tokens.physicsSimulationOwner))

    def test_api_limitations(self):
        prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotPoints").GetPrim()
        self.assertFalse(PointsDeformableSimAPI.CanApply(prim))

    def test_masses(self):
        attr = PointsDeformableSimAPI.Apply(self.points).GetMassesAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        masses = Vt.FloatArray([0.1, 0.2])
        self.assertTrue(attr.Set(masses))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), masses)

    def test_sand_fixture(self):
        fixture = pathlib.Path(__file__).parent / "assets" / "sand.usda"
        stage = Usd.Stage.Open(fixture.as_posix())
        self.assertTrue(stage)

        scene = stage.GetPrimAtPath("/World/PhysicsScene")
        particles = stage.GetPrimAtPath("/World/Sand")
        sand_material = stage.GetPrimAtPath("/World/SandMaterial")
        dense_material = stage.GetPrimAtPath("/World/DenseSandMaterial")
        subset = UsdGeom.Subset(stage.GetPrimAtPath("/World/Sand/DenseSand"))

        self.assertTrue(scene.HasAPI(Tokens.NewtonSceneAPI))
        self.assertTrue(scene.HasAPI(Tokens.NewtonMPMSceneAPI))
        self.assertTrue(particles.HasAPI(Tokens.NewtonPointsDeformableSimAPI))
        applied_schema_op = particles.GetMetadata("apiSchemas")
        self.assertIn("PhysicsDeformableBodyAPI", applied_schema_op.explicitItems)
        self.assertTrue(sand_material.HasAPI(UsdPhysics.MaterialAPI))
        self.assertTrue(sand_material.HasAPI(Tokens.NewtonMPMMaterialAPI))
        self.assertTrue(dense_material.HasAPI(UsdPhysics.MaterialAPI))
        self.assertTrue(dense_material.HasAPI(Tokens.NewtonMPMMaterialAPI))

        self.assertEqual(UsdGeom.GetStageMetersPerUnit(stage), 1.0)
        self.assertEqual(UsdPhysics.GetStageKilogramsPerUnit(stage), 1.0)
        self.assertEqual(SceneAPI(scene).GetMaxSolverIterationsAttr().Get(), 100)
        mpm_scene = MPMSceneAPI(scene)
        self.assertEqual(
            mpm_scene.GetMpmRheologySolversAttr().Get(),
            Vt.TokenArray([Tokens.conjugate_gradient, Tokens.gauss_seidel]),
        )
        self.assertAlmostEqual(mpm_scene.GetMpmVoxelSizeAttr().Get(), 0.05)
        self.assertEqual(
            particles.GetRelationship(UsdPhysics.Tokens.physicsSimulationOwner).GetTargets(),
            [scene.GetPath()],
        )

        points = UsdGeom.Points(particles)
        self.assertEqual(
            points.GetPointsAttr().Get(),
            Vt.Vec3fArray(
                [
                    (-0.025, -0.025, 0.5),
                    (0.025, -0.025, 0.5),
                    (-0.025, 0.025, 0.5),
                    (0.025, 0.025, 0.5),
                ]
            ),
        )
        self.assertEqual(points.GetVelocitiesAttr().Get(), Vt.Vec3fArray([(0, 0, 0)] * 4))
        self.assertEqual(points.GetWidthsAttr().Get(), Vt.FloatArray([0.05] * 4))
        self.assertEqual(points.GetIdsAttr().Get(), Vt.Int64Array([0, 1, 2, 3]))
        self.assertEqual(
            PointsDeformableSimAPI(particles).GetMassesAttr().Get(),
            Vt.FloatArray([0.2, 0.2, 0.2375, 0.2375]),
        )

        sand_mpm = MPMMaterialAPI(sand_material)
        self.assertAlmostEqual(UsdPhysics.MaterialAPI(sand_material).GetDensityAttr().Get(), 1600.0)
        self.assertAlmostEqual(sand_mpm.GetMpmYoungsModulusAttr().Get(), 1.0e7)
        self.assertAlmostEqual(sand_mpm.GetMpmPoissonsRatioAttr().Get(), 0.3)
        self.assertAlmostEqual(sand_mpm.GetMpmInternalFrictionAttr().Get(), 0.68)
        self.assertAlmostEqual(sand_mpm.GetMpmYieldPressureAttr().Get(), 1.0e5)

        dense_mpm = MPMMaterialAPI(dense_material)
        self.assertAlmostEqual(UsdPhysics.MaterialAPI(dense_material).GetDensityAttr().Get(), 1900.0)
        self.assertAlmostEqual(dense_mpm.GetMpmElasticDampingAttr().Get(), 2000.0)
        self.assertAlmostEqual(dense_mpm.GetMpmYoungsModulusAttr().Get(), 2.0e7)
        self.assertAlmostEqual(dense_mpm.GetMpmPoissonsRatioAttr().Get(), 0.2)
        self.assertAlmostEqual(dense_mpm.GetMpmInitialPlasticVolumeStrainAttr().Get(), 0.975)
        self.assertAlmostEqual(dense_mpm.GetMpmInternalFrictionAttr().Get(), 0.8)
        self.assertAlmostEqual(dense_mpm.GetMpmYieldPressureAttr().Get(), 2.0e5)

        points_binding = UsdShade.MaterialBindingAPI(particles)
        parent_material, _relationship = points_binding.ComputeBoundMaterial("physics")
        self.assertEqual(parent_material.GetPath(), sand_material.GetPath())
        self.assertEqual(
            points_binding.GetMaterialBindSubsetsFamilyType(),
            UsdGeom.Tokens.nonOverlapping,
        )
        self.assertEqual(subset.GetElementTypeAttr().Get(), UsdGeom.Tokens.point)
        self.assertEqual(subset.GetFamilyNameAttr().Get(), UsdShade.Tokens.materialBind)
        self.assertEqual(subset.GetIndicesAttr().Get(), Vt.IntArray([2, 3]))

        subset_binding = UsdShade.MaterialBindingAPI(subset.GetPrim())
        subset_material, _relationship = subset_binding.ComputeBoundMaterial("physics")
        self.assertEqual(subset_material.GetPath(), dense_material.GetPath())


if __name__ == "__main__":
    unittest.main()
