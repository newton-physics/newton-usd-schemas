# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from deprecations import ignore_deprecations
from pxr import Plug, Sdf, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import KaminoSceneAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonKaminoSceneAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.scene: Usd.Prim = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonKaminoSceneAPI")
        self.assertEqual(plug_type.typeName, "NewtonKaminoSceneAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonKaminoSceneAPI")
        self.assertEqual(schema_type, Tokens.NewtonKaminoSceneAPI)

    def test_api_application(self):
        self.assertTrue(KaminoSceneAPI.Apply(self.scene))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonSceneAPI))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonKaminoSceneAPI))

    def test_api_limitations(self):
        prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotScene").GetPrim()
        self.assertFalse(KaminoSceneAPI.CanApply(prim))

    def test_padmm_primal_tolerance(self):
        """Verify the padmm primal tolerance property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoPadmmPrimalToleranceAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoPadmmPrimalToleranceAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-6, places=7)

        success = attr.Set(1e-4)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-4, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 1e-10)
            self.assertIsNone(hard.GetMaximum())

    def test_padmm_dual_tolerance(self):
        """Verify the padmm dual tolerance property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoPadmmDualToleranceAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoPadmmDualToleranceAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-6, places=7)

        success = attr.Set(1e-4)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-4, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 1e-10)
            self.assertIsNone(hard.GetMaximum())

    def test_padmm_complementarity_tolerance(self):
        """Verify the deprecated padmm complementarity tolerance property, which is still defined."""
        ignore_deprecations(self)
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoPadmmComplementarityToleranceAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoPadmmComplementarityToleranceAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-6, places=7)

        success = attr.Set(1e-4)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-4, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 1e-10)
            self.assertIsNone(hard.GetMaximum())

    def test_padmm_warmstarting(self):
        """Verify the padmm warmstarting property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoPadmmWarmstartingAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoPadmmWarmstartingAttr()
        allowed = attr.GetMetadata("allowedTokens")
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.containers)

        success = attr.Set(Tokens.internal)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.internal)

        success = attr.Set(Tokens.none)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.none)

        success = Tokens.containers in allowed
        self.assertTrue(success)
        success = Tokens.internal in allowed
        self.assertTrue(success)
        success = Tokens.none in allowed
        self.assertTrue(success)
        success = "foobar" in allowed
        self.assertFalse(success)

    def test_padmm_use_acceleration(self):
        """Verify the padmm use acceleration property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoPadmmUseAccelerationAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoPadmmUseAccelerationAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        success = attr.Set(False)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_constraints_use_preconditioning(self):
        """Verify the constraints use preconditioning property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsUsePreconditioningAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsUsePreconditioningAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        success = attr.Set(False)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_constraints_alpha(self):
        """Verify the constraints alpha property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsAlphaAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsAlphaAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-2, places=7)

        success = attr.Set(1e-1)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-1, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_constraints_beta(self):
        """Verify the constraints beta property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsBetaAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsBetaAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-2, places=7)

        success = attr.Set(1e-1)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-1, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_constraints_gamma(self):
        """Verify the constraints gamma property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsGammaAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsGammaAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-2, places=7)

        success = attr.Set(1e-1)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1e-1, places=7)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_joint_correction(self):
        """Verify the joint correction property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoJointCorrectionAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoJointCorrectionAttr()
        allowed = attr.GetMetadata("allowedTokens")
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.twopi)

        success = attr.Set(Tokens.continuous)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.continuous)

        success = attr.Set(Tokens.none)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.none)

        success = Tokens.twopi in allowed
        self.assertTrue(success)
        success = Tokens.continuous in allowed
        self.assertTrue(success)
        success = Tokens.none in allowed
        self.assertTrue(success)
        success = "foobar" in allowed
        self.assertFalse(success)

    def test_contact_capacity_method(self):
        """Verify the contact capacity method property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoContactCapacityMethodAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoContactCapacityMethodAttr()
        allowed = attr.GetMetadata("allowedTokens")
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.estimate)

        success = attr.Set(Tokens.upperBound)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.upperBound)

        self.assertEqual(list(allowed), [Tokens.estimate, Tokens.upperBound])
        self.assertNotIn("upper_bound", allowed)

    def test_max_contacts_per_world(self):
        """Verify the max contacts per world property."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoMaxContactsPerWorldAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoMaxContactsPerWorldAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        self.assertTrue(attr.Set(32))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 32)

        self.assertTrue(attr.Set(0))
        self.assertEqual(attr.Get(), 0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0)
            self.assertIsNone(hard.GetMaximum())

    def test_dynamics_solver(self):
        """Author the dynamics solver while preserving the PADMM fallback."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoDynamicsSolverAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoDynamicsSolverAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Token)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.padmm)

        self.assertTrue(attr.Set(Tokens.scc))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.scc)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.padmm, Tokens.scc})

        self.assertTrue(attr.Set(Tokens.padmm))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.padmm)

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.padmm)

    def test_constraints_joint_recovery_time(self):
        """Author joint recovery time and restore the engine-default sentinel."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsJointRecoveryTimeAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsJointRecoveryTimeAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        self.assertTrue(attr.Set(0.02))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.02, places=7)

        self.assertTrue(attr.Set(0.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        self.assertTrue(attr.Set(-math.inf))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

    def test_constraints_joint_recovery_speed(self):
        """Author finite, zero, and uncapped joint recovery speeds."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsJointRecoverySpeedAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsJointRecoverySpeedAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        self.assertTrue(attr.Set(0.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5, places=7)

        self.assertTrue(attr.Set(0.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        self.assertTrue(attr.Set(math.inf))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

    def test_constraints_limit_recovery_time(self):
        """Author limit recovery time and restore the engine-default sentinel."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsLimitRecoveryTimeAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsLimitRecoveryTimeAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        self.assertTrue(attr.Set(0.02))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.02, places=7)

        self.assertTrue(attr.Set(0.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        self.assertTrue(attr.Set(-math.inf))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

    def test_constraints_limit_recovery_speed(self):
        """Author finite, zero, and uncapped limit recovery speeds."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsLimitRecoverySpeedAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsLimitRecoverySpeedAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        self.assertTrue(attr.Set(0.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5, places=7)

        self.assertTrue(attr.Set(0.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        self.assertTrue(attr.Set(math.inf))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

    def test_constraints_contact_recovery_time(self):
        """Author contact recovery time and restore the engine-default sentinel."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsContactRecoveryTimeAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsContactRecoveryTimeAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        self.assertTrue(attr.Set(0.02))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.02, places=7)

        self.assertTrue(attr.Set(0.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        self.assertTrue(attr.Set(-math.inf))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

    def test_constraints_contact_recovery_speed(self):
        """Author finite, zero, and uncapped contact recovery speeds."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsContactRecoverySpeedAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsContactRecoverySpeedAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Float)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        self.assertTrue(attr.Set(0.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5, places=7)

        self.assertTrue(attr.Set(0.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0, places=7)

        self.assertTrue(attr.Set(math.inf))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

    def test_constraints_contact_compliance(self):
        """Opt into compliant contact constraints without changing the hard fallback."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsContactComplianceAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsContactComplianceAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Bool)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

        self.assertTrue(attr.Set(True))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_constraints_limit_compliance(self):
        """Opt into compliant limit constraints without changing the hard fallback."""
        self.assertFalse(KaminoSceneAPI(self.scene).GetKaminoConstraintsLimitComplianceAttr())

        attr = KaminoSceneAPI.Apply(self.scene).GetKaminoConstraintsLimitComplianceAttr()
        self.assertTrue(attr)
        self.assertEqual(attr.GetTypeName(), Sdf.ValueTypeNames.Bool)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

        self.assertTrue(attr.Set(True))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        attr.Clear()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)


if __name__ == "__main__":
    unittest.main()
