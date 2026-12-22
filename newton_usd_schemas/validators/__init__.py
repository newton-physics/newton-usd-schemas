# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

"""`UsdValidation` validators for the Newton USD schemas.

Importing this module registers the validators plugin, and its validators, with the `UsdValidation.ValidationRegistry`.
Importing `newton_usd_schemas` alone only registers the schemas. Python validators require OpenUSD 26.05 or newer;
with older OpenUSD versions, nothing is registered.
"""

from ._applicability import API_SCHEMA_APPLICABILITY_VALIDATOR
from ._collision import COLLISION_PIPELINE_VALIDATOR, SDF_COLLISION_VALIDATOR, SDF_MAX_RESOLUTION_VALIDATOR
from ._deformable import CURVES_DEFORMABLE_MATERIAL_VALIDATOR, POINTS_DEFORMABLE_SIM_VALIDATOR
from ._inertia import INERTIA_VALIDATOR
from ._joints import MIMIC_JOINT_VALIDATOR
from ._kamino import KAMINO_SCC_SOLVER_VALIDATOR
from ._limits import ATTRIBUTE_HARD_LIMITS_VALIDATOR
from ._migration import RENAMED_API_SCHEMAS_VALIDATOR, RENAMED_ATTRIBUTES_VALIDATOR
from ._registration import PLUGIN_NAME
from ._site import SITE_VALIDATOR
from ._tokens import ATTRIBUTE_ALLOWED_TOKENS_VALIDATOR

__all__ = [
    "API_SCHEMA_APPLICABILITY_VALIDATOR",
    "ATTRIBUTE_ALLOWED_TOKENS_VALIDATOR",
    "ATTRIBUTE_HARD_LIMITS_VALIDATOR",
    "COLLISION_PIPELINE_VALIDATOR",
    "CURVES_DEFORMABLE_MATERIAL_VALIDATOR",
    "INERTIA_VALIDATOR",
    "KAMINO_SCC_SOLVER_VALIDATOR",
    "MIMIC_JOINT_VALIDATOR",
    "PLUGIN_NAME",
    "POINTS_DEFORMABLE_SIM_VALIDATOR",
    "RENAMED_API_SCHEMAS_VALIDATOR",
    "RENAMED_ATTRIBUTES_VALIDATOR",
    "SDF_COLLISION_VALIDATOR",
    "SDF_MAX_RESOLUTION_VALIDATOR",
    "SITE_VALIDATOR",
]
