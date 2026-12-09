# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math

from pxr import Gf, Sdf, Usd

from ._limits import hard_limits, outside_hard_limits
from ._registration import Finding, TimeRange, native_prim_task, register_prim_validator, validator_name

CURVES_MATERIAL_VALIDATOR = validator_name("CurvesMaterialValidator")
_COMPANION_API = "PhysicsCurvesDeformableMaterialAPI"
_FLOAT32_MAX = (2 - 2**-23) * 2**127
CURVES_MATERIAL_COMPANION_ERROR = "CurvesMaterialCompanionAPIMissing"
CURVES_MATERIAL_TIME_SAMPLED_ERROR = "CurvesMaterialCoefficientTimeSampled"
CURVES_MATERIAL_INVALID_ERROR = "CurvesMaterialCoefficientInvalid"
CURVES_RELAXATION_CONFLICT_ERROR = "CurvesRelaxationCoefficientsConflict"
_RELAXATION_PAIRS = tuple((f"newton:curves{mode}RelaxationRatio", f"newton:curves{mode}RelaxationStiffness") for mode in ("Bend", "Twist", "Stretch"))
_DAMPING_NAMES = {f"newton:curves{mode}Damping" for mode in ("Stretch", "Shear", "Bend", "Twist")}
_COEFFICIENT_TYPES = {
    **dict.fromkeys(_DAMPING_NAMES, Sdf.ValueTypeNames.Float),
    "newton:curvesRelaxationTime": Sdf.ValueTypeNames.Float4,
    **{name: Sdf.ValueTypeNames.Float4 for pair in _RELAXATION_PAIRS for name in pair},
    "newton:curvesDahlMaxPersistentCurvature": Sdf.ValueTypeNames.Float,
    "newton:curvesDahlTransitionCurvature": Sdf.ValueTypeNames.Float,
}


def check_curves_material(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI("NewtonCurvesDeformableMaterialAPI"):
        return []
    findings = []
    values = {}
    has_coefficients = False
    for attr in prim.GetAuthoredAttributes():
        name = attr.GetName()
        expected = _COEFFICIENT_TYPES.get(name)
        if expected is None or not attr.HasAuthoredValue():
            continue
        value = attr.Get()
        is_damping = name in _DAMPING_NAMES
        # Newton imports the damping default; -inf requests the engine default.
        if is_damping and (value is None or value == -math.inf):
            continue
        has_coefficients = True
        if not is_damping and (attr.GetNumTimeSamples() or attr.GetResolveInfo().GetSource() == Usd.ResolveInfoSourceSpline):
            findings.append(
                Finding(
                    CURVES_MATERIAL_TIME_SAMPLED_ERROR,
                    attr,
                    f"{name} on <{prim.GetPath()}> has time samples or a spline, which Newton does not read. Author it at default time.",
                )
            )
        # A blocked default resolves to None, also when time samples make the attribute authored
        if value is None:
            continue
        if is_damping:
            # Newton converts a damping default from any numeric scalar type within float32 and rejects every other type.
            authored_type = expected if isinstance(value, (int, float)) and not isinstance(value, bool) else None
        else:
            # GetTypeName() returns the schema type even if the resolved default was authored as another type.
            authored_type = next((spec.typeName for spec in attr.GetPropertyStack() if spec.HasDefaultValue()), expected)
        components = value if isinstance(value, Gf.Vec4f) else (value,)
        if authored_type != expected or not all(0 <= x <= _FLOAT32_MAX for x in components):
            # The range rule reports violations of composed limits. A material's domain also applies if an asset relaxes those limits.
            if authored_type == expected and outside_hard_limits(value, *hard_limits(attr)):
                continue
            requirement = (
                "a nonnegative number within the finite float32 range or -inf for the engine default"
                if is_damping
                else f"{expected} with finite and nonnegative values"
            )
            authored = "" if is_damping or authored_type == expected else f", authored as {authored_type}"
            findings.append(
                Finding(
                    CURVES_MATERIAL_INVALID_ERROR,
                    attr,
                    f"{name} on <{prim.GetPath()}> is {value!r}{authored}. Expected {requirement}.",
                )
            )
        else:
            values[name] = value

    # PrimTypeInfo includes composed, explicitly applied proposal schemas even without their plugin.
    # GetAppliedSchemas also includes registered APIs supplied by other schemas.
    if has_coefficients and _COMPANION_API not in prim.GetPrimTypeInfo().GetAppliedAPISchemas() and _COMPANION_API not in prim.GetAppliedSchemas():
        findings.append(
            Finding(CURVES_MATERIAL_COMPANION_ERROR, prim, f"Curve material coefficients on <{prim.GetPath()}> require {_COMPANION_API}.")
        )

    for ratio, stiffness in _RELAXATION_PAIRS:
        if ratio in values and stiffness in values:
            overlaps = [i for i, (r, k) in enumerate(zip(values[ratio], values[stiffness])) if r > 0 and k > 0]
            if overlaps:
                findings.append(
                    Finding(
                        CURVES_RELAXATION_CONFLICT_ERROR,
                        prim.GetAttribute(stiffness),
                        f"{ratio} and {stiffness} on <{prim.GetPath()}> both specify component indices {overlaps}. Choose one per component.",
                    )
                )

    return findings


register_prim_validator("CurvesMaterialValidator", native_prim_task(check_curves_material))
