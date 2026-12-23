# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

"""`usd-validate` rules for the Newton validators.

This module is never imported by `newton_usd_schemas` or `newton_usd_schemas.validators`, and is not part of their
public API. It is only imported by `usd-validate` itself, through the `usd_validate` entry point group declared in
pyproject.toml, so the rules are only active when the `newton-usd-schemas[validation]` extra is installed.
"""

# Not guarded: usd-validate is always installed when its entry point imports this module
from usd_validate import BaseRuleChecker, UsdValidatorAdapter, register_rule, unregister_rule

from ._collision import (
    COLLISION_PIPELINE_VALIDATOR,
    SDF_COLLISION_VALIDATOR,
    SDF_MAX_RESOLUTION_FIXERS,
    SDF_MAX_RESOLUTION_VALIDATOR,
    check_collision_pipeline,
    check_sdf_collision,
    check_sdf_max_resolution,
)
from ._inertia import INERTIA_VALIDATOR, check_inertia
from ._joints import MIMIC_JOINT_VALIDATOR, check_mimic_joint
from ._kamino import KAMINO_SCC_SOLVER_VALIDATOR, check_kamino_scc_solver
from ._migration import (
    RENAMED_API_SCHEMA_FIXERS,
    RENAMED_API_SCHEMAS_VALIDATOR,
    RENAMED_ATTRIBUTE_FIXERS,
    RENAMED_ATTRIBUTES_VALIDATOR,
    check_renamed_api_schemas,
    check_renamed_attributes,
)
from ._mpm import MPM_MATERIAL_BINDING_VALIDATOR, MPM_MATERIAL_VALIDATOR, check_mpm_material, check_mpm_material_binding
from ._registration import native_prim_task
from ._site import SITE_VALIDATOR, check_site

__all__ = [
    "CollisionPipelineChecker",
    "InertiaChecker",
    "KaminoSccSolverChecker",
    "MimicJointChecker",
    "MpmMaterialBindingChecker",
    "MpmMaterialChecker",
    "Plugin",
    "RenamedAPISchemasChecker",
    "RenamedAttributesChecker",
    "SdfCollisionChecker",
    "SdfMaxResolutionChecker",
    "SiteChecker",
]


class SdfMaxResolutionChecker(UsdValidatorAdapter):
    """`newton:sdfMaxResolution` must be divisible by 8."""

    task = staticmethod(native_prim_task(check_sdf_max_resolution))
    fixers = SDF_MAX_RESOLUTION_FIXERS

    @classmethod
    def validator_name(cls) -> str:
        return SDF_MAX_RESOLUTION_VALIDATOR


class SdfCollisionChecker(UsdValidatorAdapter):
    """With `NewtonSDFCollisionAPI`, `NewtonMeshCollisionAPI` must not be applied, and `physics:approximation` on a `Mesh` should be `none`."""

    task = staticmethod(native_prim_task(check_sdf_collision))

    @classmethod
    def validator_name(cls) -> str:
        return SDF_COLLISION_VALIDATOR


class CollisionPipelineChecker(UsdValidatorAdapter):
    """With `NewtonCollisionPipelineAPI`, contact reports require contact matching."""

    task = staticmethod(native_prim_task(check_collision_pipeline))

    @classmethod
    def validator_name(cls) -> str:
        return COLLISION_PIPELINE_VALIDATOR


class MimicJointChecker(UsdValidatorAdapter):
    """`newton:mimicJoint` must target exactly one other joint of the same type."""

    task = staticmethod(native_prim_task(check_mimic_joint))

    @classmethod
    def validator_name(cls) -> str:
        return MIMIC_JOINT_VALIDATOR


class InertiaChecker(UsdValidatorAdapter):
    """`newton:inertia` must be empty, or a finite inertia tensor with principal moments that satisfy the triangle inequality."""

    task = staticmethod(native_prim_task(check_inertia))

    @classmethod
    def validator_name(cls) -> str:
        return INERTIA_VALIDATOR


class KaminoSccSolverChecker(UsdValidatorAdapter):
    """With `NewtonKaminoSccSceneAPI`, `newton:kamino:dynamicsSolver` must resolve to `scc`, unless a default is authored."""

    task = staticmethod(native_prim_task(check_kamino_scc_solver))

    @classmethod
    def validator_name(cls) -> str:
        return KAMINO_SCC_SOLVER_VALIDATOR


class MpmMaterialChecker(UsdValidatorAdapter):
    """A non-zero `newton:mpm:elasticDamping` requires a finite positive Young's modulus."""

    task = staticmethod(native_prim_task(check_mpm_material))

    @classmethod
    def validator_name(cls) -> str:
        return MPM_MATERIAL_VALIDATOR


class MpmMaterialBindingChecker(UsdValidatorAdapter):
    """A physics material bound to `Points` with `NewtonPointsDeformableSimAPI` must have a supported material API applied."""

    task = staticmethod(native_prim_task(check_mpm_material_binding))

    @classmethod
    def validator_name(cls) -> str:
        return MPM_MATERIAL_BINDING_VALIDATOR


class SiteChecker(UsdValidatorAdapter):
    """A prim with `NewtonSiteAPI` must not be an enabled collider or have mass properties."""

    task = staticmethod(native_prim_task(check_site))

    @classmethod
    def validator_name(cls) -> str:
        return SITE_VALIDATOR


class RenamedAttributesChecker(UsdValidatorAdapter):
    """Renamed attributes should be authored with their new names."""

    task = staticmethod(native_prim_task(check_renamed_attributes))
    fixers = RENAMED_ATTRIBUTE_FIXERS

    @classmethod
    def validator_name(cls) -> str:
        return RENAMED_ATTRIBUTES_VALIDATOR


class RenamedAPISchemasChecker(UsdValidatorAdapter):
    """Renamed API schemas should be applied with their new names."""

    task = staticmethod(native_prim_task(check_renamed_api_schemas))
    fixers = RENAMED_API_SCHEMA_FIXERS

    @classmethod
    def validator_name(cls) -> str:
        return RENAMED_API_SCHEMAS_VALIDATOR


class Plugin:
    """Registers the Newton rules with `usd-validate`."""

    rules: tuple[tuple[str, type[BaseRuleChecker]], ...] = (
        ("NewtonCollision", SdfMaxResolutionChecker),
        ("NewtonCollision", SdfCollisionChecker),
        ("NewtonCollision", CollisionPipelineChecker),
        ("NewtonJoints", MimicJointChecker),
        ("NewtonKamino", KaminoSccSolverChecker),
        ("NewtonMass", InertiaChecker),
        ("NewtonMPM", MpmMaterialChecker),
        ("NewtonMPM", MpmMaterialBindingChecker),
        ("NewtonSite", SiteChecker),
        ("NewtonMigration", RenamedAttributesChecker),
        ("NewtonMigration", RenamedAPISchemasChecker),
    )

    def on_startup(self) -> None:
        for category, rule in self.rules:
            register_rule(category)(rule)

    def on_shutdown(self) -> None:
        for _, rule in self.rules:
            unregister_rule(rule)
