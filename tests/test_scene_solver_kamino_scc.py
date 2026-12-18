# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Plug, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade

from newton_usd_schemas import KaminoSccSceneAPI, KaminoSceneAPI, SceneAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonKaminoSccSceneAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.scene: Usd.Prim = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()

    def test_api_registered(self):
        """Register the SCC plugin type and schema identifier."""
        plug_type = Plug.Registry().FindTypeByName("NewtonKaminoSccSceneAPI")
        self.assertEqual(plug_type.typeName, "NewtonKaminoSccSceneAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonKaminoSccSceneAPI")
        self.assertEqual(schema_type, Tokens.NewtonKaminoSccSceneAPI)

    def test_api_application(self):
        """Compose the existing Kamino and Newton scene APIs with SCC."""
        self.assertTrue(KaminoSccSceneAPI.CanApply(self.scene))
        self.assertTrue(KaminoSccSceneAPI.Apply(self.scene))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonKaminoSccSceneAPI))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonKaminoSceneAPI))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonSceneAPI))

    def test_api_limitations(self):
        """Restrict the SCC scene API to PhysicsScene prims."""
        for schema in (UsdGeom.Xform, UsdGeom.Sphere, UsdShade.Material, UsdPhysics.RevoluteJoint):
            with self.subTest(schema=schema.__name__):
                prim = schema.Define(self.stage, "/NotScene").GetPrim()
                self.assertFalse(KaminoSccSceneAPI.CanApply(prim))
                self.stage.RemovePrim("/NotScene")

    def test_max_solver_iterations(self):
        """Author the inherited outer iteration budget with its engine-default sentinel."""
        self.assertFalse(SceneAPI(self.scene).GetMaxSolverIterationsAttr())

        KaminoSccSceneAPI.Apply(self.scene)
        attr = SceneAPI(self.scene).GetMaxSolverIterationsAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Int)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        self.assertTrue(attr.Set(32))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 32)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

    def test_dynamics_solver(self):
        """Default to SCC while preserving inherited metadata and explicit solver choices."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoDynamicsSolverAttr())

        KaminoSccSceneAPI.Apply(self.scene)
        attr = KaminoSceneAPI(self.scene).GetKaminoDynamicsSolverAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Token)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.scc)
        base = Usd.SchemaRegistry().FindAppliedAPIPrimDefinition(Tokens.NewtonKaminoSceneAPI)
        # the schema registry keeps the brief docs of a property, not its full documentation
        brief = base.GetSchemaAttributeSpec(attr.GetName()).customData["userDocBrief"]
        self.assertTrue(brief)
        self.assertEqual(attr.GetCustomData(), {"userDocBrief": brief})

        self.assertTrue(attr.Set(Tokens.scc))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.scc)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.padmm, Tokens.scc})

        self.assertTrue(attr.Set(Tokens.padmm))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.padmm)

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.scc)

        self.assertTrue(self.scene.RemoveAPI(Tokens.NewtonKaminoSccSceneAPI))
        self.assertTrue(KaminoSceneAPI.Apply(self.scene))
        self.assertEqual(attr.Get(), Tokens.padmm)
        self.assertFalse(attr.HasAuthoredValue())

        self.assertTrue(KaminoSccSceneAPI.Apply(self.scene))
        # An explicitly listed base API is stronger than the later SCC API.
        self.assertEqual(attr.Get(), Tokens.padmm)
        self.assertTrue(self.scene.RemoveAPI(Tokens.NewtonKaminoSceneAPI))
        self.assertEqual(attr.Get(), Tokens.scc)
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonKaminoSceneAPI))
        self.assertTrue(KaminoSceneAPI.Apply(self.scene))
        # A redundant base API listed after SCC keeps the SCC default.
        self.assertEqual(attr.Get(), Tokens.scc)
        self.assertFalse(attr.HasAuthoredValue())

    def test_constraints_use_preconditioning(self):
        """Inherit the base preconditioning property without an SCC redefinition."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsUsePreconditioningAttr())

        KaminoSccSceneAPI.Apply(self.scene)
        attr = KaminoSceneAPI(self.scene).GetKaminoConstraintsUsePreconditioningAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Bool)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)
        base = Usd.SchemaRegistry().FindAppliedAPIPrimDefinition(Tokens.NewtonKaminoSceneAPI)
        brief = base.GetSchemaAttributeSpec(attr.GetName()).customData["userDocBrief"]
        self.assertTrue(brief)
        self.assertEqual(attr.GetCustomDataByKey("userDocBrief"), brief)
        self.assertNotIn("apiSchemaOverride", attr.GetCustomData())

        self.assertTrue(attr.Set(False))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

    def test_warmstarting(self):
        """Select the source of cached constraint impulses with the runtime default."""
        self.assertFalse(KaminoSccSceneAPI(self.scene).GetKaminoSccWarmstartingAttr())

        attr = KaminoSccSceneAPI.Apply(self.scene).GetKaminoSccWarmstartingAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Token)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.containers)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.none, Tokens.internal, Tokens.containers})

        self.assertTrue(attr.Set(Tokens.none))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.none)
        self.assertTrue(attr.Set(Tokens.internal))
        self.assertEqual(attr.Get(), Tokens.internal)
        self.assertTrue(attr.Set(Tokens.containers))
        self.assertEqual(attr.Get(), Tokens.containers)

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.containers)

    def test_bilateral_numerical_solver(self):
        """Select the concrete bilateral solver while preserving blocked LLT by default."""
        self.assertFalse(KaminoSccSceneAPI(self.scene).GetKaminoSccBilateralNumericalSolverAttr())

        attr = KaminoSccSceneAPI.Apply(self.scene).GetKaminoSccBilateralNumericalSolverAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Token)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.lltb)

        self.assertTrue(attr.Set(Tokens.lltbrcm))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.lltbrcm)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.lltb, Tokens.lltbrcm})

        self.assertTrue(attr.Set(Tokens.lltb))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.lltb)

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.lltb)

    def test_unilateral_numerical_solver(self):
        """Select one numerical method for all unilateral constraints."""
        self.assertFalse(KaminoSccSceneAPI(self.scene).GetKaminoSccUnilateralNumericalSolverAttr())

        attr = KaminoSccSceneAPI.Apply(self.scene).GetKaminoSccUnilateralNumericalSolverAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Token)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.pgs)

        self.assertTrue(attr.Set(Tokens.apgd))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.apgd)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.pgs, Tokens.apgd})

        self.assertTrue(attr.Set(Tokens.pgs))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.pgs)

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.pgs)

    def test_unilateral_pgs_omega(self):
        """Author shared unilateral PGS relaxation with the solver fallback."""
        self.assertFalse(KaminoSccSceneAPI(self.scene).GetKaminoSccUnilateralPgsOmegaAttr())

        attr = KaminoSccSceneAPI.Apply(self.scene).GetKaminoSccUnilateralPgsOmegaAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0, places=7)

        self.assertTrue(attr.Set(1.2))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.2, places=7)

        self.assertTrue(attr.Set(2.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 2.0, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0.0)
            self.assertEqual(hard.GetMaximum(), 2.0)

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0, places=7)

    def test_unilateral_pgs_sweeps_per_iteration(self):
        """Author the shared PGS sweep count per alternating iteration."""
        self.assertFalse(KaminoSccSceneAPI(self.scene).GetKaminoSccUnilateralPgsSweepsPerIterationAttr())

        attr = KaminoSccSceneAPI.Apply(self.scene).GetKaminoSccUnilateralPgsSweepsPerIterationAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Int)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 2)

        self.assertTrue(attr.Set(4))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 4)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 1)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 2)

    def test_unilateral_apgd_max_iterations(self):
        """Author the APGD inner iteration budget."""
        self.assertFalse(KaminoSccSceneAPI(self.scene).GetKaminoSccUnilateralApgdMaxIterationsAttr())

        attr = KaminoSccSceneAPI.Apply(self.scene).GetKaminoSccUnilateralApgdMaxIterationsAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Int)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 64)

        self.assertTrue(attr.Set(128))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 128)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 1)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 64)

    def test_unilateral_apgd_tolerance(self):
        """Author the APGD natural-map tolerance."""
        self.assertFalse(KaminoSccSceneAPI(self.scene).GetKaminoSccUnilateralApgdToleranceAttr())

        attr = KaminoSccSceneAPI.Apply(self.scene).GetKaminoSccUnilateralApgdToleranceAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-5, places=7)

        self.assertTrue(attr.Set(1e-6))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-6, places=7)

        self.assertTrue(attr.Set(0.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-5, places=7)

    def test_unilateral_apgd_max_nonlinear_corrections(self):
        """Author the APGD nonlinear correction budget."""
        self.assertFalse(KaminoSccSceneAPI(self.scene).GetKaminoSccUnilateralApgdMaxNonlinearCorrectionsAttr())

        attr = KaminoSccSceneAPI.Apply(self.scene).GetKaminoSccUnilateralApgdMaxNonlinearCorrectionsAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Int)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 1)

        self.assertTrue(attr.Set(4))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 4)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 1)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 1)

    def test_tolerance(self):
        """Author the projected-update and full-system convergence tolerance."""
        self.assertFalse(KaminoSccSceneAPI(self.scene).GetKaminoSccToleranceAttr())

        attr = KaminoSccSceneAPI.Apply(self.scene).GetKaminoSccToleranceAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-5, places=7)

        self.assertTrue(attr.Set(1e-6))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-6, places=7)

        self.assertTrue(attr.Set(0.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-5, places=7)


if __name__ == "__main__":
    unittest.main()
