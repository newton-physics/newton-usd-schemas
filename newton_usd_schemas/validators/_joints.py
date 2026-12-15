# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import threading
import weakref
from collections import defaultdict
from collections.abc import Mapping
from types import MappingProxyType

from pxr import Sdf, Tf, Usd, UsdPhysics

from .._impl import ArticulationRootAPI, MimicAPI, Tokens
from ._registration import Finding, TimeRange, UsdValidation, native_prim_task, register_prim_validator, validator_name

MIMIC_JOINT_VALIDATOR = validator_name("MimicJointValidator")

# OpenUSD 26.05 renamed LoadUsdPhysicsFromRange, and deprecated the old name
_load_physics = getattr(UsdPhysics, "UsdPhysicsLoadStageFromPrimRange", None) or UsdPhysics.LoadUsdPhysicsFromRange
_SINGLE_DOF_JOINT_TYPES = (UsdPhysics.ObjectType.RevoluteJoint, UsdPhysics.ObjectType.PrismaticJoint)


def _adds_mobility(prim: Usd.Prim) -> bool:
    return prim.HasAPI(Tokens.NewtonArticulationRootAPI) and bool(ArticulationRootAPI(prim).GetJointsAddMobilityAttr().Get())


# The stacked joints of each stage, with the listener that forgets them when the stage changes. Validators check each
# prim separately, so parsing the stage for each would make validation quadratic. The stage is a weak key, so the cache
# does not keep it alive, and the listener is revoked on the first change, so it does not observe later edits.
_stacked_joints_cache = weakref.WeakKeyDictionary()
# UsdValidation runs validators on several threads, which would each parse the stage before the first stores its result
_stacked_joints_lock = threading.Lock()


def stacked_joints(stage: Usd.Stage) -> Mapping[Sdf.Path, Sdf.Path]:
    """Return the stacked joints of the stage, each with the path of its articulation.

    A stacked joint is an enabled single-DOF joint that connects the same pair of bodies as another, in an articulation
    whose `newton:jointsAddMobility` is true. The articulation of a joint is the one the `UsdPhysics` parser attributes
    it to, unless the joint is excluded from it, as a constraint that closes a loop rather than adding mobility.

    The result is computed once for each stage, until the stage changes.
    """
    cached = _stacked_joints_cache.get(stage)
    if cached is None:
        with _stacked_joints_lock:
            cached = _stacked_joints_cache.get(stage)
            if cached is None:
                listener = Tf.Notice.Register(Usd.Notice.ObjectsChanged, _forget_stacked_joints, stage)
                cached = _stacked_joints_cache[stage] = (MappingProxyType(_find_stacked_joints(stage)), listener)
    return cached[0]


def _forget_stacked_joints(notice: Usd.Notice.ObjectsChanged, stage: Usd.Stage) -> None:
    cached = _stacked_joints_cache.pop(stage, None)
    if cached is not None:
        cached[1].Revoke()


def _find_stacked_joints(stage: Usd.Stage) -> dict[Sdf.Path, Sdf.Path]:
    # Parsing the stage is much slower than finding that no articulation adds mobility, as in most content
    if not any(_adds_mobility(prim) for prim in stage.Traverse(Usd.TraverseInstanceProxies())):
        return {}
    parsed = _load_physics(stage, [Sdf.Path.absoluteRootPath])
    joints = {
        path: desc
        for joint_type in _SINGLE_DOF_JOINT_TYPES
        for path, desc in zip(*parsed.get(joint_type, ([], [])), strict=True)
        if desc.jointEnabled and not desc.excludeFromArticulation
    }
    stacked = {}
    for path, articulation in zip(*parsed.get(UsdPhysics.ObjectType.Articulation, ([], [])), strict=True):
        if not _adds_mobility(stage.GetPrimAtPath(path)):
            continue
        by_bodies = defaultdict(list)
        for joint in articulation.articulatedJoints:
            if joint in joints:
                by_bodies[frozenset((joints[joint].body0, joints[joint].body1))].append(joint)
        stacked.update((joint, path) for group in by_bodies.values() if len(group) > 1 for joint in group)
    return stacked


def _is_mimic_disabled(prim: Usd.Prim) -> bool:
    """Whether newton:mimicEnabled is false at the default time and at every time sample.

    A blocked value counts as enabled, since Newton reads it as the fallback value.
    """
    attr = MimicAPI(prim).GetMimicEnabledAttr()
    samples = attr.GetTimeSamples()
    values = [attr.Get(time) for time in samples]
    if not samples or attr.GetResolveInfo(Usd.TimeCode.Default()).GetSource() == Usd.ResolveInfoSourceDefault:
        values.append(attr.Get(Usd.TimeCode.Default()))
    return not any(True if value is None else value for value in values)


