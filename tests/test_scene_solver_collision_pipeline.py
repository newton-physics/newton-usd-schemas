# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics

from newton_usd_schemas import CollisionPipelineAPI, SceneAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonCollisionPipelineAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.scene: Usd.Prim = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonCollisionPipelineAPI")
        self.assertEqual(plug_type.typeName, "NewtonCollisionPipelineAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonCollisionPipelineAPI")
        self.assertEqual(schema_type, Tokens.NewtonCollisionPipelineAPI)

    def test_api_application(self):
        self.assertTrue(CollisionPipelineAPI.CanApply(self.scene))
        api = CollisionPipelineAPI.Apply(self.scene)
        self.assertTrue(api)
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonSceneAPI))
        self.assertTrue(self.scene.HasAPI(Tokens.NewtonCollisionPipelineAPI))
        self.assertTrue(SceneAPI(self.scene).GetMaxSolverIterationsAttr())
        self.assertTrue(api.GetCollisionBroadPhaseAttr())

    def test_api_limitations(self):
        prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotScene").GetPrim()
        self.assertFalse(CollisionPipelineAPI.CanApply(prim))

    def test_broad_phase(self):
        """Verify the broad phase property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionBroadPhaseAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionBroadPhaseAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.explicit_)

        self.assertTrue(attr.Set(Tokens.sap))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.sap)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.nxn, Tokens.sap, Tokens.explicit_})

    def test_max_triangle_pairs(self):
        """Verify the max triangle pairs property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionMaxTrianglePairsAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionMaxTrianglePairsAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        self.assertTrue(attr.Set(500000))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 500000)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 1)
            self.assertIsNone(hard.GetMaximum())

    def test_max_rigid_contacts(self):
        """Verify the max rigid contacts property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionMaxRigidContactsAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionMaxRigidContactsAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        self.assertTrue(attr.Set(2048))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 2048)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0)
            self.assertIsNone(hard.GetMaximum())

    def test_reduce_contacts(self):
        """Verify the reduce contacts property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionReduceContactsAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionReduceContactsAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        self.assertTrue(attr.Set(False))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_max_soft_contacts(self):
        """Verify the max soft contacts property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionMaxSoftContactsAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionMaxSoftContactsAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        self.assertTrue(attr.Set(4096))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 4096)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0)
            self.assertIsNone(hard.GetMaximum())

    def test_soft_contact_gap(self):
        """Verify the soft contact gap property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionSoftContactGapAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionSoftContactGapAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        self.assertTrue(attr.Set(0.02))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.02)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_enable_rigid_soft_full_surface_contact(self):
        """Verify the enable rigid soft full surface contact property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionEnableRigidSoftFullSurfaceContactAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionEnableRigidSoftFullSurfaceContactAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

        self.assertTrue(attr.Set(True))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

    def test_requires_grad(self):
        """Verify the requires grad property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionRequiresGradAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionRequiresGradAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.inherit)

        self.assertTrue(attr.Set(Tokens.true_))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.true_)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.inherit, Tokens.true_, Tokens.false_})

    def test_deterministic(self):
        """Verify the deterministic property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionDeterministicAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionDeterministicAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

        self.assertTrue(attr.Set(True))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

    def test_include_static_kinematic_pairs(self):
        """Verify the include static kinematic pairs property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionIncludeStaticKinematicPairsAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionIncludeStaticKinematicPairsAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        self.assertTrue(attr.Set(False))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_max_shape_pairs(self):
        """Verify the max shape pairs property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionMaxShapePairsAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionMaxShapePairsAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -1)

        self.assertTrue(attr.Set(4096))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 4096)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 1)
            self.assertIsNone(hard.GetMaximum())

    def test_contact_matching(self):
        """Verify the contact matching property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionContactMatchingAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionContactMatchingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.disabled)

        self.assertTrue(attr.Set(Tokens.sticky))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.sticky)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.disabled, Tokens.latest, Tokens.sticky})

    def test_contact_matching_pos_threshold(self):
        """Verify the contact matching pos threshold property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionContactMatchingPosThresholdAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionContactMatchingPosThresholdAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0005)

        self.assertTrue(attr.Set(0.01))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.01)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_contact_matching_normal_dot_threshold(self):
        """Verify the contact matching normal dot threshold property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionContactMatchingNormalDotThresholdAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionContactMatchingNormalDotThresholdAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.995)

        self.assertTrue(attr.Set(0.9))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.9)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), -1.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_contact_report(self):
        """Verify the contact report property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionContactReportAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionContactReportAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

        self.assertTrue(attr.Set(True))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

    def test_verify_buffers(self):
        """Verify the verify buffers property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionVerifyBuffersAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionVerifyBuffersAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), True)

        self.assertTrue(attr.Set(False))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), False)

    def test_contact_reduction_hashtable_size_factor(self):
        """Verify the contact reduction hashtable size factor property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionContactReductionHashtableSizeFactorAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionContactReductionHashtableSizeFactorAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.25)

        self.assertTrue(attr.Set(0.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_max_speculative_contact_gap(self):
        """Verify the max speculative contact gap property."""
        self.assertFalse(CollisionPipelineAPI(self.scene).GetCollisionMaxSpeculativeContactGapAttr())

        attr = CollisionPipelineAPI.Apply(self.scene).GetCollisionMaxSpeculativeContactGapAttr()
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


if __name__ == "__main__":
    unittest.main()
