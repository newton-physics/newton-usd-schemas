# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math

from pxr import Usd, UsdGeom, UsdPhysics, UsdShade

from .._impl import MPMMaterialAPI, Tokens
from ._registration import Finding, TimeRange, native_prim_task, register_prim_validator, validator_name

# Proposed for UsdPhysics, but not defined by OpenUSD yet, so there are no tokens for them
VOLUME_DEFORMABLE_MATERIAL_API = "PhysicsVolumeDeformableMaterialAPI"
PHYSICS_YOUNGS_MODULUS = "physics:youngsModulus"
DEFORMABLE_BODY_API = "PhysicsDeformableBodyAPI"
PHYSICS_BODY_ENABLED = "physics:bodyEnabled"


def _has_api(prim: Usd.Prim, name: str) -> bool:
    # HasAPI is false for a schema that is not registered, so also look for its authored name
    return prim.HasAPI(name) or name in prim.GetPrimTypeInfo().GetAppliedAPISchemas()


def _is_number(value) -> bool:
    # USD does not enforce the type of an attribute that no registered schema defines
    return isinstance(value, (int, float))


MPM_MATERIAL_VALIDATOR = validator_name("MpmMaterialValidator")
MPM_ELASTIC_DAMPING_ERROR = "MpmElasticDampingWithoutYoungsModulus"


def check_mpm_material(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonMPMMaterialAPI):
        return []
    api = MPMMaterialAPI(prim)
    damping_attr = api.GetMpmElasticDampingAttr()
    # In the order that Newton prefers them
    modulus_attrs = [api.GetMpmYoungsModulusAttr()]
    if _has_api(prim, VOLUME_DEFORMABLE_MATERIAL_API):
        modulus_attrs.append(prim.GetAttribute(PHYSICS_YOUNGS_MODULUS))
    modulus_attrs = [attr for attr in modulus_attrs if attr and attr.HasAuthoredValue()]

    samples = {t for attr in (damping_attr, *modulus_attrs) for t in attr.GetTimeSamplesInInterval(time_range.interval)}
    times = [Usd.TimeCode.Default()] if time_range.include_default else []
    times += [Usd.TimeCode(t) for t in sorted(samples)]
    for time in times:
        # A blocked damping resolves to None, which is unauthored
        damping = damping_attr.Get(time)
        if not _is_number(damping) or damping == 0:
            continue
        for modulus_attr in modulus_attrs:
            modulus = modulus_attr.Get(time)
            # Both select the next modulus, and finally the engine's default, which is positive
            if modulus is None or (_is_number(modulus) and modulus == -math.inf):
                continue
            if _is_number(modulus) and math.isfinite(modulus) and modulus > 0:
                break
            authored = f"{modulus:g}" if _is_number(modulus) else repr(modulus)
            when = "" if time.IsDefault() else f" at time {time.GetValue()}"
            return [
                Finding(
                    MPM_ELASTIC_DAMPING_ERROR,
                    damping_attr,
                    f"{Tokens.newtonMpmElasticDamping} on <{prim.GetPath()}> is {damping:g}{when}, but {modulus_attr.GetName()} is {authored}. "
                    "Non-zero elastic damping requires a finite positive Young's modulus.",
                )
            ]
    return []


register_prim_validator("MpmMaterialValidator", native_prim_task(check_mpm_material))


MPM_MATERIAL_BINDING_VALIDATOR = validator_name("MpmMaterialBindingValidator")
MPM_BOUND_MATERIAL_ERROR = "MpmBoundMaterialMissingAPI"

PHYSICS_PURPOSE = "physics"
PHYSICS_BINDING = f"{UsdShade.Tokens.materialBinding}:{PHYSICS_PURPOSE}"
PHYSICS_COLLECTION_BINDING_PREFIX = f"{UsdShade.Tokens.materialBindingCollection}:{PHYSICS_PURPOSE}:"


def _is_body_disabled(points: Usd.Prim) -> bool:
    """Whether the deformable body that governs the points, on their prim or else its direct parent, is disabled."""
    for prim in (points, points.GetParent()):
        if _has_api(prim, DEFORMABLE_BODY_API):
            attr = prim.GetAttribute(PHYSICS_BODY_ENABLED)
            enabled = attr.Get() if attr else None
            # Enabled when unauthored or blocked
            return enabled is not None and not enabled
    return False


def _physics_bindings(points: Usd.Prim) -> list[tuple[Usd.Prim, UsdShade.Material, Usd.Relationship]]:
    """Return each physics material bound to the points or to a subset of them, with the prim and relationship that bind it."""
    api = UsdShade.MaterialBindingAPI(points)
    bindings = []
    material, rel = api.ComputeBoundMaterial(PHYSICS_PURPOSE)
    # ComputeBoundMaterial falls back to an all-purpose binding, which Newton does not read as a physics material
    if material and rel and (rel.GetName() == PHYSICS_BINDING or rel.GetName().startswith(PHYSICS_COLLECTION_BINDING_PREFIX)):
        bindings.append((points, material, rel))
    for subset in api.GetMaterialBindSubsets():
        if subset.GetElementTypeAttr().Get() != UsdGeom.Tokens.point:
            continue
        # Only a direct binding of a subset overrides the material of the points
        binding = UsdShade.MaterialBindingAPI(subset).GetDirectBinding(PHYSICS_PURPOSE)
        if binding.GetMaterial():
            bindings.append((subset.GetPrim(), binding.GetMaterial(), binding.GetBindingRel()))
    return bindings


def check_mpm_material_binding(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonPointsDeformableSimAPI) or not prim.IsA(UsdGeom.Points):
        return []
    # The materials of a disabled body have no effect, as it is not simulated
    if _is_body_disabled(prim):
        return []
    findings = []
    for bound_prim, material, rel in _physics_bindings(prim):
        material_prim = material.GetPrim()
        # NewtonMPMMaterialAPI has PhysicsMaterialAPI built in
        if material_prim.HasAPI(UsdPhysics.MaterialAPI) or _has_api(material_prim, VOLUME_DEFORMABLE_MATERIAL_API):
            continue
        findings.append(
            Finding(
                MPM_BOUND_MATERIAL_ERROR,
                rel,
                f"{rel.GetName()} binds <{material.GetPath()}> to <{bound_prim.GetPath()}>, but the material has none of "
                f"{Tokens.NewtonMPMMaterialAPI}, {UsdPhysics.Tokens.PhysicsMaterialAPI} or {VOLUME_DEFORMABLE_MATERIAL_API} applied.",
            )
        )
    return findings


register_prim_validator("MpmMaterialBindingValidator", native_prim_task(check_mpm_material_binding))
