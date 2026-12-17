# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Gf, Sdf, Ts, Usd, UsdShade
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

COMPANION_ERROR = "VbdCurvesMaterialCompanionAPIMissing"
INVALID_ERROR = "VbdCurvesMaterialCoefficientInvalid"
LIMITS_ERROR = "AttributeOutsideHardLimits"
TIME_SAMPLED_ERROR = "VbdCurvesMaterialCoefficientTimeSampled"


class TestVbdCurvesMaterialValidator(ValidatorTestCase):
    validator_name = validators.VBD_CURVES_MATERIAL_VALIDATOR

    def setUp(self):
        super().setUp()
        self.material: Usd.Prim = UsdShade.Material.Define(self.stage, "/CableMaterial").GetPrim()
        self.material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        self.material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")

    def attr(self, name: str) -> Usd.Attribute:
        return self.material.GetAttribute(f"newton:vbd:rod:{name[0].lower()}{name[1:]}")

    def test_valid_coefficients(self):
        """Accept unauthored fallbacks, finite nonnegative values, blocked values, and other attributes of the material."""
        self.assertEqual(self.validate(self.material), [])
        self.material.GetAttribute("physics:density").Set(1000.0)
        self.attr("RelaxationTime").Set(Gf.Vec4f(0.5, 5.0, 0.0, 0.0))
        self.attr("BendRelaxationRatio").Set(Gf.Vec4f(2.0, 0.0, 0.0, 0.0))
        self.attr("StretchRelaxationRatio").Set(Gf.Vec4f(0.0, 1.0, 0.0, 0.0))
        self.attr("TwistRelaxationRatio").Block()
        self.assertEqual(self.validate(self.material), [])

    def test_invalid_coefficient(self):
        """Report an infinite component of each relaxation attribute."""
        for name in ("RelaxationTime", "BendRelaxationRatio", "TwistRelaxationRatio", "StretchRelaxationRatio"):
            with self.subTest(name=name):
                attr = self.attr(name)
                attr.Set(Gf.Vec4f(0.0, 0.0, math.inf, 0.0))
                self.assertEqual(self.validate(self.material), [(INVALID_ERROR, attr.GetPath())])
                attr.Clear()

    def test_missing_companion_api(self):
        """Report a material that authors a coefficient without a composed PhysicsCurvesDeformableMaterialAPI."""
        material = UsdShade.Material.Define(self.stage, "/Extension").GetPrim()
        material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        material.GetAttribute("newton:vbd:rod:relaxationTime").Set(Gf.Vec4f(0.0))
        self.assertEqual(self.validate(material), [(COMPANION_ERROR, material.GetPath())])
        (error,) = self.validator.Validate(material)
        self.assertEqual(error.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(error.GetFixersByErrorName(), [])
        for text in ("/Extension", "PhysicsCurvesDeformableMaterialAPI"):
            self.assertIn(text, error.GetMessage())
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")
        self.assertEqual(self.validate(material), [])

    def test_companion_api_not_required_without_coefficients(self):
        """Accept metadata-only and blocked attributes without the companion API."""
        material = UsdShade.Material.Define(self.stage, "/Extension").GetPrim()
        material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        material.GetAttribute("newton:vbd:rod:twistRelaxationRatio").SetCustomDataByKey("label", "branch ratios")
        material.GetAttribute("newton:vbd:rod:relaxationTime").Block()
        self.assertEqual(self.validate(material), [])

    def test_invalid_error_message(self):
        """Report the attribute, prim, value, and requirement without fixers."""
        attr = self.attr("BendRelaxationRatio")
        attr.Set(Gf.Vec4f(1.0, math.inf, 0.0, 0.0))
        (error,) = self.validator.Validate(self.material)
        self.assertEqual(error.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(error.GetFixersByErrorName(), [])
        for text in ("newton:vbd:rod:bendRelaxationRatio", "/CableMaterial", "inf", "float4", "finite and nonnegative"):
            self.assertIn(text, error.GetMessage())

    def test_range_is_left_to_the_hard_limits_validator(self):
        """Leave negative and NaN components to the hard limits validator, which reports each attribute once."""
        for name, value in (
            ("RelaxationTime", Gf.Vec4f(0.0, -1.0, 0.0, 0.0)),
            ("BendRelaxationRatio", Gf.Vec4f(0.0, 0.0, math.nan, 0.0)),
        ):
            with self.subTest(name=name):
                attr = self.attr(name)
                attr.Set(value)
                self.assertEqual(self.validate(self.material), [])
                self.assertEqual(self.validate_with_keywords("NewtonValidators"), [LIMITS_ERROR])
                attr.Clear()

    def test_relaxed_hard_limits_cannot_allow_negative_coefficients(self):
        """Report the material-domain error even when an authored minimum allows the value."""
        attr = self.attr("RelaxationTime")
        attr.GetHardLimits().SetMinimum(Gf.Vec4f(-2.0))
        attr.Set(Gf.Vec4f(0.0, 0.0, 0.0, -1.0))
        self.assertEqual(self.validate(self.material), [(INVALID_ERROR, attr.GetPath())])
        self.assertEqual(self.validate_with_keywords("NewtonValidators"), [INVALID_ERROR])

    def test_wrong_type_outside_hard_limits(self):
        """Read the type from the layer that supplies the default, even when a stronger layer supplies metadata."""
        material = UsdShade.Material.Define(self.stage, "/Double").GetPrim()
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            attr = material.CreateAttribute("newton:vbd:rod:stretchRelaxationRatio", Sdf.ValueTypeNames.Double4)
            attr.Set(Gf.Vec4d(-0.125))
        material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")
        attr.SetDisplayName("Stretch relaxation ratio")
        self.assertEqual(self.validate(material), [(INVALID_ERROR, attr.GetPath())])
        (error,) = self.validator.Validate(material)
        self.assertIn("authored as double4", error.GetMessage())
        self.assertEqual(self.validate_with_keywords("NewtonValidators"), sorted([INVALID_ERROR, LIMITS_ERROR]))

        # Blocking animation still leaves the weaker default in effect.
        attr.BlockAnimation()
        self.assertEqual(self.validate(material), [(INVALID_ERROR, attr.GetPath())])

    def test_time_sampled_coefficient(self):
        """Report time-sampled coefficients whether or not a default value is also authored."""
        attr = self.attr("RelaxationTime")
        attr.Set(Gf.Vec4f(0.5), 1.0)
        self.assertEqual(self.validate(self.material), [(TIME_SAMPLED_ERROR, attr.GetPath())])
        attr.Set(Gf.Vec4f(0.5))
        self.assertEqual(self.validate(self.material), [(TIME_SAMPLED_ERROR, attr.GetPath())])
        attr.Clear()
        self.assertEqual(self.validate(self.material), [])

    def test_stronger_default_or_block_masks_weaker_time_samples(self):
        """Accept weaker-layer time samples when a stronger layer blocks or overrides them with a default."""
        attr = self.attr("RelaxationTime")
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            attr.Set(Gf.Vec4f(0.5, 0.0, 0.0, 0.0), 1.0)
        self.assertEqual(self.validate(self.material), [(TIME_SAMPLED_ERROR, attr.GetPath())])

        attr.Block()
        self.assertEqual(self.validate(self.material), [])

        attr.Set(Gf.Vec4f(0.25, 0.0, 0.0, 0.0))
        self.assertEqual(self.validate(self.material), [])

    def test_blocked_default_with_time_samples(self):
        """Report only the time samples of a coefficient whose default is blocked."""
        ratio = self.attr("BendRelaxationRatio")
        ratio.Block()
        ratio.Set(Gf.Vec4f(0.5, 0.0, 0.0, 0.0), 1.0)
        self.assertTrue(ratio.HasAuthoredValue())
        self.assertIsNone(ratio.Get())
        self.assertEqual(self.validate(self.material), [(TIME_SAMPLED_ERROR, ratio.GetPath())])

    def test_time_sampled_error_message(self):
        """Report the attribute, prim, and default-time authoring requirement without fixers."""
        attr = self.attr("StretchRelaxationRatio")
        attr.Set(Gf.Vec4f(1.0, 0.0, 0.0, 0.0), 1.0)
        (error,) = self.validator.Validate(self.material)
        self.assertEqual(error.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(error.GetFixersByErrorName(), [])
        for text in ("newton:vbd:rod:stretchRelaxationRatio", "/CableMaterial", "time samples", "default time"):
            self.assertIn(text, error.GetMessage())

    def test_composed_spline(self):
        """Report a resolved spline and accept a stronger static default or block that masks it."""
        material = UsdShade.Material.Define(self.stage, "/Animated").GetPrim()
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            # USD only allows splines on scalars, so author it before applying the schema.
            attr = material.CreateAttribute("newton:vbd:rod:relaxationTime", Sdf.ValueTypeNames.Float)
            spline = Ts.Spline("float")
            spline.SetKnot(Ts.Knot("float", time=1.0, value=1.5))
            attr.SetSpline(spline)
        material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")
        self.assertEqual(self.validate(material), [(TIME_SAMPLED_ERROR, attr.GetPath())])
        attr.Block()
        self.assertEqual(self.validate(material), [])
        attr.Set(Gf.Vec4f(0.25))
        self.assertEqual(self.validate(material), [])

    def test_invalid_time_sampled_coefficient_reports_both(self):
        """Report both time samples and an invalid default value when both are present."""
        attr = self.attr("BendRelaxationRatio")
        attr.Set(Gf.Vec4f(math.inf, 0.0, 0.0, 0.0))
        attr.Set(Gf.Vec4f(1.0, 0.0, 0.0, 0.0), 2.0)
        self.assertEqual(
            sorted(self.validate(self.material)),
            [(INVALID_ERROR, attr.GetPath()), (TIME_SAMPLED_ERROR, attr.GetPath())],
        )

    def test_selected_by_keywords(self):
        """Select the validator through its schema, topic, and plugin keywords."""
        self.attr("TwistRelaxationRatio").Set(Gf.Vec4f(0.0, math.inf, 0.0, 0.0))
        for keyword in ("NewtonValidators", "NewtonVbd", "NewtonVbdCurvesMaterialAPI"):
            with self.subTest(keyword=keyword):
                self.assertEqual(self.validate_with_keywords(keyword), [INVALID_ERROR])

    def test_requires_api(self):
        """Ignore relaxation attributes on a material without NewtonVbdCurvesMaterialAPI."""
        self.attr("RelaxationTime").Set(Gf.Vec4f(math.inf, 0.0, 0.0, 0.0))
        self.material.RemoveAPI("NewtonVbdCurvesMaterialAPI")
        self.assertEqual(self.validate(self.material), [])

    def test_scalar_authored_before_applying_schema(self):
        """Reject a wrong authored type even when its numeric components are valid."""
        material = UsdShade.Material.Define(self.stage, "/Scalar").GetPrim()
        time = material.CreateAttribute("newton:vbd:rod:relaxationTime", Sdf.ValueTypeNames.Float)
        ratio = material.CreateAttribute("newton:vbd:rod:bendRelaxationRatio", Sdf.ValueTypeNames.Float3)
        # A color4f value has the Python type of a float4 value, so only its authored type tells them apart.
        color = material.CreateAttribute("newton:vbd:rod:twistRelaxationRatio", Sdf.ValueTypeNames.Color4f)
        time.Set(1.0)
        ratio.Set(Gf.Vec3f(0.25))
        color.Set(Gf.Vec4f(0.25))
        material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")
        self.assertCountEqual(self.validate(material), [(INVALID_ERROR, attr.GetPath()) for attr in (time, ratio, color)])


if __name__ == "__main__":
    unittest.main()
