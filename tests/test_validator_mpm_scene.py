# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import unittest

from pxr import Sdf, Usd, UsdPhysics, Vt
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import MPMSceneAPI, Tokens, validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

EMPTY = "MpmRheologySolversEmpty"
NO_SOLVERS = Vt.TokenArray()


class TestMpmSceneValidator(ValidatorTestCase):
    validator_name = validators.MPM_SCENE_VALIDATOR

    def setUp(self):
        super().setUp()
        self.prim = UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim()
        self.attr = MPMSceneAPI.Apply(self.prim).GetMpmRheologySolversAttr()

    def test_unauthored(self):
        self.assertFalse(self.attr.HasAuthoredValue())
        self.assertEqual(self.validate(self.prim), [])

    def test_one_solver(self):
        self.attr.Set(Vt.TokenArray([Tokens.jacobi]))
        self.assertEqual(self.validate(self.prim), [])

    def test_solver_sequence(self):
        self.attr.Set(Vt.TokenArray([Tokens.jacobi, Tokens.auto_]))
        self.assertEqual(self.validate(self.prim), [])

    def test_empty(self):
        self.attr.Set(NO_SOLVERS)
        self.assertEqual(self.validate(self.prim), [(EMPTY, self.attr.GetPath())])

    def test_message(self):
        self.attr.Set(NO_SOLVERS)
        (finding,) = self.validator.Validate(self.prim)
        self.assertEqual(finding.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(finding.GetFixersByErrorName(), [])
        for text in [Tokens.newtonMpmRheologySolvers, "/Scene", "at least one solver"]:
            self.assertIn(text, finding.GetMessage())

    def test_unknown_solver(self):
        """Leave a solver that is not one of the allowed tokens to the allowed tokens validator."""
        self.attr.Set(Vt.TokenArray(["unknown"]))
        self.assertEqual(self.validate(self.prim), [])

    def test_blocked(self):
        """Accept a blocked value, which leaves the solvers to Newton's default."""
        self.attr.Block()
        self.assertIsNone(self.attr.Get())
        self.assertEqual(self.validate(self.prim), [])

    def test_time_sample(self):
        """Ignore time samples, as the attribute is uniform and Newton reads its default value."""
        self.attr.Set(NO_SOLVERS, 1.0)
        self.assertEqual(self.validate(self.prim), [])
        self.attr.Set(NO_SOLVERS)
        self.attr.Set(Vt.TokenArray([Tokens.jacobi]), 1.0)
        self.assertEqual(self.validate(self.prim), [(EMPTY, self.attr.GetPath())])

    def test_empty_in_stronger_layer(self):
        """Report an empty array that overrides the solvers of a weaker layer."""
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            self.attr.Set(Vt.TokenArray([Tokens.jacobi]))
        self.assertEqual(self.validate(self.prim), [])
        self.attr.Set(NO_SOLVERS)
        self.assertEqual(self.validate(self.prim), [(EMPTY, self.attr.GetPath())])

    def test_requires_api(self):
        """Ignore an empty array on a prim without NewtonMPMSceneAPI."""
        prim = UsdPhysics.Scene.Define(self.stage, "/Other").GetPrim()
        MPMSceneAPI(prim).CreateMpmRheologySolversAttr(NO_SOLVERS)
        self.assertEqual(self.validate(prim), [])

    def test_selected_by_keywords(self):
        self.attr.Set(NO_SOLVERS)
        for keyword in ["NewtonMPMSceneAPI", "NewtonMPM", "NewtonValidators"]:
            with self.subTest(keyword=keyword):
                self.assertEqual(self.validate_with_keywords(keyword), [EMPTY])


if __name__ == "__main__":
    unittest.main()
