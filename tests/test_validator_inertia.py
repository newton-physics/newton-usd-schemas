# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import UsdGeom, Vt
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import validators
from newton_usd_schemas.validators._inertia import principal_moments

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

SIZE = "InertiaWrongSize"
NOT_FINITE = "InertiaNotFinite"
MOMENTS = "InertiaInvalidPrincipalMoments"


class TestInertiaValidator(ValidatorTestCase):
    validator_name = validators.INERTIA_VALIDATOR

    def setUp(self):
        super().setUp()
        self.prim = UsdGeom.Xform.Define(self.stage, "/Body").GetPrim()
        self.prim.ApplyAPI("NewtonMassAPI")
        self.attr = self.prim.GetAttribute("newton:inertia")

    def check(self, inertia, expected):
        self.attr.Set(Vt.DoubleArray(inertia))
        self.assertEqual(self.validate(self.prim), [(name, self.attr.GetPath()) for name in expected])

    def test_unauthored(self):
        self.assertEqual(self.validate(self.prim), [])

    def test_empty(self):
        """Accept an empty array, which means no opinion."""
        self.check([], [])

    def test_diagonal(self):
        self.check([1.0, 2.0, 2.5, 0, 0, 0], [])

    def test_off_diagonal(self):
        """Accept a symmetric tensor whose principal moments are 1.5, 2 and 2.5."""
        self.check([2.0, 2.0, 2.0, 0.5, 0, 0], [])

    def test_off_diagonal_all(self):
        self.check([3.0, 3.0, 3.0, 0.5, 0.5, 0.5], [])

    def test_zero(self):
        self.check([0.0] * 6, [])

    def test_thin_rod(self):
        """Accept a zero principal moment, which satisfies the triangle inequality with equality."""
        self.check([0.0, 1.0, 1.0, 0, 0, 0], [])

    def test_rotated_thin_rod(self):
        """Accept rounding error below zero in a rotated rank deficient tensor."""
        c = math.cos(0.3) ** 2
        s = math.sin(0.3) ** 2
        cs = math.sin(0.3) * math.cos(0.3)
        self.check([s, c, 1.0, -cs, 0, 0], [])

    def test_equality_within_tolerance(self):
        self.check([1.0, 1.0, 2.0 + 1e-12, 0, 0, 0], [])

    def test_wrong_length(self):
        for inertia in [[1.0], [1.0, 1.0, 1.0], [1.0] * 5, [1.0] * 7, [1.0] * 9]:
            with self.subTest(length=len(inertia)):
                self.check(inertia, [SIZE])

    def test_not_finite(self):
        for bad in [math.nan, math.inf, -math.inf]:
            for index in range(6):
                with self.subTest(value=bad, index=index):
                    inertia = [1.0, 1.0, 1.0, 0, 0, 0]
                    inertia[index] = bad
                    self.check(inertia, [NOT_FINITE])

    def test_negative_diagonal(self):
        self.check([-1.0, 1.0, 1.0, 0, 0, 0], [MOMENTS])

    def test_negative_principal_moment(self):
        """Report a tensor with positive diagonal elements and a principal moment of -1."""
        self.check([1.0, 1.0, 1.0, 2.0, 0, 0], [MOMENTS])

    def test_triangle_inequality(self):
        self.check([1.0, 1.0, 3.0, 0, 0, 0], [MOMENTS])

    def test_triangle_inequality_off_diagonal(self):
        """Report principal moments of 0, 2 and 3, although the diagonal elements 2, 2 and 1 satisfy the inequality."""
        self.check([2.0, 2.0, 1.0, 0, 1.0, 1.0], [MOMENTS])

    def test_message(self):
        self.check([1.0, 1.0, 3.0, 0, 0, 0], [MOMENTS])
        (finding,) = self.validator.Validate(self.prim)
        self.assertEqual(finding.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(finding.GetFixersByErrorName(), [])
        for text in ["newton:inertia", "/Body", "triangle inequality"]:
            self.assertIn(text, finding.GetMessage())

    def test_time_samples(self):
        """Check the default value and every time sample."""
        self.attr.Set(Vt.DoubleArray([1.0, 1.0, 1.0, 0, 0, 0]))
        self.attr.Set(Vt.DoubleArray([1.0, 1.0, 1.0, 0, 0, 0]), 1.0)
        self.assertEqual(self.validate(self.prim), [])
        self.attr.Set(Vt.DoubleArray([1.0, 1.0, 3.0, 0, 0, 0]), 2.0)
        self.assertEqual(self.validate(self.prim), [(MOMENTS, self.attr.GetPath())])

    def test_blocked(self):
        self.attr.Block()
        self.assertEqual(self.validate(self.prim), [])

    def test_requires_api(self):
        """Ignore a tensor on a prim without NewtonMassAPI."""
        prim = UsdGeom.Xform.Define(self.stage, "/Other").GetPrim()
        attr = prim.CreateAttribute("newton:inertia", self.attr.GetTypeName())
        attr.Set(Vt.DoubleArray([-1.0] * 6))
        self.assertEqual(self.validate(prim), [])

    def test_selected_by_keywords(self):
        self.attr.Set(Vt.DoubleArray([1.0, 1.0, 3.0, 0, 0, 0]))
        for keyword in ["NewtonMassAPI", "NewtonMass", "NewtonValidators"]:
            with self.subTest(keyword=keyword):
                self.assertIn(MOMENTS, self.validate_with_keywords(keyword))

    def test_principal_moments(self):
        for inertia, expected in [
            ([2.0, 2.0, 2.0, 0.5, 0, 0], [1.5, 2.0, 2.5]),
            ([1.0, 1.0, 1.0, 2.0, 0, 0], [-1.0, 1.0, 3.0]),
            ([5.0, 5.0, 5.0, 0, 0, 0], [5.0, 5.0, 5.0]),
            ([1e-9, 2e-9, 3e-9, 0, 0, 0], [1e-9, 2e-9, 3e-9]),
        ]:
            with self.subTest(inertia=inertia):
                for got, want in zip(principal_moments(inertia), expected, strict=True):
                    self.assertAlmostEqual(got / want, 1.0, places=9)


if __name__ == "__main__":
    unittest.main()
