# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import gc
import time
import unittest
import weakref
from unittest import mock

from pxr import Usd, UsdGeom, UsdPhysics
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import validators
from newton_usd_schemas.validators import _joints

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation


class TestMimicJointValidator(ValidatorTestCase):
    validator_name = validators.MIMIC_JOINT_VALIDATOR

    def setUp(self):
        super().setUp()
        self.leader: Usd.Prim = UsdPhysics.RevoluteJoint.Define(self.stage, "/Leader").GetPrim()
        self.follower: Usd.Prim = UsdPhysics.RevoluteJoint.Define(self.stage, "/Follower").GetPrim()
        self.follower.ApplyAPI("NewtonMimicAPI")
        self.rel: Usd.Relationship = self.follower.GetRelationship("newton:mimicJoint")

    def test_revolute_leader(self):
        self.rel.SetTargets([self.leader.GetPath()])
        self.assertEqual(self.validate(self.follower), [])

    def test_prismatic_leader(self):
        leader = UsdPhysics.PrismaticJoint.Define(self.stage, "/PrismaticLeader").GetPrim()
        follower = UsdPhysics.PrismaticJoint.Define(self.stage, "/PrismaticFollower").GetPrim()
        follower.ApplyAPI("NewtonMimicAPI")
        follower.GetRelationship("newton:mimicJoint").SetTargets([leader.GetPath()])
        self.assertEqual(self.validate(follower), [])

    def test_disabled_mimic_is_not_validated(self):
        self.follower.GetAttribute("newton:mimicEnabled").Set(False)
        self.assertEqual(self.validate(self.follower), [])

    def test_enabled_mimic_is_validated(self):
        self.follower.GetAttribute("newton:mimicEnabled").Set(True)
        self.assertEqual(self.validate(self.follower), [("MimicJointTargetCount", self.rel.GetPath())])

    def test_disabled_at_every_time_sample_is_not_validated(self):
        enabled = self.follower.GetAttribute("newton:mimicEnabled")
        enabled.Set(False, 0.0)
        enabled.Set(False, 1.0)
        self.assertEqual(self.validate(self.follower), [])

    def test_enabled_at_a_time_sample_is_validated(self):
        enabled = self.follower.GetAttribute("newton:mimicEnabled")
        enabled.Set(False, 0.0)
        enabled.Set(True, 1.0)
        self.assertEqual(self.validate(self.follower), [("MimicJointTargetCount", self.rel.GetPath())])

    def test_enabled_by_default_is_validated(self):
        enabled = self.follower.GetAttribute("newton:mimicEnabled")
        enabled.Set(True)
        enabled.Set(False, 0.0)
        self.assertEqual(self.validate(self.follower), [("MimicJointTargetCount", self.rel.GetPath())])

    def test_blocked_enabled_is_validated(self):
        self.follower.GetAttribute("newton:mimicEnabled").Block()
        self.assertEqual(self.validate(self.follower), [("MimicJointTargetCount", self.rel.GetPath())])

    def test_no_target(self):
        self.assertEqual(self.validate(self.follower), [("MimicJointTargetCount", self.rel.GetPath())])

    def test_multiple_targets(self):
        other = UsdPhysics.RevoluteJoint.Define(self.stage, "/Other").GetPrim()
        self.rel.SetTargets([self.leader.GetPath(), other.GetPath()])
        self.assertEqual(self.validate(self.follower), [("MimicJointTargetCount", self.rel.GetPath())])

    def test_missing_target(self):
        self.rel.SetTargets(["/Missing"])
        self.assertEqual(self.validate(self.follower), [("MimicJointInvalidTarget", self.rel.GetPath())])

    def test_non_joint_target(self):
        xform = UsdGeom.Xform.Define(self.stage, "/Xform").GetPrim()
        self.rel.SetTargets([xform.GetPath()])
        self.assertEqual(self.validate(self.follower), [("MimicJointInvalidTarget", self.rel.GetPath())])

    def test_self_target(self):
        self.rel.SetTargets([self.follower.GetPath()])
        self.assertEqual(self.validate(self.follower), [("MimicJointInvalidTarget", self.rel.GetPath())])

    def test_prismatic_leader_for_revolute_follower(self):
        leader = UsdPhysics.PrismaticJoint.Define(self.stage, "/PrismaticLeader").GetPrim()
        self.rel.SetTargets([leader.GetPath()])
        self.assertEqual(self.validate(self.follower), [("MimicJointTypeMismatch", self.rel.GetPath())])

    def test_spherical_leader_for_revolute_follower(self):
        leader = UsdPhysics.SphericalJoint.Define(self.stage, "/SphericalLeader").GetPrim()
        self.rel.SetTargets([leader.GetPath()])
        self.assertEqual(self.validate(self.follower), [("MimicJointTypeMismatch", self.rel.GetPath())])

    def test_generic_leader_for_revolute_follower(self):
        leader = UsdPhysics.Joint.Define(self.stage, "/GenericLeader").GetPrim()
        self.rel.SetTargets([leader.GetPath()])
        self.assertEqual(self.validate(self.follower), [("MimicJointTypeMismatch", self.rel.GetPath())])

    def mimic(self, joint_type, name: str) -> Usd.Prim:
        """Define a leader and a mimicking follower of the joint type, and return the follower."""
        leader = joint_type.Define(self.stage, f"/{name}Leader").GetPrim()
        follower = joint_type.Define(self.stage, f"/{name}Follower").GetPrim()
        follower.ApplyAPI("NewtonMimicAPI")
        follower.GetRelationship("newton:mimicJoint").SetTargets([leader.GetPath()])
        return follower

    def test_spherical_follower(self):
        """Warn about a spherical follower, which is not a single-DOF joint."""
        follower = self.mimic(UsdPhysics.SphericalJoint, "Spherical")
        self.assertEqual(self.validate(follower), [("MimicJointNotSingleDOF", follower.GetPath())])
        self.assertEqual(self.validate_severities(follower), [("MimicJointNotSingleDOF", "Warn")])

    def test_generic_follower(self):
        follower = self.mimic(UsdPhysics.Joint, "Generic")
        self.assertEqual(self.validate(follower), [("MimicJointNotSingleDOF", follower.GetPath())])

    def test_generic_follower_locked_to_one_axis(self):
        """Warn about a generic follower even when its limits leave a single free axis, as Newton does."""
        follower = self.mimic(UsdPhysics.Joint, "Locked")
        for axis in ("transX", "transY", "transZ", "rotX", "rotY"):
            limit = UsdPhysics.LimitAPI.Apply(follower, axis)
            limit.CreateLowAttr(1.0)
            limit.CreateHighAttr(-1.0)
        self.assertEqual(self.validate(follower), [("MimicJointNotSingleDOF", follower.GetPath())])

    def test_fixed_follower(self):
        follower = self.mimic(UsdPhysics.FixedJoint, "Fixed")
        self.assertEqual(self.validate(follower), [("MimicJointNotSingleDOF", follower.GetPath())])

    def test_multi_dof_follower_with_invalid_target(self):
        """Report both a multi-DOF follower and its invalid target."""
        follower = UsdPhysics.SphericalJoint.Define(self.stage, "/SphericalFollower").GetPrim()
        follower.ApplyAPI("NewtonMimicAPI")
        rel = follower.GetRelationship("newton:mimicJoint")
        self.assertEqual(self.validate(follower), [("MimicJointNotSingleDOF", follower.GetPath()), ("MimicJointTargetCount", rel.GetPath())])

    def test_disabled_multi_dof_follower_is_not_validated(self):
        follower = self.mimic(UsdPhysics.SphericalJoint, "Spherical")
        follower.GetAttribute("newton:mimicEnabled").Set(False)
        self.assertEqual(self.validate(follower), [])

    def test_requires_api(self):
        joint = UsdPhysics.RevoluteJoint.Define(self.stage, "/NotMimic").GetPrim()
        joint.CreateRelationship("newton:mimicJoint", custom=False)
        self.assertEqual(self.validate(joint), [])

    def test_selected_by_keyword(self):
        self.assertEqual(self.validate_with_keywords("NewtonMimicAPI"), ["MimicJointTargetCount"])