# Not time dependent: the relationship is not time sampled, and whether a mimic is ever enabled depends on the whole
# timeline, so the check reads every time sample regardless of the time range. Marking it time dependent would repeat
# its findings for each time code being validated.
def check_mimic_joint(prim: Usd.Prim, time_range: TimeRange) -> list[Finding]:
    if not prim.HasAPI(Tokens.NewtonMimicAPI) or _is_mimic_disabled(prim):
        return []
    findings = []
    # Classified by prim type, as Newton does, so a generic joint locked to a single axis is still reported
    single_dof = prim.IsA(UsdPhysics.RevoluteJoint) or prim.IsA(UsdPhysics.PrismaticJoint)
    if not single_dof:
        message = (
            f"{Tokens.NewtonMimicAPI} on <{prim.GetPath()}> is applied to a {prim.GetTypeName()}, which is not a single-DOF joint. "
            f"Its behavior is undefined, so it should only be applied to a {Usd.SchemaRegistry.GetSchemaTypeName(UsdPhysics.RevoluteJoint)} "
            f"or {Usd.SchemaRegistry.GetSchemaTypeName(UsdPhysics.PrismaticJoint)}."
        )
        findings.append(Finding("MimicJointNotSingleDOF", prim, message, UsdValidation.ValidationErrorType.Warn))
    findings += _check_leader(prim)
    if single_dof:
        findings += _check_stacked(prim)
    return findings


def _check_leader(prim: Usd.Prim) -> list[Finding]:
    rel = MimicAPI(prim).GetMimicJointRel()
    targets = rel.GetForwardedTargets()
    if len(targets) != 1:
        return [
            Finding(
                "MimicJointTargetCount", rel, f"{Tokens.newtonMimicJoint} on <{prim.GetPath()}> has {len(targets)} targets, but must have exactly 1."
            )
        ]

    leader = prim.GetStage().GetPrimAtPath(targets[0])
    if targets[0] == prim.GetPath() or not leader or not leader.IsA(UsdPhysics.Joint):
        return [
            Finding(
                "MimicJointInvalidTarget",
                rel,
                f"{Tokens.newtonMimicJoint} on <{prim.GetPath()}> targets <{targets[0]}>, "
                f"which is not another {Usd.SchemaRegistry.GetSchemaTypeName(UsdPhysics.Joint)}.",
            )
        ]

    if leader.GetTypeName() != prim.GetTypeName():
        return [
            Finding(
                "MimicJointTypeMismatch",
                rel,
                f"{Tokens.newtonMimicJoint} on <{prim.GetPath()}> targets a {leader.GetTypeName()} <{leader.GetPath()}>, "
                f"but the follower is a {prim.GetTypeName()}. The leader and follower must be the same joint type.",
            )
        ]

    return []


_MERGED_STACKED_JOINTS = (
    "Engines that do not support stacked joints may merge them into a compound joint, and then cannot honor a mimic of one of them."
)


def _check_stacked(prim: Usd.Prim) -> list[Finding]:
    stacked = stacked_joints(prim.GetStage())
    findings = []
    if prim.GetPath() in stacked:
        message = (
            f"{Tokens.NewtonMimicAPI} on <{prim.GetPath()}> is applied to a stacked joint, which connects the same pair of bodies "
            f"as another single-DOF joint of <{stacked[prim.GetPath()]}>, whose {Tokens.newtonJointsAddMobility} is true. "
            f"{_MERGED_STACKED_JOINTS}"
        )
        findings.append(Finding("MimicJointStackedFollower", prim, message, UsdValidation.ValidationErrorType.Warn))
    rel = MimicAPI(prim).GetMimicJointRel()
    targets = rel.GetForwardedTargets()
    if len(targets) == 1 and targets[0] != prim.GetPath() and targets[0] in stacked:
        message = (
            f"{Tokens.newtonMimicJoint} on <{prim.GetPath()}> targets <{targets[0]}>, a stacked joint, which connects the same "
            f"pair of bodies as another single-DOF joint of <{stacked[targets[0]]}>, whose {Tokens.newtonJointsAddMobility} is "
            f"true. {_MERGED_STACKED_JOINTS}"
        )
        findings.append(Finding("MimicJointStackedLeader", rel, message, UsdValidation.ValidationErrorType.Warn))
    return findings


register_prim_validator("MimicJointValidator", native_prim_task(check_mimic_joint))
