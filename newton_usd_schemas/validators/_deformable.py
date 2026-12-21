# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math

from pxr import Usd, UsdGeom

from .._impl import PointsDeformableSimAPI, Tokens
from ._registration import Finding, TimeRange, native_prim_task, register_prim_validator, validator_name

# Proposed AOUSD schemas, which have no tokens because OpenUSD does not register them yet
DEFORMABLE_BODY_API = "PhysicsDeformableBodyAPI"
CURVES_DEFORMABLE_MATERIAL_API = "PhysicsCurvesDeformableMaterialAPI"


def has_api_schema(prim: Usd.Prim, schema: str) -> bool:
    """Whether the API schema is applied to the prim, even if it is not registered, in which case HasAPI does not find it."""
    return schema in prim.GetPrimTypeInfo().GetAppliedAPISchemas() or schema in prim.GetAppliedSchemas()


POINTS_DEFORMABLE_SIM_VALIDATOR = validator_name("PointsDeformableSimValidator")
POINTS_DEFORMABLE_BODY_ERROR = "PointsDeformableWithoutBody"
POINTS_DEFORMABLE_MASSES_SIZE_ERROR = "PointsDeformableMassesWrongSize"
POINTS_DEFORMABLE_MASSES_VALUE_ERROR = "PointsDeformableMassesNotPositive"


def _check_masses(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    masses_attr = PointsDeformableSimAPI(prim).GetMassesAttr()
    points_attr = UsdGeom.Points(prim).GetPointsAttr()
    times = [Usd.TimeCode.Default()] if time_range.include_default else []
    # Either array can change length at its own time samples
    times += [Usd.TimeCode(t) for t in Usd.Attribute.GetUnionedTimeSamplesInInterval([masses_attr, points_attr], time_range.interval)]
    findings: dict[str, Finding] = {}
    for time in times:
        masses = masses_attr.Get(time)
        # A blocked attribute resolves to None, which is unauthored
        if masses is None:
            continue
        when = "" if time.IsDefault() else f" at time {time.GetValue()}"
        subject = f"{Tokens.newtonMasses} on <{prim.GetPath()}>{when}"
        points = points_attr.Get(time)
        # Points that are only time sampled have no default value to compare with
        comparable = points is not None or not points_attr.HasAuthoredValue()
        count = 0 if points is None else len(points)
        if comparable and len(masses) != count and POINTS_DEFORMABLE_MASSES_SIZE_ERROR not in findings:
            message = f"{subject} has {len(masses)} elements, but must have one for each of the {count} {UsdGeom.Tokens.points}."
            findings[POINTS_DEFORMABLE_MASSES_SIZE_ERROR] = Finding(POINTS_DEFORMABLE_MASSES_SIZE_ERROR, masses_attr, message)
        # Written so that NaN, for which every comparison is false, is invalid
        invalid = next((index for index, mass in enumerate(masses) if not 0 < mass < math.inf), None)
        if invalid is not None and POINTS_DEFORMABLE_MASSES_VALUE_ERROR not in findings:
            message = f"{subject} is {masses[invalid]} at index {invalid}, but every mass must be positive and finite."
            findings[POINTS_DEFORMABLE_MASSES_VALUE_ERROR] = Finding(POINTS_DEFORMABLE_MASSES_VALUE_ERROR, masses_attr, message)
    return list(findings.values())


def check_points_deformable_sim(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    # The API schema applicability validator reports the schema on other types of prim
    if not prim.HasAPI(Tokens.NewtonPointsDeformableSimAPI) or not prim.IsA(UsdGeom.Points):
        return []
    findings = _check_masses(prim, time_range)
    if not has_api_schema(prim, DEFORMABLE_BODY_API) and not has_api_schema(prim.GetParent(), DEFORMABLE_BODY_API):
        findings.append(
            Finding(
                POINTS_DEFORMABLE_BODY_ERROR,
                prim,
                f"Prim <{prim.GetPath()}> has {Tokens.NewtonPointsDeformableSimAPI} applied, "
                f"but neither it nor its parent has {DEFORMABLE_BODY_API} applied to define the deformable body.",
            )
        )
    return findings


register_prim_validator("PointsDeformableSimValidator", native_prim_task(check_points_deformable_sim))


CURVES_DEFORMABLE_MATERIAL_VALIDATOR = validator_name("CurvesDeformableMaterialValidator")
CURVES_DEFORMABLE_MATERIAL_ERROR = "CurvesDeformableMaterialWithoutPhysicsAPI"


def check_curves_deformable_material(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonCurvesDeformableMaterialAPI) or has_api_schema(prim, CURVES_DEFORMABLE_MATERIAL_API):
        return []
    return [
        Finding(
            CURVES_DEFORMABLE_MATERIAL_ERROR,
            prim,
            f"Prim <{prim.GetPath()}> has {Tokens.NewtonCurvesDeformableMaterialAPI} applied without {CURVES_DEFORMABLE_MATERIAL_API}, "
            "which provides the thickness and stiffnesses that its damping corresponds to.",
        )
    ]


register_prim_validator("CurvesDeformableMaterialValidator", native_prim_task(check_curves_deformable_material))
