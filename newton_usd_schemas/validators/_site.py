# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

from pxr import Usd, UsdPhysics

from .._impl import Tokens
from ._registration import Finding, TimeRange, native_prim_task, register_prim_validator, validator_name

SITE_VALIDATOR = validator_name("SiteValidator")
SITE_COLLISION_ERROR = "SiteIsCollider"
SITE_MASS_ERROR = "SiteHasMass"


def check_site(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonSiteAPI):
        return []
    findings = []
    collision = UsdPhysics.CollisionAPI(prim)
    if collision and collision.GetCollisionEnabledAttr().Get():
        findings.append(
            Finding(
                SITE_COLLISION_ERROR,
                prim,
                f"Prim <{prim.GetPath()}> has {Tokens.NewtonSiteAPI} applied but is also a collider, "
                "which is not allowed because sites are non-colliding.",
            )
        )
    if prim.HasAPI(UsdPhysics.MassAPI):
        findings.append(
            Finding(
                SITE_MASS_ERROR,
                prim,
                f"Prim <{prim.GetPath()}> has {Tokens.NewtonSiteAPI} applied but also has mass properties, "
                "which is not allowed because sites are massless.",
            )
        )
    return findings


register_prim_validator("SiteValidator", native_prim_task(check_site))
