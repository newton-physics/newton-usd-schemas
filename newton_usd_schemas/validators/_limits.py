# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
from typing import Any

from pxr import Gf, Sdf, Usd

from ._registration import SUPPORTS_PYTHON_VALIDATORS, Finding, TimeRange, UsdValidation, native_prim_task, register_prim_validator, validator_name

ATTRIBUTE_HARD_LIMITS_VALIDATOR = validator_name("AttributeHardLimitsValidator")

# OpenUSD's own hard limits validator, proposed in PixarAnimationStudios/OpenUSD#4317. Once the minimum supported OpenUSD
# release includes it, deprecate this validator, and later remove it along with its plugInfo.json entry.
OPENUSD_HARD_LIMITS_VALIDATOR = "usdValidation:AttributeHardLimits"

_VECTOR_TYPES = (
    Gf.Vec2i,
    Gf.Vec3i,
    Gf.Vec4i,
    Gf.Vec2h,
    Gf.Vec3h,
    Gf.Vec4h,
    Gf.Vec2f,
    Gf.Vec3f,
    Gf.Vec4f,
    Gf.Vec2d,
    Gf.Vec3d,
    Gf.Vec4d,
)


def _is_scalar(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float))


def _components(value: Any) -> tuple | None:
    if _is_scalar(value):
        return (value,)
    if isinstance(value, _VECTOR_TYPES):
        return tuple(value)
    return None


def _is_same_value(lhs: Any, rhs: Any) -> bool:
    if type(lhs) is not type(rhs):
        return False
    return all(a == b or (math.isnan(a) and math.isnan(b)) for a, b in zip(_components(lhs), _components(rhs)))


def hard_limits(attr: Usd.Attribute) -> tuple[Any, Any]:
    """Return the minimum and maximum hard limits of the attribute, either of which may be None."""
    if hasattr(attr, "GetHardLimits"):
        limits = attr.GetHardLimits()
        return limits.GetMinimum(), limits.GetMaximum()
    # Before OpenUSD 25.11, limits is not a registered metadata field, so it is read as an unregistered value
    limits = attr.GetMetadata("limits")
    if isinstance(limits, Sdf.UnregisteredValue):
        limits = limits.value
    hard = (limits or {}).get("hard") or {}
    return hard.get("minimum"), hard.get("maximum")


def check_attribute_hard_limits(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    findings = []
    definition = prim.GetPrimDefinition()
    for attr in prim.GetAuthoredAttributes():
        minimum, maximum = hard_limits(attr)
        if minimum is None and maximum is None:
            continue
        # A fallback outside the hard limits is a sentinel, such as -inf meaning "use the engine default"
        fallback = definition.GetAttributeFallbackValue(attr.GetName())
        times = [Usd.TimeCode.Default()] if time_range.include_default else []
        times += [Usd.TimeCode(t) for t in attr.GetTimeSamplesInInterval(time_range.interval)]
        for time in times:
            value = attr.Get(time)
            components = _components(value)
            if components is None or _is_same_value(value, fallback):
                continue
            lows = (None,) * len(components) if minimum is None else _components(minimum)
            highs = (None,) * len(components) if maximum is None else _components(maximum)
            if lows is None or highs is None or len(lows) != len(components) or len(highs) != len(components):
                continue
            if any(math.isnan(x) or (lo is not None and x < lo) or (hi is not None and x > hi) for x, lo, hi in zip(components, lows, highs)):
                when = "" if time.IsDefault() else f" at time {time.GetValue()}"
                low = -math.inf if minimum is None else minimum
                high = math.inf if maximum is None else maximum
                findings.append(
                    Finding(
                        "AttributeOutsideHardLimits",
                        attr,
                        f"{attr.GetName()} on <{prim.GetPath()}> is {value}{when}, which is outside its hard limits [{low}, {high}].",
                    )
                )
                break
    return findings


def _task():
    if not SUPPORTS_PYTHON_VALIDATORS:
        return None
    registry = UsdValidation.ValidationRegistry()
    if not registry.GetValidatorMetadata(OPENUSD_HARD_LIMITS_VALIDATOR):
        return native_prim_task(check_attribute_hard_limits)
    # Defer to OpenUSD's validator where it exists, so that selecting this validator by keyword keeps working
    openusd_validator = registry.GetOrLoadValidatorByName(OPENUSD_HARD_LIMITS_VALIDATOR)
    return lambda prim, time_range: openusd_validator.Validate(prim, time_range)


register_prim_validator("AttributeHardLimitsValidator", _task())
