# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Gf, Sdf, Usd, UsdGeom, Vt
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import PointsDeformableSimAPI, Tokens, validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

BODY_API = "PhysicsDeformableBodyAPI"
BODY = "PointsDeformableWithoutBody"
SIZE = "PointsDeformableMassesWrongSize"
VALUE = "PointsDeformableMassesNotPositive"


def points(count: int) -> Vt.Vec3fArray:
    return Vt.Vec3fArray([Gf.Vec3f(i, 0, 0) for i in range(count)])


class TestPointsDeformableSimValidator(ValidatorTestCase):
    validator_name = validators.POINTS_DEFORMABLE_SIM_VALIDATOR

    def setUp(self):
        super().setUp()
        self.parent = UsdGeom.Xform.Define(self.stage, "/World/Body").GetPrim()
        self.prim, self.points, self.masses = self.define("/World/Body/Points")
        self.points.Set(points(2))
        self.prim.AddAppliedSchema(BODY_API)

    def define(self, path: str) -> tuple[Usd.Prim, Usd.Attribute, Usd.Attribute]:
        geom = UsdGeom.Points.Define(self.stage, path)
        return geom.GetPrim(), geom.GetPointsAttr(), PointsDeformableSimAPI.Apply(geom.GetPrim()).GetMassesAttr()

    def check(self, *expected: str):
        """Check the errors on newton:masses."""
        self.assertEqual(self.validate(self.prim), [(name, self.masses.GetPath()) for name in expected])

    def test_unauthored_masses(self):
        self.check()

    def test_matching_masses(self):
        self.masses.Set(Vt.FloatArray([0.5, 0.25]))
        self.check()

    def test_wrong_length(self):
        for count in [0, 1, 3]:
            with self.subTest(count=count):
                self.masses.Set(Vt.FloatArray([0.5] * count))
                self.check(SIZE)

    def test_masses_without_points(self):
        """Report masses on a prim that has no points."""
        self.points.Clear()
        self.masses.Set(Vt.FloatArray([0.5, 0.25]))
        self.check(SIZE)

    def test_blocked_points(self):
        self.points.Block()
        self.masses.Set(Vt.FloatArray([0.5, 0.25]))
        self.check(SIZE)

    def test_not_positive(self):
        for bad in [0.0, -1.0, math.nan, math.inf, -math.inf]:
            for index in range(2):
                with self.subTest(value=bad, index=index):
                    masses = [0.5, 0.25]
                    masses[index] = bad
                    self.masses.Set(Vt.FloatArray(masses))
                    self.check(VALUE)

    def test_wrong_length_and_not_positive(self):
        self.masses.Set(Vt.FloatArray([0.5, 0.0, 0.25]))
        self.check(SIZE, VALUE)

    def test_blocked_masses(self):
        self.masses.Block()
        self.check()

    def test_masses_messages(self):
        self.masses.Set(Vt.FloatArray([0.5, 0.25, -1.0]))
        size, value = self.validator.Validate(self.prim)
        for finding in (size, value):
            self.assertEqual(finding.GetType(), UsdValidation.ValidationErrorType.Error)
            self.assertEqual(finding.GetFixersByErrorName(), [])
            self.assertIn(Tokens.newtonMasses, finding.GetMessage())
            self.assertIn("<" + str(self.prim.GetPath()) + ">", finding.GetMessage())
        self.assertIn("has 3 elements, but must have one for each of the 2 points", size.GetMessage())
        self.assertIn("is -1.0 at index 2", value.GetMessage())

    def test_masses_time_samples(self):
        """Check the default value and every time sample of the masses, and report each problem once."""
        self.masses.Set(Vt.FloatArray([0.5, 0.25]))
        self.masses.Set(Vt.FloatArray([0.5, 0.25]), 1.0)
        self.check()
        self.masses.Set(Vt.FloatArray([0.5, 0.0]), 2.0)
        self.masses.Set(Vt.FloatArray([0.5, 0.0]), 3.0)
        self.check(VALUE)
        self.assertIn("at time 2.0", self.validator.Validate(self.prim)[0].GetMessage())

    def test_points_time_samples(self):
        """Report a time sample of the points whose length differs from the default masses."""
        self.masses.Set(Vt.FloatArray([0.5, 0.25]))
        self.points.Set(points(2), 1.0)
        self.check()
        self.points.Set(points(3), 2.0)
        self.check(SIZE)
        self.assertIn("at time 2.0", self.validator.Validate(self.prim)[0].GetMessage())

    def test_points_without_default(self):
        """Compare the default masses only with the time samples of points that have no default value."""
        self.points.Clear()
        self.points.Set(points(2), 1.0)
        self.assertIsNone(self.points.Get())
        self.masses.Set(Vt.FloatArray([0.5, 0.25]))
        self.check()
        self.masses.Set(Vt.FloatArray([0.5]))
        self.check(SIZE)

    def test_matching_length_changes(self):
        """Accept arrays that change length at the same time samples."""
        for time, count in [(1.0, 2), (2.0, 3)]:
            self.points.Set(points(count), time)
            self.masses.Set(Vt.FloatArray([0.5] * count), time)
        self.check()

    def test_time_range(self):
        """Check only the time samples in the time range, and the default value only if it is included."""
        self.masses.Set(Vt.FloatArray([0.5]))
        for time, value in [(1.0, 0.25), (2.0, 0.0)]:
            self.masses.Set(Vt.FloatArray([0.5, value]), time)
        for start, end, include_default, expected in [
            (1.0, 1.0, False, []),
            (1.0, 1.0, True, [SIZE]),
            (1.0, 2.0, False, [VALUE]),
            (2.0, 2.0, True, [SIZE, VALUE]),
        ]:
            with self.subTest(start=start, end=end, include_default=include_default):
                time_range = UsdValidation.ValidationTimeRange(Gf.Interval(start, end), include_default)
                self.assertEqual([error.GetName() for error in self.validator.Validate(self.prim, time_range)], expected)

    def test_body_on_parent(self):
        self.prim.RemoveAppliedSchema(BODY_API)
        self.parent.AddAppliedSchema(BODY_API)
        self.check()

    def test_without_body(self):
        self.prim.RemoveAppliedSchema(BODY_API)
        self.assertEqual(self.validate(self.prim), [(BODY, self.prim.GetPath())])

    def test_without_body_message(self):
        self.prim.RemoveAppliedSchema(BODY_API)
        (finding,) = self.validator.Validate(self.prim)
        self.assertEqual(finding.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(finding.GetFixersByErrorName(), [])
        for text in [Tokens.NewtonPointsDeformableSimAPI, "<" + str(self.prim.GetPath()) + ">", BODY_API, "parent"]:
            self.assertIn(text, finding.GetMessage())

    def test_body_on_grandparent(self):
        """Report a body on a more distant ancestor, which does not define the points as its simulation geometry."""
        self.prim.RemoveAppliedSchema(BODY_API)
        self.parent.GetParent().AddAppliedSchema(BODY_API)
        self.assertEqual(self.validate(self.prim), [(BODY, self.prim.GetPath())])

    def test_root_prim_without_body(self):
        prim, _, _ = self.define("/Points")
        self.assertEqual(self.validate(prim), [(BODY, prim.GetPath())])

    def test_body_composed(self):
        """Find a body applied in a weaker layer, and not one that a stronger layer deletes."""
        self.prim.RemoveAppliedSchema(BODY_API)
        self.prim.ClearMetadata("apiSchemas")
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            PointsDeformableSimAPI.Apply(self.prim)
            self.prim.AddAppliedSchema(BODY_API)
        self.check()
        self.prim.SetMetadata("apiSchemas", Sdf.TokenListOp.Create(deletedItems=[BODY_API]))
        self.assertEqual(self.validate(self.prim), [(BODY, self.prim.GetPath())])

    def test_body_referenced(self):
        prim = self.stage.DefinePrim("/World/Instance")
        prim.GetReferences().AddInternalReference(self.prim.GetPath())
        self.assertEqual(self.validate(prim), [])

    def test_requires_api(self):
        """Ignore points without NewtonPointsDeformableSimAPI."""
        geom = UsdGeom.Points.Define(self.stage, "/Other")
        PointsDeformableSimAPI(geom.GetPrim()).CreateMassesAttr(Vt.FloatArray([-1.0]))
        self.assertEqual(self.validate(geom.GetPrim()), [])

    def test_requires_points(self):
        """Ignore other types of prim, which the API schema applicability validator reports."""
        prim = UsdGeom.Xform.Define(self.stage, "/Other").GetPrim()
        prim.SetMetadata("apiSchemas", Sdf.TokenListOp.Create(prependedItems=[Tokens.NewtonPointsDeformableSimAPI]))
        self.assertTrue(prim.HasAPI(Tokens.NewtonPointsDeformableSimAPI))
        self.assertEqual(self.validate(prim), [])

    def test_selected_by_keywords(self):
        self.masses.Set(Vt.FloatArray([0.5]))
        for keyword in ["NewtonPointsDeformableSimAPI", "NewtonDeformable", "NewtonValidators"]:
            with self.subTest(keyword=keyword):
                self.assertEqual(self.validate_with_keywords(keyword), [SIZE])


if __name__ == "__main__":
    unittest.main()
