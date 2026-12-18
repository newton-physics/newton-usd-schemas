# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

from pxr import Usd, UsdGeom, UsdPhysics

from .._impl import CollisionPipelineAPI, SDFCollisionAPI, Tokens
from ._registration import (
    Finding,
    Fixer,
    TimeRange,
    UsdValidation,
    ValidationErrorLike,
    native_fixers,
    native_prim_task,
    register_prim_validator,
    validator_name,
)

SDF_MAX_RESOLUTION_VALIDATOR = validator_name("SdfMaxResolutionValidator")
SDF_MAX_RESOLUTION_ERROR = "SdfMaxResolutionNotDivisibleBy8"


def check_sdf_max_resolution(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonSDFCollisionAPI):
        return []
    attr = SDFCollisionAPI(prim).GetSdfMaxResolutionAttr()
    value = attr.Get()
    # A blocked value leaves the resolution to Newton's default
    if value is None or value % 8 == 0:
        return []
    return [
        Finding(SDF_MAX_RESOLUTION_ERROR, attr, f"{Tokens.newtonSdfMaxResolution} on <{prim.GetPath()}> is {value}, which is not divisible by 8.")
    ]


def round_sdf_max_resolution(value: int) -> int:
    """Round to the nearest multiple of 8, rounding ties up, with a minimum of 8."""
    return max(8, (value + 4) // 8 * 8)


def _has_property_site(error: ValidationErrorLike, edit_target: Usd.EditTarget, time_code: Usd.TimeCode) -> bool:
    return bool(error.GetSites()[0].GetProperty())


def _fix_sdf_max_resolution(error: ValidationErrorLike, edit_target: Usd.EditTarget, time_code: Usd.TimeCode) -> bool:
    attr = error.GetSites()[0].GetProperty()
    with Usd.EditContext(attr.GetStage(), edit_target):
        return attr.Set(round_sdf_max_resolution(attr.Get()))


SDF_MAX_RESOLUTION_FIXERS = [
    Fixer(
        "RoundSdfMaxResolution",
        f"Round {Tokens.newtonSdfMaxResolution} to the nearest multiple of 8.",
        _fix_sdf_max_resolution,
        _has_property_site,
        SDF_MAX_RESOLUTION_ERROR,
    )
]

register_prim_validator("SdfMaxResolutionValidator", native_prim_task(check_sdf_max_resolution), native_fixers(SDF_MAX_RESOLUTION_FIXERS))


SDF_COLLISION_VALIDATOR = validator_name("SdfCollisionValidator")
SDF_NEWTON_MESH_API_ERROR = "SdfHasNewtonMeshAPI"
SDF_MESH_APPROXIMATION_ERROR = "SdfHasMeshApproximation"


def check_sdf_collision(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonSDFCollisionAPI):
        return []
    findings = []
    if prim.HasAPI(Tokens.NewtonMeshCollisionAPI):
        findings.append(
            Finding(
                SDF_NEWTON_MESH_API_ERROR,
                prim,
                f"Prim <{prim.GetPath()}> has {Tokens.NewtonSDFCollisionAPI} applied together with {Tokens.NewtonMeshCollisionAPI}. "
                "They are independent collision representations and the SDF configuration takes precedence.",
            )
        )
    # Newton reads physics:approximation only for mesh shapes, so it is ignored on other Gprims
    approx = UsdPhysics.MeshCollisionAPI(prim).GetApproximationAttr()
    if approx and prim.IsA(UsdGeom.Mesh):
        value = approx.Get()
        if value is not None and value != UsdPhysics.Tokens.none:
            findings.append(
                Finding(
                    SDF_MESH_APPROXIMATION_ERROR,
                    approx,
                    f'{approx.GetName()} on <{prim.GetPath()}> is "{value}", which is ignored with {Tokens.NewtonSDFCollisionAPI} '
                    "because the SDF is built from the Gprim surface.",
                    UsdValidation.ValidationErrorType.Warn,
                )
            )
    return findings


register_prim_validator("SdfCollisionValidator", native_prim_task(check_sdf_collision))


COLLISION_PIPELINE_VALIDATOR = validator_name("CollisionPipelineValidator")
COLLISION_PIPELINE_CONTACT_REPORT_ERROR = "CollisionPipelineContactReportWithoutMatching"


def check_collision_pipeline(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonCollisionPipelineAPI):
        return []
    api = CollisionPipelineAPI(prim)
    report = api.GetCollisionContactReportAttr()
    # A blocked contact matching mode leaves it at Newton's default, which is "disabled"
    matching = api.GetCollisionContactMatchingAttr().Get() or Tokens.disabled
    if not report.Get() or matching != Tokens.disabled:
        return []
    return [
        Finding(
            COLLISION_PIPELINE_CONTACT_REPORT_ERROR,
            report,
            f"{Tokens.newtonCollisionContactReport} on <{prim.GetPath()}> is true, "
            f'but {Tokens.newtonCollisionContactMatching} is "{Tokens.disabled}". '
            f'Contact reports require {Tokens.newtonCollisionContactMatching} to be "{Tokens.latest}" or "{Tokens.sticky}".',
        )
    ]


register_prim_validator("CollisionPipelineValidator", native_prim_task(check_collision_pipeline))
