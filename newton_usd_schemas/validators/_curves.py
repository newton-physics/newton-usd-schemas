# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math

from pxr import Gf, Sdf, Usd

from ._limits import hard_limits, outside_hard_limits
from ._registration import Finding, TimeRange, native_prim_task, register_prim_validator, validator_name

VBD_CURVES_MATERIAL_VALIDATOR = validator_name("VbdCurvesMaterialValidator")
_COMPANION_API = "PhysicsCurvesDeformableMaterialAPI"
VBD_CURVES_MATERIAL_COMPANION_ERROR = "VbdCurvesMaterialCompanionAPIMissing"
VBD_CURVES_MATERIAL_TIME_SAMPLED_ERROR = "VbdCurvesMaterialCoefficientTimeSampled"
VBD_CURVES_MATERIAL_INVALID_ERROR = "VbdCurvesMaterialCoefficientInvalid"
_COEFFICIENTS = {
    "newton:vbd:rod:relaxationTime",
    "newton:vbd:rod:bendRelaxationRatio",
    "newton:vbd:rod:twistRelaxationRatio",
    "newton:vbd:rod:stretchRelaxationRatio",
}


def check_vbd_curves_material(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI("NewtonVbdCurvesMaterialAPI"):
        return []
    findings = []
    has_coefficients = False
    for attr in prim.GetAuthoredAttributes():
        name = attr.GetName()
        if name not in _COEFFICIENTS or not attr.HasAuthoredValue():
            continue
        has_coefficients = True
        if attr.GetNumTimeSamples() or attr.GetResolveInfo().GetSource() == Usd.ResolveInfoSourceSpline:
            findings.append(
                Finding(
                    VBD_CURVES_MATERIAL_TIME_SAMPLED_ERROR,
                    attr,
                    f"{name} on <{prim.GetPath()}> has time samples or a spline, which Newton does not read. Author it at default time.",
                )
            )
        # A time sample alone can make Get() return the schema fallback.
        value = attr.Get()
        if value is None or attr.GetResolveInfo(Usd.TimeCode.Default()).GetSource() != Usd.ResolveInfoSourceDefault:
            continue
        # GetTypeName() reports the schema type. Skip metadata and animation blocks above the resolved default.
        authored_type = next((spec.typeName for spec in attr.GetPropertyStack() if isinstance(spec.default, type(value))), None)
        valid_type = authored_type == Sdf.ValueTypeNames.Float4 and isinstance(value, Gf.Vec4f)
        if not valid_type or not all(math.isfinite(x) and x >= 0 for x in value):
            # Leave range failures to the limits rule unless an asset relaxes the schema minimum.
            if valid_type and outside_hard_limits(value, *hard_limits(attr)):
                continue
            authored = "" if valid_type else f", authored as {authored_type}"
            findings.append(
                Finding(
                    VBD_CURVES_MATERIAL_INVALID_ERROR,
                    attr,
                    f"{name} on <{prim.GetPath()}> is {value!r}{authored}. Expected float4 with finite and nonnegative values.",
                )
            )

    # PrimTypeInfo includes composed, explicitly applied proposal schemas even without their plugin.
    # GetAppliedSchemas also includes registered APIs supplied by other schemas.
    if has_coefficients and _COMPANION_API not in prim.GetPrimTypeInfo().GetAppliedAPISchemas() and _COMPANION_API not in prim.GetAppliedSchemas():
        findings.append(
            Finding(VBD_CURVES_MATERIAL_COMPANION_ERROR, prim, f"Curve material coefficients on <{prim.GetPath()}> require {_COMPANION_API}.")
        )

    return findings


register_prim_validator("VbdCurvesMaterialValidator", native_prim_task(check_vbd_curves_material))
