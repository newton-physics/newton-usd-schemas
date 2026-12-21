# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

from pxr import Usd

from .._impl import MPMSceneAPI, Tokens
from ._registration import Finding, TimeRange, native_prim_task, register_prim_validator, validator_name

MPM_SCENE_VALIDATOR = validator_name("MpmSceneValidator")
MPM_RHEOLOGY_SOLVERS_EMPTY_ERROR = "MpmRheologySolversEmpty"


def check_mpm_scene(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonMPMSceneAPI):
        return []
    attr = MPMSceneAPI(prim).GetMpmRheologySolversAttr()
    solvers = attr.Get()
    # A blocked value leaves the solvers to Newton's default
    if solvers is None or len(solvers) > 0:
        return []
    return [
        Finding(
            MPM_RHEOLOGY_SOLVERS_EMPTY_ERROR,
            attr,
            f"{Tokens.newtonMpmRheologySolvers} on <{prim.GetPath()}> is empty, but at least one solver must be provided.",
        )
    ]


register_prim_validator("MpmSceneValidator", native_prim_task(check_mpm_scene))
