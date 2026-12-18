# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math

from pxr import Usd

from .._impl import MassAPI, Tokens
from ._registration import Finding, TimeRange, native_prim_task, register_prim_validator, validator_name

INERTIA_VALIDATOR = validator_name("InertiaValidator")
INERTIA_SIZE_ERROR = "InertiaWrongSize"
INERTIA_NOT_FINITE_ERROR = "InertiaNotFinite"
INERTIA_INVALID_MOMENTS_ERROR = "InertiaInvalidPrincipalMoments"

# Relative to the largest element, so that a rank deficient tensor, such as a thin rod, is not reported for rounding error
TOLERANCE = 1e-9


def principal_moments(inertia: list[float]) -> list[float]:
    """Return the eigenvalues, in ascending order, of the symmetric tensor `[Ixx, Iyy, Izz, Ixy, Ixz, Iyz]`."""
    scale = max(abs(x) for x in inertia)
    if scale == 0:
        return [0.0, 0.0, 0.0]
    ixx, iyy, izz, ixy, ixz, iyz = (x / scale for x in inertia)
    a = [[ixx, ixy, ixz], [ixy, iyy, iyz], [ixz, iyz, izz]]
    # Jacobi rotations, rather than the closed form, which loses half the digits near a repeated or zero eigenvalue
    for _ in range(50):
        p, q = max(((0, 1), (0, 2), (1, 2)), key=lambda i: abs(a[i[0]][i[1]]))
        if abs(a[p][q]) < 1e-18:
            break
        theta = (a[q][q] - a[p][p]) / (2 * a[p][q])
        t = math.copysign(1.0, theta) / (abs(theta) + math.hypot(theta, 1.0))
        c = 1 / math.hypot(t, 1.0)
        s = t * c
        for k in range(3):
            a[k][p], a[k][q] = c * a[k][p] - s * a[k][q], s * a[k][p] + c * a[k][q]
        for k in range(3):
            a[p][k], a[q][k] = c * a[p][k] - s * a[q][k], s * a[p][k] + c * a[q][k]
    return sorted(a[i][i] * scale for i in range(3))


def _format(moments: list[float], tolerance: float) -> str:
    """Format the moments to 6 significant digits, showing the rounding noise within the tolerance as 0."""
    return "[" + ", ".join(f"{0.0 if abs(m) <= tolerance else m:.6g}" for m in moments) + "]"


def _problem(inertia: list[float]) -> tuple[str, str] | None:
    """Return the error name and the description of what is wrong with the inertia, or None if it meets the requirements."""
    if not inertia:
        return None
    if len(inertia) != 6:
        return INERTIA_SIZE_ERROR, f"has {len(inertia)} elements, but must be empty or have exactly 6 as [Ixx, Iyy, Izz, Ixy, Ixz, Iyz]"
    # Checked before any comparison, since every comparison with NaN is false
    if not all(math.isfinite(x) for x in inertia):
        return INERTIA_NOT_FINITE_ERROR, f"has an element that is infinite or NaN: {inertia}"
    moments = principal_moments(inertia)
    tolerance = TOLERANCE * max(abs(x) for x in inertia)
    if moments[0] < -tolerance:
        return INERTIA_INVALID_MOMENTS_ERROR, f"has a negative principal moment, in {_format(moments, tolerance)}"
    if moments[0] + moments[1] < moments[2] - tolerance:
        return INERTIA_INVALID_MOMENTS_ERROR, f"has principal moments {_format(moments, tolerance)} that do not satisfy the triangle inequality"
    return None


def check_inertia(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonMassAPI):
        return []
    attr = MassAPI(prim).GetInertiaAttr()
    times = [Usd.TimeCode.Default()] if time_range.include_default else []
    times += [Usd.TimeCode(t) for t in attr.GetTimeSamplesInInterval(time_range.interval)]
    for time in times:
        value = attr.Get(time)
        # A blocked attribute resolves to None, which is unauthored
        problem = None if value is None else _problem(list(value))
        if problem:
            name, description = problem
            when = "" if time.IsDefault() else f" at time {time.GetValue()}"
            return [Finding(name, attr, f"{Tokens.newtonInertia} on <{prim.GetPath()}>{when} {description}.")]
    return []


register_prim_validator("InertiaValidator", native_prim_task(check_inertia))
