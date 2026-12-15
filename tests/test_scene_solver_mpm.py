# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics, Vt

from newton_usd_schemas import MPMSceneAPI, SceneAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonMPMSceneAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.scene: Usd.Prim = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonMPMSceneAPI")
        self.assertEqual(plug_type.typeName, "NewtonMPMSceneAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonMPMSceneAPI")
        self.assertEqual(schema_type, Tokens.NewtonMPMSceneAPI)

    def test_api_application(self):
        self.assertTrue(MPMSceneAPI.CanApply(self.scene))
        self.assertTrue(MPMSceneAPI.Apply(self.scene))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonSceneAPI))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonMPMSceneAPI))
        self.assertTrue(SceneAPI(self.scene).GetMaxSolverIterationsAttr())
        self.assertFalse(self.scene.HasAttribute("newton:mpm:maxIterations"))

    def test_api_limitations(self):
        prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotScene").GetPrim()
        self.assertFalse(MPMSceneAPI.CanApply(prim))

    def test_tolerance(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmToleranceAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0e-4, places=7)

        self.assertTrue(attr.Set(1.0e-5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0e-5, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_rheology_solvers(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmRheologySolversAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Vt.TokenArray([Tokens.auto_]))

        solvers = Vt.TokenArray([Tokens.conjugate_gradient, Tokens.auto_])
        self.assertTrue(attr.Set(solvers))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), solvers)
        self.assertEqual(
            set(attr.GetMetadata("allowedTokens")),
            {
                Tokens.auto_,
                Tokens.gauss_seidel,
                Tokens.gauss_seidel_soa,
                Tokens.gauss_seidel_batched,
                Tokens.jacobi,
                Tokens.conjugate_gradient,
                Tokens.conjugate_residual,
                Tokens.generalized_minimal_residual,
            },
        )

    def test_voxel_size(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmVoxelSizeAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        self.assertTrue(attr.Set(0.05))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.05)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_grid_type(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmGridTypeAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.sparse)

        self.assertTrue(attr.Set(Tokens.dense))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.dense)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.sparse, Tokens.dense, Tokens.fixed})

    def test_grid_padding(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmGridPaddingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 0)

        self.assertTrue(attr.Set(2))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 2)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0)
            self.assertIsNone(hard.GetMaximum())

    def test_max_active_cell_count(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmMaxActiveCellCountAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        self.assertTrue(attr.Set(1024))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 1024)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 1)
            self.assertIsNone(hard.GetMaximum())

    def test_transfer_scheme(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmTransferSchemeAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.apic)

        self.assertTrue(attr.Set(Tokens.pic))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.pic)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.apic, Tokens.pic})

    def test_integration_scheme(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmIntegrationSchemeAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.pic)

        self.assertTrue(attr.Set(Tokens.gimp))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.gimp)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.pic, Tokens.gimp})

    def test_critical_fraction(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmCriticalFractionAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(0.25))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.25)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_air_drag(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmAirDragAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        self.assertTrue(attr.Set(0.1))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.1)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_collider_basis_type(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmColliderBasisTypeAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.serendipity)

        self.assertTrue(attr.Set(Tokens.particle))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.particle)
        self.assertEqual(
            set(attr.GetMetadata("allowedTokens")),
            {Tokens.linear, Tokens.trilinear, Tokens.bspline, Tokens.serendipity, Tokens.particle},
        )

    def test_collider_basis_order(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmColliderBasisOrderAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 2)

        self.assertTrue(attr.Set(3))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 3)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0)
            self.assertIsNone(hard.GetMaximum())

    def test_collider_discontinuous_basis(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmColliderDiscontinuousBasisAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

        self.assertTrue(attr.Set(True))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

    def test_strain_basis_type(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmStrainBasisTypeAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.linear)

        self.assertTrue(attr.Set(Tokens.trilinear))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.trilinear)
        self.assertEqual(
            set(attr.GetMetadata("allowedTokens")),
            {Tokens.linear, Tokens.trilinear, Tokens.particle},
        )

    def test_strain_basis_order(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmStrainBasisOrderAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 0)

        self.assertTrue(attr.Set(1))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 1)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0)
            self.assertIsNone(hard.GetMaximum())

    def test_strain_discontinuous_basis(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmStrainDiscontinuousBasisAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

        self.assertTrue(attr.Set(True))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

    def test_velocity_basis_type(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmVelocityBasisTypeAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.trilinear)

        self.assertTrue(attr.Set(Tokens.bspline))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.bspline)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.trilinear, Tokens.bspline})

    def test_velocity_basis_order(self):
        attr = MPMSceneAPI.Apply(self.scene).GetMpmVelocityBasisOrderAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 1)

        self.assertTrue(attr.Set(3))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 3)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 1)
            self.assertEqual(hard.GetMaximum(), 3)


if __name__ == "__main__":
    unittest.main()