class TestMimicJointStackedJoints(ValidatorTestCase):
    """The mimic joint validator's warnings about stacked followers and leaders."""

    validator_name = validators.MIMIC_JOINT_VALIDATOR

    def setUp(self):
        super().setUp()
        UsdPhysics.Scene.Define(self.stage, "/Scene")
        self.robot: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/Robot").GetPrim()
        self.base = self.body("Base")
        self.link = self.body("Link")
        self.tip = self.body("Tip")
        self.articulate(self.robot)
        self.rev_x = self.joint(UsdPhysics.RevoluteJoint, "RevX", self.base, self.link)
        self.rev_y = self.joint(UsdPhysics.RevoluteJoint, "RevY", self.base, self.link)
        self.hinge = self.joint(UsdPhysics.RevoluteJoint, "Hinge", self.link, self.tip)

    def body(self, name: str) -> Usd.Prim:
        prim = UsdGeom.Xform.Define(self.stage, f"/Robot/{name}").GetPrim()
        UsdPhysics.RigidBodyAPI.Apply(prim)
        return prim

    def articulate(self, prim: Usd.Prim, adds_mobility: bool | None = True):
        """Make the prim an articulation root, authoring newton:jointsAddMobility unless it is None."""
        UsdPhysics.ArticulationRootAPI.Apply(prim)
        prim.ApplyAPI("NewtonArticulationRootAPI")
        if adds_mobility is not None:
            prim.GetAttribute("newton:jointsAddMobility").Set(adds_mobility)

    def joint(self, joint_type, name: str, body0: Usd.Prim, body1: Usd.Prim) -> Usd.Prim:
        joint = joint_type.Define(self.stage, f"/Robot/Joints/{name}")
        joint.CreateBody0Rel().SetTargets([body0.GetPath()])
        joint.CreateBody1Rel().SetTargets([body1.GetPath()])
        return joint.GetPrim()

    def mimic(self, follower: Usd.Prim, leader: Usd.Prim) -> Usd.Relationship:
        follower.ApplyAPI("NewtonMimicAPI")
        rel = follower.GetRelationship("newton:mimicJoint")
        rel.SetTargets([leader.GetPath()])
        return rel

    def test_stacked_follower(self):
        """Warn about a follower that is a stacked joint."""
        self.mimic(self.rev_y, self.hinge)
        self.assertEqual(self.validate(self.rev_y), [("MimicJointStackedFollower", self.rev_y.GetPath())])
        self.assertEqual(self.validate_severities(self.rev_y), [("MimicJointStackedFollower", "Warn")])

    def test_stacked_leader(self):
        """Warn about a leader that is a stacked joint."""
        rel = self.mimic(self.hinge, self.rev_x)
        self.assertEqual(self.validate(self.hinge), [("MimicJointStackedLeader", rel.GetPath())])
        self.assertEqual(self.validate_severities(self.hinge), [("MimicJointStackedLeader", "Warn")])

    def test_stacked_follower_and_leader(self):
        rel = self.mimic(self.rev_y, self.rev_x)
        self.assertEqual(self.validate(self.rev_y), [("MimicJointStackedFollower", self.rev_y.GetPath()), ("MimicJointStackedLeader", rel.GetPath())])

    def test_message_names_articulation(self):
        self.mimic(self.rev_y, self.hinge)
        (error,) = self.validator.Validate(self.rev_y)
        self.assertIn(f"<{self.rev_y.GetPath()}>", error.GetMessage())
        self.assertIn(f"<{self.robot.GetPath()}>", error.GetMessage())

    def test_stacked_prismatic_joints(self):
        slide_x = self.joint(UsdPhysics.PrismaticJoint, "SlideX", self.link, self.tip)
        slide_y = self.joint(UsdPhysics.PrismaticJoint, "SlideY", self.link, self.tip)
        self.stage.RemovePrim(self.hinge.GetPath())
        self.mimic(slide_y, slide_x)
        self.assertEqual([name for name, _ in self.validate(slide_y)], ["MimicJointStackedFollower", "MimicJointStackedLeader"])

    def test_stacked_revolute_and_prismatic_joints(self):
        """Count a revolute and a prismatic joint between the same bodies as stacked."""
        self.joint(UsdPhysics.PrismaticJoint, "Slide", self.link, self.tip)
        self.mimic(self.hinge, self.rev_x)
        self.assertEqual([name for name, _ in self.validate(self.hinge)], ["MimicJointStackedFollower", "MimicJointStackedLeader"])

    def test_swapped_bodies_are_stacked(self):
        """Count joints that connect the same pair of bodies in the opposite order as stacked."""
        self.stage.RemovePrim(self.rev_y.GetPath())
        swapped = self.joint(UsdPhysics.RevoluteJoint, "Swapped", self.link, self.base)
        self.mimic(swapped, self.hinge)
        self.assertEqual(self.validate(swapped), [("MimicJointStackedFollower", swapped.GetPath())])

    def test_articulation_root_on_body(self):
        self.robot.RemoveAPI("NewtonArticulationRootAPI")
        self.robot.RemoveAPI(UsdPhysics.ArticulationRootAPI)
        self.articulate(self.base)
        self.mimic(self.rev_y, self.hinge)
        self.assertEqual(self.validate(self.rev_y), [("MimicJointStackedFollower", self.rev_y.GetPath())])

    def test_joints_add_mobility_false(self):
        """Do not warn about joints that share bodies in an articulation whose joints constrain mobility."""
        self.robot.GetAttribute("newton:jointsAddMobility").Set(False)
        self.mimic(self.rev_y, self.rev_x)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_joints_add_mobility_unauthored(self):
        self.robot.GetAttribute("newton:jointsAddMobility").Clear()
        self.mimic(self.rev_y, self.rev_x)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_joints_add_mobility_blocked(self):
        self.robot.GetAttribute("newton:jointsAddMobility").Block()
        self.mimic(self.rev_y, self.rev_x)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_without_newton_articulation_root_api(self):
        """Do not warn about joints of an articulation without NewtonArticulationRootAPI."""
        self.robot.RemoveAPI("NewtonArticulationRootAPI")
        self.mimic(self.rev_y, self.rev_x)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_other_articulation_adds_mobility(self):
        """Do not warn about joints of an articulation that does not add mobility when another one does."""
        self.robot.GetAttribute("newton:jointsAddMobility").Set(False)
        other = UsdGeom.Xform.Define(self.stage, "/Other").GetPrim()
        self.articulate(other)
        body = UsdGeom.Xform.Define(self.stage, "/Other/Body").GetPrim()
        UsdPhysics.RigidBodyAPI.Apply(body)
        self.mimic(self.rev_y, self.rev_x)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_not_articulated(self):
        """Do not warn about joints that share bodies outside of any articulation."""
        self.robot.RemoveAPI("NewtonArticulationRootAPI")
        self.robot.RemoveAPI(UsdPhysics.ArticulationRootAPI)
        other = UsdGeom.Xform.Define(self.stage, "/Other").GetPrim()
        self.articulate(other)
        self.mimic(self.rev_y, self.rev_x)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_disabled_joint_is_not_stacked(self):
        """Do not count a disabled joint as stacked with the joints that share its bodies."""
        UsdPhysics.Joint(self.rev_x).CreateJointEnabledAttr(False)
        self.mimic(self.rev_y, self.hinge)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_joint_excluded_from_articulation_is_not_stacked(self):
        """Do not count a joint excluded from the articulation, which the UsdPhysics parser still lists, as stacked."""
        UsdPhysics.Joint(self.rev_x).CreateExcludeFromArticulationAttr(True)
        self.mimic(self.rev_y, self.hinge)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_multi_dof_joint_is_not_stacked(self):
        """Do not count a joint that is not single-DOF as stacked with a single-DOF joint that shares its bodies."""
        self.stage.RemovePrim(self.rev_x.GetPath())
        self.joint(UsdPhysics.SphericalJoint, "Ball", self.base, self.link)
        self.mimic(self.rev_y, self.hinge)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_multi_dof_follower_is_not_reported_as_stacked(self):
        """Report only that a multi-DOF follower is not single-DOF, not that it is stacked."""
        ball = self.joint(UsdPhysics.SphericalJoint, "Ball", self.base, self.link)
        other = self.joint(UsdPhysics.SphericalJoint, "OtherBall", self.link, self.tip)
        self.mimic(ball, other)
        self.assertEqual(self.validate(ball), [("MimicJointNotSingleDOF", ball.GetPath())])

    def test_self_target_is_not_reported_as_stacked_leader(self):
        rel = self.mimic(self.rev_y, self.rev_y)
        self.assertEqual(self.validate(self.rev_y), [("MimicJointInvalidTarget", rel.GetPath()), ("MimicJointStackedFollower", self.rev_y.GetPath())])

    def test_disabled_mimic_is_not_validated(self):
        self.mimic(self.rev_y, self.rev_x)
        self.rev_y.GetAttribute("newton:mimicEnabled").Set(False)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_stage_changes_are_validated(self):
        """Find the stacked joints again after the stage changes."""
        self.robot.GetAttribute("newton:jointsAddMobility").Set(False)
        self.mimic(self.rev_y, self.hinge)
        self.assertEqual(self.validate(self.rev_y), [])
        self.robot.GetAttribute("newton:jointsAddMobility").Set(True)
        self.assertEqual(self.validate(self.rev_y), [("MimicJointStackedFollower", self.rev_y.GetPath())])
        UsdPhysics.Joint(self.rev_x).CreateJointEnabledAttr(False)
        self.assertEqual(self.validate(self.rev_y), [])

    def test_stacked_joints_are_found_once(self):
        """Parse the stage once for all of its mimics, rather than once for each."""
        self.mimic(self.rev_y, self.hinge)
        self.mimic(self.hinge, self.rev_x)
        with mock.patch.object(_joints, "_find_stacked_joints", wraps=_joints._find_stacked_joints) as find:
            context = UsdValidation.ValidationContext([self.validator])
            self.assertEqual(
                sorted(error.GetName() for error in context.Validate(self.stage)), ["MimicJointStackedFollower", "MimicJointStackedLeader"]
            )
            self.assertEqual(
                sorted(error.GetName() for error in context.Validate(self.stage)), ["MimicJointStackedFollower", "MimicJointStackedLeader"]
            )
        self.assertEqual(find.call_count, 1)

    def test_stacked_joints_are_found_once_by_concurrent_validators(self):
        """Parse the stage once while UsdValidation checks its mimics on several threads."""
        for index in range(16):
            link = self.body(f"Finger{index}")
            leader = self.joint(UsdPhysics.RevoluteJoint, f"Finger{index}A", self.base, link)
            follower = self.joint(UsdPhysics.RevoluteJoint, f"Finger{index}B", self.base, link)
            self.mimic(follower, leader)
        find_stacked_joints = _joints._find_stacked_joints

        def slow_find_stacked_joints(stage: Usd.Stage):
            # Widens the window in which other threads would find nothing cached
            time.sleep(0.1)
            return find_stacked_joints(stage)

        with mock.patch.object(_joints, "_find_stacked_joints", side_effect=slow_find_stacked_joints) as find:
            errors = UsdValidation.ValidationContext([self.validator]).Validate(self.stage)
        self.assertEqual(len(errors), 32)
        self.assertEqual(find.call_count, 1)

    def test_stacked_joints_stop_observing_the_stage_after_a_change(self):
        """Revoke the listener on the first change to the stage, so later edits do not call it."""
        _joints._stacked_joints_cache.pop(self.stage, None)
        with mock.patch.object(_joints, "_forget_stacked_joints", wraps=_joints._forget_stacked_joints) as forget:
            _joints.stacked_joints(self.stage)
            for index in range(3):
                self.stage.DefinePrim(f"/Edit{index}")
        self.assertEqual(forget.call_count, 1)
        self.assertNotIn(self.stage, _joints._stacked_joints_cache)

    def test_stacked_joints_do_not_keep_the_stage_alive(self):
        """Release the stage once nothing else references it, rather than keeping it in the cache."""
        stage = Usd.Stage.CreateInMemory()
        _joints.stacked_joints(stage)
        stage_ref = weakref.ref(stage)
        del stage
        gc.collect()
        self.assertIsNone(stage_ref())


if __name__ == "__main__":
    unittest.main()
