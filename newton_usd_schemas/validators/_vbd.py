# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math

from pxr import Gf, Usd

from ._registration import Finding, TimeRange, native_prim_task, register_prim_validator, validator_name

VBD_ROD_RELAXATION_VALIDATOR = validator_name("VbdRodRelaxationValidator")
TIME_SAMPLED_ROD_RELAXATION_ERROR = "TimeSampledRodRelaxationCoefficient"
INFINITE_ROD_RELAXATION_ERROR = "InfiniteRodRelaxationCoefficient"
VBD_ROD_RELAXATION_ATTRIBUTES = (
    "newton:vbd:rod:relaxationTime",
    "newton:vbd:rod:bendRelaxationRatio",
    "newton:vbd:rod:twistRelaxationRatio",
    "newton:vbd:rod:stretchRelaxationRatio",
)


def check_vbd_rod_relaxation(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI("NewtonVbdCurvesMaterialAPI"):
        return []
    findings = []
    for name in VBD_ROD_RELAXATION_ATTRIBUTES:
        attr = prim.GetAttribute(name)
        if attr.GetNumTimeSamples():
            findings.append(
                Finding(
                    TIME_SAMPLED_ROD_RELAXATION_ERROR,
                    attr,
                    f"{name} on <{prim.GetPath()}> has time samples, which Newton does not read. Author it at default time.",
                )
            )
        value = attr.Get()
        # OpenUSD validates the property type, and hard limits metadata checks negative and NaN components.
        if isinstance(value, Gf.Vec4f) and any(math.isinf(x) for x in value):
            findings.append(
                Finding(
                    INFINITE_ROD_RELAXATION_ERROR,
                    attr,
                    f"{name} on <{prim.GetPath()}> is {tuple(value)}, which has an infinite component. Every component must be finite.",
                )
            )
    return findings


register_prim_validator("VbdRodRelaxationValidator", native_prim_task(check_vbd_rod_relaxation))
