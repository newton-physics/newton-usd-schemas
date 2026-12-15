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
    COLLISION_PIPELINE_FIXERS,
    COLLISION_PIPELINE_VALIDATOR,
    SDF_MAX_RESOLUTION_FIXERS,
    SDF_MAX_RESOLUTION_VALIDATOR,
    check_collision_pipeline,
    check_sdf_max_resolution,
)
from ._curves import CURVES_MATERIAL_VALIDATOR, check_curves_material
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
from ._registration import native_prim_task

__all__ = [
    "CollisionPipelineChecker",
    "CurvesMaterialChecker",
    "InertiaChecker",
    "KaminoSccSolverChecker",
    "MimicJointChecker",
    "Plugin",
    "RenamedAPISchemasChecker",
    "RenamedAttributesChecker",
    "SdfMaxResolutionChecker",
]


class SdfMaxResolutionChecker(UsdValidatorAdapter):
    """`newton:sdfMaxResolution` must be divisible by 8."""

    task = staticmethod(native_prim_task(check_sdf_max_resolution))
    fixers = SDF_MAX_RESOLUTION_FIXERS

    @classmethod
    def validator_name(cls) -> str:
        return SDF_MAX_RESOLUTION_VALIDATOR


class CollisionPipelineChecker(UsdValidatorAdapter):
    """`NewtonCollisionPipelineAPI` capacities must not be 0, and contact reports require contact matching."""

    task = staticmethod(native_prim_task(check_collision_pipeline))
    fixers = COLLISION_PIPELINE_FIXERS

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


class CurvesMaterialChecker(UsdValidatorAdapter):
    """Validate `NewtonCurvesDeformableMaterialAPI` coefficients and damping defaults.

    Authored relaxation or Dahl coefficients and damping defaults other than -inf require `PhysicsCurvesDeformableMaterialAPI`.
    Damping overrides must be within the finite nonnegative float32 range. Relaxation and Dahl coefficients must be finite,
    nonnegative defaults of their declared type, with at most one positive stiffness input per mode and branch (ratio or absolute).
    Values outside their hard limits are left to the hard limits rule.
    """

    task = staticmethod(native_prim_task(check_curves_material))

    @classmethod
    def validator_name(cls) -> str:
        return CURVES_MATERIAL_VALIDATOR


class Plugin:
    """Registers the Newton rules with `usd-validate`."""

    rules: tuple[tuple[str, type[BaseRuleChecker]], ...] = (
        ("NewtonCollision", SdfMaxResolutionChecker),
        ("NewtonCollision", CollisionPipelineChecker),
        ("NewtonCurves", CurvesMaterialChecker),
        ("NewtonJoints", MimicJointChecker),
        ("NewtonKamino", KaminoSccSolverChecker),
        ("NewtonMass", InertiaChecker),
        ("NewtonMigration", RenamedAttributesChecker),
        ("NewtonMigration", RenamedAPISchemasChecker),
    )

    def on_startup(self) -> None:
        for category, rule in self.rules:
            register_rule(category)(rule)

    def on_shutdown(self) -> None:
        for _, rule in self.rules:
            unregister_rule(rule)
