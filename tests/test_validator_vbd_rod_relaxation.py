# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Gf, Sdf, Usd, UsdShade
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

INFINITE_ERROR = "InfiniteRodRelaxationCoefficient"
TIME_SAMPLED_ERROR = "TimeSampledRodRelaxationCoefficient"
NAMES = ("relaxationTime", "bendRelaxationRatio", "twistRelaxationRatio", "stretchRelaxationRatio")


class TestVbdRodRelaxationValidator(ValidatorTestCase):
    validator_name = validators.VBD_ROD_RELAXATION_VALIDATOR

    def setUp(self):
        super().setUp()
        self.material: Usd.Prim = UsdShade.Material.Define(self.stage, "/CableMaterial").GetPrim()
        self.material.ApplyAPI("NewtonVbdCurvesMaterialAPI")

    def attr(self, name: str) -> Usd.Attribute:
        return self.material.GetAttribute(f"newton:vbd:rod:{name}")

    def test_valid_coefficients(self):
        """Accept unauthored fallbacks, finite nonnegative values, and blocked values."""
        self.assertEqual(self.validate(self.material), [])
        self.attr("relaxationTime").Set(Gf.Vec4f(0.5, 5.0, 0.0, 0.0))
        self.attr("bendRelaxationRatio").Set(Gf.Vec4f(2.0, 0.0, 0.0, 0.0))
        self.attr("stretchRelaxationRatio").Set(Gf.Vec4f(0.0, 1.0, 0.0, 0.0))
        self.attr("twistRelaxationRatio").Block()
        self.assertEqual(self.validate(self.material), [])

    def test_infinite_coefficient(self):
        """Report positive or negative infinity on any component of each relaxation attribute."""
        for name in NAMES:
            for value in (math.inf, -math.inf):
                with self.subTest(name=name, value=value):
                    attr = self.attr(name)
                    attr.Set(Gf.Vec4f(0.0, 0.0, value, 0.0))
                    self.assertEqual(self.validate(self.material), [(INFINITE_ERROR, attr.GetPath())])
                    attr.Clear()

    def test_infinite_error_message(self):
        """Report the attribute, prim, value, and finiteness requirement without fixers."""
        attr = self.attr("bendRelaxationRatio")
        attr.Set(Gf.Vec4f(1.0, math.inf, 0.0, 0.0))
        (error,) = self.validator.Validate(self.material)
        self.assertEqual(error.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(error.GetFixersByErrorName(), [])
        for text in ("newton:vbd:rod:bendRelaxationRatio", "/CableMaterial", "inf", "finite"):
            self.assertIn(text, error.GetMessage())

    def test_negative_and_nan_deferred_to_hard_limits(self):
        """Leave finite negative and NaN components to the generic hard limits validator."""
        attr = self.attr("relaxationTime")
        for value in (-1.0, math.nan):
            with self.subTest(value=value):
                attr.Set(Gf.Vec4f(0.0, value, 0.0, 0.0))
                self.assertEqual(self.validate(self.material), [])
                self.assertEqual(self.validate_with_keywords("NewtonValidators"), ["AttributeOutsideHardLimits"])

    def test_time_sampled_coefficient(self):
        """Report time-sampled coefficients whether or not a default value is also authored."""
        attr = self.attr("relaxationTime")
        attr.Set(Gf.Vec4f(0.5), 1.0)
        self.assertEqual(self.validate(self.material), [(TIME_SAMPLED_ERROR, attr.GetPath())])
        attr.Set(Gf.Vec4f(0.5))
        self.assertEqual(self.validate(self.material), [(TIME_SAMPLED_ERROR, attr.GetPath())])
        attr.Clear()
        self.assertEqual(self.validate(self.material), [])

    def test_stronger_default_or_block_masks_weaker_time_samples(self):
        """Accept weaker-layer time samples when a stronger layer blocks or overrides them with a default."""
        attr = self.attr("relaxationTime")
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            attr.Set(Gf.Vec4f(0.5, 0.0, 0.0, 0.0), 1.0)
        self.assertEqual(self.validate(self.material), [(TIME_SAMPLED_ERROR, attr.GetPath())])

        attr.Block()
        self.assertEqual(self.validate(self.material), [])

        attr.Set(Gf.Vec4f(0.25, 0.0, 0.0, 0.0))
        self.assertEqual(self.validate(self.material), [])

    def test_time_sampled_error_message(self):
        """Report the attribute, prim, and default-time authoring requirement without fixers."""
        attr = self.attr("stretchRelaxationRatio")
        attr.Set(Gf.Vec4f(1.0, 0.0, 0.0, 0.0), 1.0)
        (error,) = self.validator.Validate(self.material)
        self.assertEqual(error.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(error.GetFixersByErrorName(), [])
        for text in ("newton:vbd:rod:stretchRelaxationRatio", "/CableMaterial", "time samples", "default time"):
            self.assertIn(text, error.GetMessage())

    def test_infinite_time_sampled_coefficient_reports_both(self):
        """Report both time samples and an infinite default value when both are present."""
        attr = self.attr("bendRelaxationRatio")
        attr.Set(Gf.Vec4f(math.inf, 0.0, 0.0, 0.0))
        attr.Set(Gf.Vec4f(1.0, 0.0, 0.0, 0.0), 2.0)
        self.assertEqual(
            sorted(self.validate(self.material)),
            [(INFINITE_ERROR, attr.GetPath()), (TIME_SAMPLED_ERROR, attr.GetPath())],
        )

    def test_selected_by_keywords(self):
        """Select the validator through its schema, topic, and plugin keywords."""
        self.attr("twistRelaxationRatio").Set(Gf.Vec4f(0.0, math.inf, 0.0, 0.0))
        for keyword in ("NewtonValidators", "NewtonVbd", "NewtonVbdCurvesMaterialAPI"):
            with self.subTest(keyword=keyword):
                self.assertEqual(self.validate_with_keywords(keyword), [INFINITE_ERROR])

    def test_requires_api(self):
        """Ignore relaxation attributes on a material without NewtonVbdCurvesMaterialAPI."""
        self.attr("relaxationTime").Set(Gf.Vec4f(math.inf, 0.0, 0.0, 0.0))
        self.material.RemoveAPI("NewtonVbdCurvesMaterialAPI")
        self.assertEqual(self.validate(self.material), [])

    def test_ignore_other_type(self):
        """Ignore a custom attribute whose type does not match the schema's float4 type."""
        # A scalar authored before the schema is applied keeps its type: OpenUSD reports the mismatch, not this validator.
        material = UsdShade.Material.Define(self.stage, "/Scalar").GetPrim()
        material.CreateAttribute("newton:vbd:rod:relaxationTime", Sdf.ValueTypeNames.Float).Set(math.inf)
        material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        self.assertEqual(self.validate(material), [])


if __name__ == "__main__":
    unittest.main()
