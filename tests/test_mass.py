# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Plug, Usd, UsdGeom, UsdPhysics, Vt

from newton_usd_schemas import MassAPI, Tokens

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonMassAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.shape_prim: Usd.Prim = UsdGeom.Cube.Define(self.stage, "/Shape").GetPrim()
        self.body_prim: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/Body").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonMassAPI")
        self.assertEqual(plug_type.typeName, "NewtonMassAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonMassAPI")
        self.assertEqual(schema_type, Tokens.NewtonMassAPI)

    def test_api_application(self):
        self.assertFalse(self.shape_prim.HasAPI(UsdPhysics.MassAPI))
        self.assertFalse(self.shape_prim.HasAPI(Tokens.NewtonMassAPI))
        mass = MassAPI.Apply(self.shape_prim)
        self.assertTrue(mass)
        self.assertTrue(self.shape_prim.HasAPI(UsdPhysics.MassAPI))
        self.assertTrue(self.shape_prim.HasAPI(Tokens.NewtonMassAPI))

        self.assertTrue(UsdPhysics.MassAPI(self.shape_prim).GetMassAttr())
        self.assertTrue(UsdPhysics.MassAPI(self.shape_prim).GetDensityAttr())
        self.assertTrue(UsdPhysics.MassAPI(self.shape_prim).GetCenterOfMassAttr())
        self.assertTrue(UsdPhysics.MassAPI(self.shape_prim).GetDiagonalInertiaAttr())
        self.assertTrue(UsdPhysics.MassAPI(self.shape_prim).GetPrincipalAxesAttr())
        self.assertTrue(mass.GetMassModelAttr())
        self.assertTrue(mass.GetShellThicknessAttr())
        self.assertTrue(mass.GetInertiaAttr())

        # Also applies to Xform (body prim)
        self.assertTrue(MassAPI.Apply(self.body_prim))
        self.assertTrue(self.body_prim.HasAPI(UsdPhysics.MassAPI))
        self.assertTrue(self.body_prim.HasAPI(Tokens.NewtonMassAPI))

    def test_api_limitations(self):
        scope = UsdGeom.Scope.Define(self.stage, "/Scope").GetPrim()
        self.assertFalse(MassAPI.CanApply(scope))

    def test_mass_model(self):
        self.assertFalse(MassAPI(self.shape_prim).GetMassModelAttr())

        attr = MassAPI.Apply(self.shape_prim).GetMassModelAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.solid)

        allowed = attr.GetMetadata("allowedTokens")
        self.assertIn(Tokens.solid, allowed)
        self.assertIn(Tokens.shell, allowed)
        self.assertEqual(len(allowed), 2)

        success = attr.Set(Tokens.shell)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.shell)

    def test_shell_thickness(self):
        self.assertFalse(MassAPI(self.shape_prim).GetShellThicknessAttr())

        attr = MassAPI.Apply(self.shape_prim).GetShellThicknessAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), -math.inf)

        success = attr.Set(0.002)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.002)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_inertia(self):
        self.assertFalse(MassAPI(self.body_prim).GetInertiaAttr())

        attr = MassAPI.Apply(self.body_prim).GetInertiaAttr()
        self.assertTrue(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(len(attr.Get()), 0)
        self.assertEqual(attr.GetTypeName(), "double[]")

        if USD_HAS_LIMITS:
            self.assertEqual(attr.GetArraySizeConstraint(), 6)

        tensor = Vt.DoubleArray([1.0, 2.0, 3.0, 0.1, 0.2, 0.3])
        success = attr.Set(tensor)
        self.assertTrue(success)
        self.assertTrue(attr.HasAuthoredValue())
        value = attr.Get()
        self.assertEqual(len(value), 6)
        self.assertAlmostEqual(value[0], 1.0)
        self.assertAlmostEqual(value[3], 0.1)


if __name__ == "__main__":
    unittest.main()
