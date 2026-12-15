# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics, UsdShade

from newton_usd_schemas import MaterialAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonMaterialAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.material: UsdPhysics.Material = UsdShade.Material.Define(self.stage, "/Material").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonMaterialAPI")
        self.assertEqual(plug_type.typeName, "NewtonMaterialAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonMaterialAPI")
        self.assertEqual(schema_type, Tokens.NewtonMaterialAPI)

    def test_api_application(self):
        self.assertFalse(self.material.HasAPI(UsdPhysics.MaterialAPI))
        self.assertFalse(self.material.HasAPI(Tokens.NewtonMaterialAPI))
        material = MaterialAPI.Apply(self.material)
        self.assertTrue(material)
        self.assertTrue(self.material.HasAPI(UsdPhysics.MaterialAPI))
        self.assertTrue(self.material.HasAPI(Tokens.NewtonMaterialAPI))

        self.assertTrue(UsdPhysics.MaterialAPI(self.material).GetDynamicFrictionAttr())
        self.assertTrue(material.GetTorsionalFrictionAttr())
        self.assertTrue(material.GetContactStiffnessAttr())
        self.assertTrue(material.GetContactDampingAttr())
        self.assertTrue(material.GetContactFrictionGainAttr())
        self.assertTrue(material.GetContactAdhesionAttr())

    def test_api_limitations(self):
        prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/NotMaterial").GetPrim()
        self.assertFalse(MaterialAPI.CanApply(prim))

    def test_torsional_friction(self):
        self.assertFalse(MaterialAPI(self.material).GetTorsionalFrictionAttr())

        attr = MaterialAPI.Apply(self.material).GetTorsionalFrictionAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.005)

        success = attr.Set(0.1)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.1)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_rolling_friction(self):
        self.assertFalse(MaterialAPI(self.material).GetRollingFrictionAttr())

        attr = MaterialAPI.Apply(self.material).GetRollingFrictionAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0001)

        success = attr.Set(0.01)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.01)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_contact_stiffness(self):
        self.assertFalse(MaterialAPI(self.material).GetContactStiffnessAttr())

        attr = MaterialAPI.Apply(self.material).GetContactStiffnessAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(5000.0)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 5000.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_contact_damping(self):
        self.assertFalse(MaterialAPI(self.material).GetContactDampingAttr())

        attr = MaterialAPI.Apply(self.material).GetContactDampingAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(200.0)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 200.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_contact_friction_stiffness(self):
        self.assertFalse(MaterialAPI(self.material).GetContactFrictionGainAttr())

        attr = MaterialAPI.Apply(self.material).GetContactFrictionGainAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(2000.0)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 2000.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_contact_adhesion(self):
        self.assertFalse(MaterialAPI(self.material).GetContactAdhesionAttr())

        attr = MaterialAPI.Apply(self.material).GetContactAdhesionAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.05)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.05)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())


if __name__ == "__main__":
    unittest.main()
