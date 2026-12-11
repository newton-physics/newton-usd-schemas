# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Gf, Sdf, Ts, Usd, UsdShade
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

COMPANION_ERROR = "CurvesMaterialCompanionAPIMissing"
INVALID_ERROR = "CurvesMaterialCoefficientInvalid"
LIMITS_ERROR = "AttributeOutsideHardLimits"
TIME_SAMPLED_ERROR = "CurvesMaterialCoefficientTimeSampled"
NAMES = ("RelaxationTime", *(f"{mode}Relaxation{form}" for mode in ("Bend", "Twist", "Stretch") for form in ("Ratio", "Stiffness")))


class TestCurvesMaterialValidator(ValidatorTestCase):
    validator_name = validators.CURVES_MATERIAL_VALIDATOR

    def setUp(self):
        super().setUp()
        self.material: Usd.Prim = UsdShade.Material.Define(self.stage, "/CableMaterial").GetPrim()
        self.material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        self.material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")

    def attr(self, name: str) -> Usd.Attribute:
        return self.material.GetAttribute(f"newton:curves{name}")

    def test_valid_coefficients(self):
        """Accept unauthored fallbacks, finite nonnegative values, blocked values, and other attributes of the material."""
        self.assertEqual(self.validate(self.material), [])
        self.material.GetAttribute("physics:density").Set(1000.0)
        self.attr("RelaxationTime").Set(Gf.Vec4f(0.5, 5.0, 0.0, 0.0))
        self.attr("BendRelaxationRatio").Set(Gf.Vec4f(2.0, 0.0, 0.0, 0.0))
        self.attr("StretchRelaxationRatio").Set(Gf.Vec4f(0.0, 1.0, 0.0, 0.0))
        self.attr("TwistRelaxationRatio").Block()
        self.attr("DahlMaxPersistentCurvature").Set(0.1)
        self.attr("DahlTransitionCurvature").Set(0.025)
        self.attr("BendDamping").Set(0.2, 1.0)
        self.assertEqual(self.validate(self.material), [])

    def test_invalid_coefficient(self):
        """Report an infinite component of each relaxation attribute and an infinite Dahl curvature."""
        for name in (*NAMES, "DahlMaxPersistentCurvature", "DahlTransitionCurvature"):
            with self.subTest(name=name):
                attr = self.attr(name)
                attr.Set(math.inf if "Dahl" in name else Gf.Vec4f(0.0, 0.0, math.inf, 0.0))
                self.assertEqual(self.validate(self.material), [(INVALID_ERROR, attr.GetPath())])
                attr.Clear()

    def test_missing_companion_api(self):
        """Report a material that authors a coefficient without a composed PhysicsCurvesDeformableMaterialAPI."""
        material = UsdShade.Material.Define(self.stage, "/Extension").GetPrim()
        material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        material.GetAttribute("newton:curvesRelaxationTime").Set(Gf.Vec4f(0.0))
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

    def test_missing_companion_api_for_damping(self):
        """Report a material that overrides damping without PhysicsCurvesDeformableMaterialAPI."""
        material = UsdShade.Material.Define(self.stage, "/Extension").GetPrim()
        material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        material.GetAttribute("newton:curvesBendDamping").Set(0.5)
        self.assertEqual(self.validate(material), [(COMPANION_ERROR, material.GetPath())])

    def test_companion_api_not_required_without_coefficients(self):
        """Accept metadata-only, blocked, sentinel-damping, and time-sampled-only damping attributes without the companion API."""
        material = UsdShade.Material.Define(self.stage, "/Extension").GetPrim()
        material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        material.GetAttribute("newton:curvesTwistRelaxationRatio").SetCustomDataByKey("label", "branch ratios")
        material.GetAttribute("newton:curvesBendDamping").Set(-math.inf)
        material.GetAttribute("newton:curvesShearDamping").Set(0.2, 1.0)
        damping = material.GetAttribute("newton:curvesStretchDamping")
        damping.Block()
        damping.Set(0.2, 1.0)
        material.GetAttribute("newton:curvesRelaxationTime").Block()
        self.assertEqual(self.validate(material), [])

    def test_damping_defaults(self):
        """Validate imported damping defaults while allowing authored time samples and the engine sentinel."""
        for mode in ("Stretch", "Shear", "Bend", "Twist"):
            attr = self.attr(mode + "Damping")
            attr.Set(0.25, 1.0)
            for value, errors in (
                (-math.inf, []),
                (0.0, []),
                (0.5, []),
                (-1.0, [LIMITS_ERROR]),
                (math.nan, [LIMITS_ERROR]),
                (math.inf, [INVALID_ERROR]),
            ):
                with self.subTest(mode=mode, value=value):
                    attr.Set(value)
                    self.assertEqual(self.validate_with_keywords("NewtonValidators"), errors)
            attr.Clear()

    def test_damping_default_of_another_numeric_type(self):
        """Check a damping default authored with another numeric type against the float32 range, as Newton does."""
        float32_max = (2 - 2**-23) * 2**127
        for type_name, valid, invalid, error_name in (
            (Sdf.ValueTypeNames.Int, 2, -1, LIMITS_ERROR),
            (Sdf.ValueTypeNames.Double, float32_max, 2 * float32_max, INVALID_ERROR),
        ):
            with self.subTest(type_name=type_name):
                material = UsdShade.Material.Define(self.stage, f"/Number{type_name}").GetPrim()
                attr = material.CreateAttribute("newton:curvesBendDamping", type_name)
                material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
                material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")
                # Usd.Attribute.Set converts to the schema's float once the API is applied. The layer keeps the authored type.
                spec = self.stage.GetRootLayer().GetAttributeAtPath(attr.GetPath())
                spec.default = valid
                self.assertEqual(self.validate(material), [])
                spec.default = invalid
                self.assertEqual(self.validate_with_keywords("NewtonValidators"), [error_name])
                if error_name == INVALID_ERROR:
                    (error,) = self.validator.Validate(material)
                    self.assertIn("float32", error.GetMessage())
                attr.Clear()

    def test_damping_default_that_is_not_a_number(self):
        """Report a damping default that Newton cannot convert to a number."""
        for type_name, value in ((Sdf.ValueTypeNames.String, "high"), (Sdf.ValueTypeNames.Bool, True)):
            with self.subTest(type_name=type_name):
                material = UsdShade.Material.Define(self.stage, f"/NotANumber{type_name}").GetPrim()
                attr = material.CreateAttribute("newton:curvesTwistDamping", type_name)
                attr.Set(value)
                material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
                material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")
                self.assertEqual(self.validate(material), [(INVALID_ERROR, attr.GetPath())])

    def test_conflicting_branch_stiffness(self):
        """Each mode may use a ratio and an absolute stiffness in different branches."""
        for mode in ("Bend", "Twist", "Stretch"):
            with self.subTest(mode=mode):
                ratio = self.attr(f"{mode}RelaxationRatio")
                rigidity = self.attr(f"{mode}RelaxationStiffness")
                ratio.Set(Gf.Vec4f(1.0, 0.0, 0.0, 0.0))
                rigidity.Set(Gf.Vec4f(0.0, 2.0, 0.0, 0.0))
                self.assertEqual(self.validate(self.material), [])
                rigidity.Set(Gf.Vec4f(3.0, 2.0, 0.0, 0.0))
                self.assertEqual(self.validate(self.material), [("CurvesRelaxationCoefficientsConflict", rigidity.GetPath())])
                ratio.Block()
                self.assertEqual(self.validate(self.material), [])
                rigidity.Clear()

    def test_invalid_error_message(self):
        """Report the attribute, prim, value, and requirement without fixers."""
        attr = self.attr("BendRelaxationRatio")
        attr.Set(Gf.Vec4f(1.0, math.inf, 0.0, 0.0))
        (error,) = self.validator.Validate(self.material)
        self.assertEqual(error.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(error.GetFixersByErrorName(), [])
        for text in ("newton:curvesBendRelaxationRatio", "/CableMaterial", "inf", "float4", "finite and nonnegative"):
            self.assertIn(text, error.GetMessage())

    def test_range_is_left_to_the_hard_limits_validator(self):
        """Leave negative and NaN components to the hard limits validator, which reports each attribute once."""
        for name, value in (
            ("DahlMaxPersistentCurvature", -1.0),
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
        for name, minimum, value in (
            ("DahlMaxPersistentCurvature", -2.0, -1.0),
            ("RelaxationTime", Gf.Vec4f(-2.0), Gf.Vec4f(0.0, 0.0, 0.0, -1.0)),
        ):
            with self.subTest(name=name):
                attr = self.attr(name)
                attr.GetHardLimits().SetMinimum(minimum)
                attr.Set(value)
                self.assertEqual(self.validate(self.material), [(INVALID_ERROR, attr.GetPath())])
                self.assertEqual(self.validate_with_keywords("NewtonValidators"), [INVALID_ERROR])
                attr.Clear()

    def test_wrong_type_outside_hard_limits(self):
        """Read the type from the layer that supplies the default, even when a stronger layer supplies metadata."""
        material = UsdShade.Material.Define(self.stage, "/Double").GetPrim()
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            attr = material.CreateAttribute("newton:curvesDahlTransitionCurvature", Sdf.ValueTypeNames.Double)
            attr.Set(-0.125)
        material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")
        attr.SetDisplayName("Transition curvature")
        self.assertEqual(self.validate(material), [(INVALID_ERROR, attr.GetPath())])
        (error,) = self.validator.Validate(material)
        self.assertIn("authored as double", error.GetMessage())
        self.assertEqual(self.validate_with_keywords("NewtonValidators"), sorted([INVALID_ERROR, LIMITS_ERROR]))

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
        self.attr("BendRelaxationStiffness").Set(Gf.Vec4f(1.0, 0.0, 0.0, 0.0))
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
        for text in ("newton:curvesStretchRelaxationRatio", "/CableMaterial", "time samples", "default time"):
            self.assertIn(text, error.GetMessage())

    def test_composed_dahl_spline(self):
        """Report a resolved spline and accept a stronger static default or block that masks it."""
        attr = self.attr("DahlTransitionCurvature")
        weak = Sdf.Layer.CreateAnonymous()
        self.stage.GetRootLayer().subLayerPaths.append(weak.identifier)
        with Usd.EditContext(self.stage, weak):
            spline = Ts.Spline("float")
            spline.SetKnot(Ts.Knot("float", time=1.0, value=1.5))
            attr.SetSpline(spline)
        self.assertEqual(self.validate(self.material), [(TIME_SAMPLED_ERROR, attr.GetPath())])
        attr.Block()
        self.assertEqual(self.validate(self.material), [])
        attr.Set(0.25)
        self.assertEqual(self.validate(self.material), [])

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
        for keyword in ("NewtonValidators", "NewtonCurves", "NewtonCurvesDeformableMaterialAPI"):
            with self.subTest(keyword=keyword):
                self.assertEqual(self.validate_with_keywords(keyword), [INVALID_ERROR])

    def test_requires_api(self):
        """Ignore relaxation attributes on a material without NewtonCurvesDeformableMaterialAPI."""
        self.attr("RelaxationTime").Set(Gf.Vec4f(math.inf, 0.0, 0.0, 0.0))
        self.material.RemoveAPI("NewtonCurvesDeformableMaterialAPI")
        self.assertEqual(self.validate(self.material), [])

    def test_scalar_authored_before_applying_schema(self):
        """Reject a wrong authored type even when its numeric components are valid."""
        material = UsdShade.Material.Define(self.stage, "/Scalar").GetPrim()
        time = material.CreateAttribute("newton:curvesRelaxationTime", Sdf.ValueTypeNames.Float)
        rigidity = material.CreateAttribute("newton:curvesBendRelaxationStiffness", Sdf.ValueTypeNames.Float3)
        curvature = material.CreateAttribute("newton:curvesDahlTransitionCurvature", Sdf.ValueTypeNames.Double)
        time.Set(1.0)
        rigidity.Set(Gf.Vec3f(0.25))
        curvature.Set(0.125)
        material.ApplyAPI("NewtonCurvesDeformableMaterialAPI")
        material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")
        material.GetAttribute("newton:curvesBendRelaxationRatio").Set(Gf.Vec4f(1.0))
        self.assertCountEqual(self.validate(material), [(INVALID_ERROR, attr.GetPath()) for attr in (time, rigidity, curvature)])


if __name__ == "__main__":
    unittest.main()
