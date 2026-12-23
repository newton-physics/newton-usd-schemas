# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Sdf, UsdPhysics, UsdShade
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import MPMMaterialAPI, Tokens, validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

DAMPING = "MpmElasticDampingWithoutYoungsModulus"


class TestMpmMaterialValidator(ValidatorTestCase):
    validator_name = validators.MPM_MATERIAL_VALIDATOR

    def setUp(self):
        super().setUp()
        self.prim = UsdShade.Material.Define(self.stage, "/Material").GetPrim()
        api = MPMMaterialAPI.Apply(self.prim)
        self.damping = api.GetMpmElasticDampingAttr()
        self.modulus = api.GetMpmYoungsModulusAttr()

    def author_standard_modulus(self, value: float) -> None:
        """Author a Young's modulus with the proposed volume deformable material API, which OpenUSD does not define yet."""
        self.prim.AddAppliedSchema("PhysicsVolumeDeformableMaterialAPI")
        self.prim.CreateAttribute("physics:youngsModulus", Sdf.ValueTypeNames.Float).Set(value)

    def assert_valid(self):
        self.assertEqual(self.validate(self.prim), [])

    def assert_reported(self):
        self.assertEqual(self.validate(self.prim), [(DAMPING, self.damping.GetPath())])

    def test_unauthored(self):
        self.assert_valid()

    def test_positive_modulus(self):
        self.damping.Set(10.0)
        self.modulus.Set(1000.0)
        self.assert_valid()

    def test_default_modulus(self):
        """Accept an unauthored modulus, which selects the engine's positive default."""
        self.damping.Set(10.0)
        self.assert_valid()

    def test_sentinel_modulus(self):
        self.damping.Set(10.0)
        self.modulus.Set(-math.inf)
        self.assert_valid()

    def test_blocked_modulus(self):
        self.damping.Set(10.0)
        self.modulus.Block()
        self.assert_valid()

    def test_zero_modulus_without_damping(self):
        self.modulus.Set(0.0)
        self.assert_valid()
        self.damping.Set(0.0)
        self.assert_valid()

    def test_blocked_damping(self):
        self.modulus.Set(0.0)
        self.damping.Block()
        self.assert_valid()

    def test_invalid_modulus(self):
        self.damping.Set(10.0)
        for value in [0.0, -1.0, math.inf, math.nan]:
            with self.subTest(value=value):
                self.modulus.Set(value)
                self.assert_reported()

    def test_standard_modulus(self):
        """Use physics:youngsModulus where newton:mpm:youngsModulus selects the default."""
        self.damping.Set(10.0)
        self.author_standard_modulus(0.0)
        self.assert_reported()
        self.modulus.Set(-math.inf)
        self.assert_reported()
        self.prim.GetAttribute("physics:youngsModulus").Set(1000.0)
        self.assert_valid()

    def test_standard_modulus_default(self):
        self.damping.Set(10.0)
        self.author_standard_modulus(-math.inf)
        self.assert_valid()
        self.prim.GetAttribute("physics:youngsModulus").Block()
        self.assert_valid()

    def test_mpm_modulus_wins(self):
        """Prefer newton:mpm:youngsModulus over physics:youngsModulus."""
        self.damping.Set(10.0)
        self.author_standard_modulus(0.0)
        self.modulus.Set(1000.0)
        self.assert_valid()
        self.prim.GetAttribute("physics:youngsModulus").Set(1000.0)
        self.modulus.Set(0.0)
        self.assert_reported()

    def test_standard_modulus_requires_api(self):
        """Ignore physics:youngsModulus on a material without PhysicsVolumeDeformableMaterialAPI."""
        self.damping.Set(10.0)
        self.prim.CreateAttribute("physics:youngsModulus", Sdf.ValueTypeNames.Float).Set(0.0)
        self.assert_valid()

    def test_message(self):
        self.damping.Set(10.0)
        self.modulus.Set(0.0)
        (finding,) = self.validator.Validate(self.prim)
        self.assertEqual(finding.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(finding.GetFixersByErrorName(), [])
        for text in [Tokens.newtonMpmElasticDamping, "/Material", "10", f"{Tokens.newtonMpmYoungsModulus} is 0"]:
            self.assertIn(text, finding.GetMessage())

    def test_message_standard_modulus(self):
        self.damping.Set(10.0)
        self.author_standard_modulus(0.0)
        (finding,) = self.validator.Validate(self.prim)
        self.assertIn("physics:youngsModulus is 0", finding.GetMessage())

    def test_damping_time_samples(self):
        self.modulus.Set(0.0)
        self.damping.Set(0.0)
        self.damping.Set(0.0, 1.0)
        self.assert_valid()
        self.damping.Set(10.0, 2.0)
        self.assert_reported()
        (finding,) = self.validator.Validate(self.prim)
        self.assertIn("at time 2.0", finding.GetMessage())

    def test_modulus_time_samples(self):
        """Check the samples of the modulus too, while the damping is constant."""
        self.damping.Set(10.0)
        self.modulus.Set(1000.0)
        self.modulus.Set(1000.0, 1.0)
        self.assert_valid()
        self.modulus.Set(0.0, 2.0)
        self.assert_reported()

    def test_standard_modulus_time_samples(self):
        self.damping.Set(10.0)
        self.author_standard_modulus(1000.0)
        self.prim.GetAttribute("physics:youngsModulus").Set(1000.0, 1.0)
        self.assert_valid()
        self.prim.GetAttribute("physics:youngsModulus").Set(0.0, 2.0)
        self.assert_reported()

    def test_non_numeric_modulus(self):
        """Report a modulus of the wrong type, which USD allows for an attribute that no schema defines."""
        self.damping.Set(10.0)
        self.prim.AddAppliedSchema("PhysicsVolumeDeformableMaterialAPI")
        self.prim.CreateAttribute("physics:youngsModulus", Sdf.ValueTypeNames.String).Set("stiff")
        self.assert_reported()
        (finding,) = self.validator.Validate(self.prim)
        self.assertIn("physics:youngsModulus is 'stiff'", finding.GetMessage())

    def test_non_numeric_modulus_array(self):
        self.damping.Set(10.0)
        self.prim.AddAppliedSchema("PhysicsVolumeDeformableMaterialAPI")
        self.prim.CreateAttribute("physics:youngsModulus", Sdf.ValueTypeNames.FloatArray).Set([1000.0, 1000.0])
        self.assert_reported()

    def test_non_numeric_damping(self):
        """Ignore damping of the wrong type, which is not a non-zero value."""
        spec = Sdf.AttributeSpec(self.stage.GetRootLayer().GetPrimAtPath(self.prim.GetPath()), self.damping.GetName(), Sdf.ValueTypeNames.String)
        spec.default = "soft"
        self.modulus.Set(0.0)
        self.assert_valid()

    def test_requires_api(self):
        """Ignore the attributes on a material without NewtonMPMMaterialAPI."""
        prim = UsdShade.Material.Define(self.stage, "/Other").GetPrim()
        UsdPhysics.MaterialAPI.Apply(prim)
        MPMMaterialAPI(prim).CreateMpmElasticDampingAttr(10.0)
        MPMMaterialAPI(prim).CreateMpmYoungsModulusAttr(0.0)
        self.assertEqual(self.validate(prim), [])

    def test_selected_by_keywords(self):
        self.damping.Set(10.0)
        self.modulus.Set(0.0)
        for keyword in ["NewtonMPMMaterialAPI", "NewtonMPM", "NewtonValidators"]:
            with self.subTest(keyword=keyword):
                self.assertIn(DAMPING, self.validate_with_keywords(keyword))


if __name__ == "__main__":
    unittest.main()
