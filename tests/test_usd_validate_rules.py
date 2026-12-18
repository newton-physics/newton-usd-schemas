# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import importlib.util
import json
import math
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, Vt
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS

import newton_usd_schemas  # noqa: F401
from newton_usd_schemas.validators import _migration

HAS_USD_VALIDATE = importlib.util.find_spec("usd_validate") is not None

if HAS_USD_VALIDATE:
    from usd_validate import (
        CategoryRuleRegistry,
        FixStatus,
        IssueFixer,
        IssueSeverity,
        UsdValidationAPISchemaApplicabilityChecker,
        UsdValidationAttributeAllowedTokensChecker,
        UsdValidationAttributeHardLimitsChecker,
        ValidationEngine,
    )

    from newton_usd_schemas.validators._collision import SDF_MAX_RESOLUTION_FIXERS
    from newton_usd_schemas.validators._usd_validate import (
        CollisionPipelineChecker,
        InertiaChecker,
        KaminoSccSolverChecker,
        MimicJointChecker,
        RenamedAPISchemasChecker,
        RenamedAttributesChecker,
        SdfCollisionChecker,
        SdfMaxResolutionChecker,
        SiteChecker,
        VbdCurvesMaterialChecker,
    )

    RULES = (
        SdfMaxResolutionChecker,
        SdfCollisionChecker,
        CollisionPipelineChecker,
        MimicJointChecker,
        KaminoSccSolverChecker,
        InertiaChecker,
        SiteChecker,
        RenamedAttributesChecker,
        RenamedAPISchemasChecker,
        VbdCurvesMaterialChecker,
    )

MASSES = Vt.FloatArray([0.25, 0.5])


def author_asset(path: str) -> None:
    """Author an asset with issues for the Newton rules, and for the generic rules of usd-validate that they rely on."""
    stage = Usd.Stage.CreateNew(path)
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, "/World").GetPrim())

    collider = UsdGeom.Cube.Define(stage, "/World/Collider").GetPrim()
    collider.ApplyAPI("NewtonSDFCollisionAPI")
    collider.GetAttribute("newton:sdfMaxResolution").Set(100)
    collider.GetAttribute("newton:contactGap").Set(-0.01)

    leader = UsdPhysics.PrismaticJoint.Define(stage, "/World/Leader").GetPrim()
    follower = UsdPhysics.RevoluteJoint.Define(stage, "/World/Follower").GetPrim()
    follower.ApplyAPI("NewtonMimicAPI")
    follower.GetRelationship("newton:mimicJoint").SetTargets([leader.GetPath()])

    # The base Kamino API is listed first, so its solver default wins over the SCC API's
    scene = UsdPhysics.Scene.Define(stage, "/World/Scene").GetPrim()
    scene.ApplyAPI("NewtonKaminoSceneAPI")
    scene.ApplyAPI("NewtonKaminoSccSceneAPI")

    pipeline = UsdPhysics.Scene.Define(stage, "/World/Pipeline").GetPrim()
    pipeline.ApplyAPI("NewtonCollisionPipelineAPI")
    pipeline.GetAttribute("newton:collision:contactReport").Set(True)

    material = UsdShade.Material.Define(stage, "/World/CableMaterial").GetPrim()
    material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
    material.GetAttribute("newton:vbd:rod:bendRelaxationRatio").Set(Gf.Vec4f(1, math.inf, 0, 0))
    material.GetAttribute("newton:vbd:rod:relaxationTime").Set(Gf.Vec4f(1.0), 1.0)

    # Authored through the apiSchemas metadata, as ApplyAPI refuses to apply NewtonJointAPI to a prim that is not a joint
    not_a_joint = UsdGeom.Xform.Define(stage, "/World/NotAJoint").GetPrim()
    not_a_joint.SetMetadata("apiSchemas", Sdf.TokenListOp.Create(prependedItems=["NewtonJointAPI"]))

    deterministic = UsdPhysics.Scene.Define(stage, "/World/Deterministic").GetPrim()
    deterministic.ApplyAPI("NewtonSceneAPI")
    deterministic.GetAttribute("newton:deterministic").Set("always")

    deformable = UsdGeom.Points.Define(stage, "/World/Deformable").GetPrim()
    deformable.ApplyAPI("NewtonPointsDeformableSimAPI")
    deformable.CreateAttribute("physics:masses", Sdf.ValueTypeNames.FloatArray).Set(MASSES)

    # The principal moments are 0, 2 and 3, which do not satisfy the triangle inequality
    body = UsdGeom.Xform.Define(stage, "/World/Body").GetPrim()
    body.ApplyAPI("NewtonMassAPI")
    body.GetAttribute("newton:inertia").Set(Vt.DoubleArray([2, 2, 1, 0, 1, 1]))

    sdf_mesh = UsdGeom.Mesh.Define(stage, "/World/SdfMesh").GetPrim()
    sdf_mesh.ApplyAPI("NewtonSDFCollisionAPI")
    sdf_mesh.ApplyAPI("NewtonMeshCollisionAPI")
    sdf_mesh.GetAttribute("physics:approximation").Set("convexHull")

    site = UsdGeom.Sphere.Define(stage, "/World/Site").GetPrim()
    site.ApplyAPI("NewtonSiteAPI")
    site.ApplyAPI("NewtonCollisionAPI")
    site.ApplyAPI("NewtonMassAPI")
    stage.Save()


class RulesTests:
    """Tests for the usd-validate rules, run with and without the native `UsdValidation` validators."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.path = (pathlib.Path(self.tmpdir.name) / "asset.usda").as_posix()
        author_asset(self.path)

    def patch_api_schema_renames(self, renames: dict[str, str]) -> None:
        patcher = mock.patch.dict(_migration.RENAMED_API_SCHEMAS, renames, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def apply_api_schema(self, schema: str) -> None:
        stage = Usd.Stage.Open(self.path)
        prim = stage.DefinePrim("/World/Actuator", "NewtonActuator")
        prim.SetMetadata("apiSchemas", Sdf.TokenListOp.Create(prependedItems=[schema]))
        stage.Save()

    def fix(self, issue) -> "FixStatus":
        fixer = IssueFixer(self.path)
        (result,) = fixer.fix([issue])
        fixer.save()
        layer = Sdf.Layer.FindOrOpen(self.path)
        layer.Reload()
        return result.status

    def issues(self, engine: "ValidationEngine", rules: tuple | None = None) -> dict:
        rules = RULES if rules is None else rules
        return {issue.rule: issue for issue in engine.validate(self.path).issues() if issue.rule in rules}

    def rule_issues(self, rule) -> list:
        return sorted((issue for issue in self.engine(rule).validate(self.path).issues() if issue.rule is rule), key=lambda issue: str(issue.at.path))

    def engine(self, *rules) -> "ValidationEngine":
        engine = ValidationEngine(init_rules=False)
        for rule in rules:
            engine.enable_rule(rule)
        return engine

    def engine_for_category(self, category: str) -> "ValidationEngine":
        return self.engine(*CategoryRuleRegistry().get_rules(category))

    def test_sdf_max_resolution_issue(self):
        issue = self.issues(self.engine(SdfMaxResolutionChecker))[SdfMaxResolutionChecker]
        self.assertEqual(issue.severity, IssueSeverity.FAILURE)
        self.assertEqual(issue.at.path, Sdf.Path("/World/Collider.newton:sdfMaxResolution"))
        self.assertIn("divisible by 8", issue.message)
        self.assertEqual([suggestion.message for suggestion in issue.suggestions], [SDF_MAX_RESOLUTION_FIXERS[0].description])

    def test_sdf_collision_issues(self):
        mesh, approx = self.rule_issues(SdfCollisionChecker)
        self.assertEqual(mesh.severity, IssueSeverity.FAILURE)
        self.assertEqual(mesh.at.path, Sdf.Path("/World/SdfMesh"))
        self.assertIn("NewtonMeshCollisionAPI", mesh.message)
        self.assertEqual(mesh.suggestions, ())
        self.assertEqual(approx.severity, IssueSeverity.FAILURE)
        self.assertEqual(approx.at.path, Sdf.Path("/World/SdfMesh.physics:approximation"))
        self.assertIn("convexHull", approx.message)
        self.assertEqual(approx.suggestions, ())

    def test_collision_pipeline_issue(self):
        (report,) = self.rule_issues(CollisionPipelineChecker)
        self.assertEqual(report.severity, IssueSeverity.FAILURE)
        self.assertEqual(report.at.path, Sdf.Path("/World/Pipeline.newton:collision:contactReport"))
        self.assertIn("contactMatching", report.message)
        self.assertEqual(report.suggestions, ())

    def test_zero_capacity_issue(self):
        """Report a collision pipeline capacity of 0 through the generic hard limits rule."""
        stage = Usd.Stage.Open(self.path)
        stage.GetPrimAtPath("/World/Pipeline").GetAttribute("newton:collision:maxShapePairs").Set(0)
        stage.Save()
        rules = (UsdValidationAttributeHardLimitsChecker, CollisionPipelineChecker)
        issues = [issue for issue in self.engine(*rules).validate(self.path).issues() if issue.at.path.name == "newton:collision:maxShapePairs"]
        self.assertEqual([issue.rule for issue in issues], [UsdValidationAttributeHardLimitsChecker])
        self.assertEqual(issues[0].severity, IssueSeverity.FAILURE)

    def test_mimic_joint_issue(self):
        issue = self.issues(self.engine(MimicJointChecker))[MimicJointChecker]
        self.assertEqual(issue.severity, IssueSeverity.FAILURE)
        self.assertEqual(issue.at.path, Sdf.Path("/World/Follower.newton:mimicJoint"))
        self.assertIn("same joint type", issue.message)
        self.assertEqual(issue.suggestions, ())

    def test_mimic_joint_stacked_follower_issue(self):
        """Warn about a stacked follower, also where the rule runs its task because OpenUSD lacks Python validators."""
        stage = Usd.Stage.Open(self.path)
        robot = UsdGeom.Xform.Define(stage, "/World/Robot").GetPrim()
        UsdPhysics.ArticulationRootAPI.Apply(robot)
        robot.ApplyAPI("NewtonArticulationRootAPI")
        robot.GetAttribute("newton:jointsAddMobility").Set(True)
        base, link = (UsdGeom.Xform.Define(stage, f"/World/Robot/{name}").GetPrim() for name in ("Base", "Link"))
        for body in (base, link):
            UsdPhysics.RigidBodyAPI.Apply(body)
        for name in ("RevX", "RevY"):
            joint = UsdPhysics.RevoluteJoint.Define(stage, f"/World/Robot/{name}")
            joint.CreateBody0Rel().SetTargets([base.GetPath()])
            joint.CreateBody1Rel().SetTargets([link.GetPath()])
        follower = stage.GetPrimAtPath("/World/Robot/RevY")
        follower.ApplyAPI("NewtonMimicAPI")
        follower.GetRelationship("newton:mimicJoint").SetTargets(["/World/Robot/RevX"])
        stage.Save()
        (issue,) = (issue for issue in self.rule_issues(MimicJointChecker) if issue.at.path == follower.GetPath())
        self.assertEqual(issue.severity, IssueSeverity.WARNING)
        self.assertIn("stacked joint", issue.message)

    def test_kamino_scc_solver_issue(self):
        issue = self.issues(self.engine(KaminoSccSolverChecker))[KaminoSccSolverChecker]
        self.assertEqual(issue.severity, IssueSeverity.FAILURE)
        self.assertEqual(issue.at.path, Sdf.Path("/World/Scene.newton:kamino:dynamicsSolver"))
        self.assertIn("NewtonKaminoSccSceneAPI", issue.message)
        self.assertEqual(issue.suggestions, ())

    def test_curves_material_issues(self):
        """Report a missing companion API on the material and invalid or animated values on their attributes."""
        missing, issue, animated = self.rule_issues(VbdCurvesMaterialChecker)
        self.assertEqual(missing.at.path, Sdf.Path("/World/CableMaterial"))
        self.assertIn("PhysicsCurvesDeformableMaterialAPI", missing.message)
        self.assertEqual(issue.severity, IssueSeverity.FAILURE)
        self.assertEqual(issue.at.path, Sdf.Path("/World/CableMaterial.newton:vbd:rod:bendRelaxationRatio"))
        self.assertIn("finite and nonnegative", issue.message)
        self.assertEqual(issue.suggestions, ())
        self.assertEqual(animated.at.path, Sdf.Path("/World/CableMaterial.newton:vbd:rod:relaxationTime"))
        self.assertIn("time samples", animated.message)

    def test_curves_material_range_is_reported_once(self):
        """Report a negative coefficient through the hard limits rule alone."""
        stage = Usd.Stage.CreateInMemory()
        material = UsdShade.Material.Define(stage, "/Material").GetPrim()
        material.ApplyAPI("NewtonVbdCurvesMaterialAPI")
        material.AddAppliedSchema("PhysicsCurvesDeformableMaterialAPI")
        attr = material.GetAttribute("newton:vbd:rod:relaxationTime")
        attr.Set(Gf.Vec4f(0.5, -1.0, 0.0, 0.0))
        rules = (UsdValidationAttributeHardLimitsChecker, VbdCurvesMaterialChecker)
        issues = [issue for issue in self.engine(*rules).validate(stage).issues() if issue.rule in rules]
        self.assertEqual([(issue.rule, issue.at.path) for issue in issues], [(UsdValidationAttributeHardLimitsChecker, attr.GetPath())])

    def test_inertia_issue(self):
        issue = self.issues(self.engine(InertiaChecker))[InertiaChecker]
        self.assertEqual(issue.severity, IssueSeverity.FAILURE)
        self.assertEqual(issue.at.path, Sdf.Path("/World/Body.newton:inertia"))
        self.assertIn("principal moments [0, 2, 3] that do not satisfy the triangle inequality", issue.message)
        self.assertEqual(issue.suggestions, ())

    def test_site_issues(self):
        issues = self.rule_issues(SiteChecker)
        self.assertEqual(len(issues), 2)
        for issue in issues:
            self.assertEqual(issue.severity, IssueSeverity.FAILURE)
            self.assertEqual(issue.at.path, Sdf.Path("/World/Site"))
            self.assertEqual(issue.suggestions, ())
        messages = [issue.message for issue in issues]
        self.assertTrue(any("collider" in message for message in messages))
        self.assertTrue(any("mass properties" in message for message in messages))

    def test_renamed_attribute_issue(self):
        issue = self.issues(self.engine(RenamedAttributesChecker))[RenamedAttributesChecker]
        self.assertEqual(issue.severity, IssueSeverity.FAILURE)
        self.assertEqual(issue.at.path, Sdf.Path("/World/Deformable.physics:masses"))
        self.assertIn("renamed to newton:masses", issue.message)
        self.assertEqual(len(issue.suggestions), 1)

    def test_deprecated_attribute_issue(self):
        """Report an attribute that its schema still defines as a warning."""
        renames = {"NewtonCollisionAPI": {"newton:contactMargin": "newton:contactGap"}}
        with mock.patch.dict(_migration.RENAMED_ATTRIBUTES, renames, clear=True):
            stage = Usd.Stage.Open(self.path)
            collider = stage.GetPrimAtPath("/World/Collider")
            collider.ApplyAPI("NewtonCollisionAPI")
            collider.GetAttribute("newton:contactMargin").Set(0.01)
            stage.Save()
            issue = self.issues(self.engine(RenamedAttributesChecker))[RenamedAttributesChecker]
        self.assertEqual(issue.severity, IssueSeverity.WARNING)
        self.assertEqual(issue.at.path, Sdf.Path("/World/Collider.newton:contactMargin"))
        self.assertIn("deprecated", issue.message)
        self.assertEqual(len(issue.suggestions), 1)

    def test_renamed_api_schema_issue(self):
        self.patch_api_schema_renames({"NewtonLegacyMimicAPI": "NewtonMimicAPI"})
        self.apply_api_schema("NewtonLegacyMimicAPI")
        issue = self.issues(self.engine(RenamedAPISchemasChecker))[RenamedAPISchemasChecker]
        self.assertEqual(issue.severity, IssueSeverity.FAILURE)
        self.assertEqual(issue.at.path, Sdf.Path("/World/Actuator"))
        self.assertIn("renamed to NewtonMimicAPI", issue.message)
        self.assertEqual(len(issue.suggestions), 1)

    def test_deprecated_api_schema_issue(self):
        """Report an API schema that is still registered as a warning."""
        self.patch_api_schema_renames({"NewtonMaxEffortClampingAPI": "NewtonEffortSpeedClampingAPI"})
        self.apply_api_schema("NewtonMaxEffortClampingAPI")
        issue = self.issues(self.engine(RenamedAPISchemasChecker))[RenamedAPISchemasChecker]
        self.assertEqual(issue.severity, IssueSeverity.WARNING)
        self.assertIn("deprecated", issue.message)

    def test_collision_category(self):
        self.assertEqual(
            set(self.issues(self.engine_for_category("NewtonCollision"))),
            {SdfMaxResolutionChecker, SdfCollisionChecker, CollisionPipelineChecker},
        )

    def test_joints_category(self):
        self.assertEqual(set(self.issues(self.engine_for_category("NewtonJoints"))), {MimicJointChecker})

    def test_kamino_category(self):
        self.assertEqual(set(self.issues(self.engine_for_category("NewtonKamino"))), {KaminoSccSolverChecker})

    def test_vbd_category(self):
        self.assertEqual(set(self.issues(self.engine_for_category("NewtonVbd"))), {VbdCurvesMaterialChecker})

    def test_mass_category(self):
        self.assertEqual(set(self.issues(self.engine_for_category("NewtonMass"))), {InertiaChecker})

    def test_site_category(self):
        self.assertEqual(set(self.issues(self.engine_for_category("NewtonSite"))), {SiteChecker})

    def test_migration_category(self):
        self.patch_api_schema_renames({"NewtonLegacyMimicAPI": "NewtonMimicAPI"})
        self.apply_api_schema("NewtonLegacyMimicAPI")
        rules = {RenamedAttributesChecker, RenamedAPISchemasChecker}
        self.assertEqual(set(self.issues(self.engine_for_category("NewtonMigration"))), rules)

    def test_basic_category(self):
        """Report the generic requirements that the Newton schemas rely on through usd-validate's own rules."""
        generic = (UsdValidationAttributeHardLimitsChecker, UsdValidationAttributeAllowedTokensChecker, UsdValidationAPISchemaApplicabilityChecker)
        issues = self.issues(self.engine_for_category("Basic"), (*RULES, *generic))
        self.assertEqual(set(issues), set(generic))
        self.assertEqual(issues[UsdValidationAttributeHardLimitsChecker].at.path, Sdf.Path("/World/Collider.newton:contactGap"))
        self.assertEqual(issues[UsdValidationAttributeAllowedTokensChecker].at.path, Sdf.Path("/World/Deterministic.newton:deterministic"))
        self.assertEqual(issues[UsdValidationAPISchemaApplicabilityChecker].at.path, Sdf.Path("/World/NotAJoint"))

    def test_disable_joints_category(self):
        engine = self.engine(SdfMaxResolutionChecker, MimicJointChecker)
        for rule in CategoryRuleRegistry().get_rules("NewtonJoints"):
            engine.disable_rule(rule)
        self.assertEqual(set(self.issues(engine)), {SdfMaxResolutionChecker})

    def test_disable_collision_category(self):
        engine = self.engine(SdfMaxResolutionChecker, MimicJointChecker)
        for rule in CategoryRuleRegistry().get_rules("NewtonCollision"):
            engine.disable_rule(rule)
        self.assertEqual(set(self.issues(engine)), {MimicJointChecker})

    def test_fix_sdf_max_resolution(self):
        issue = self.issues(self.engine(SdfMaxResolutionChecker))[SdfMaxResolutionChecker]
        self.assertEqual(self.fix(issue), FixStatus.SUCCESS)
        layer = Sdf.Layer.FindOrOpen(self.path)
        self.assertEqual(layer.GetAttributeAtPath("/World/Collider.newton:sdfMaxResolution").default, 104)
        self.assertNotIn(SdfMaxResolutionChecker, self.issues(self.engine(SdfMaxResolutionChecker)))

    def test_fix_renamed_attribute(self):
        issue = self.issues(self.engine(RenamedAttributesChecker))[RenamedAttributesChecker]
        self.assertEqual(self.fix(issue), FixStatus.SUCCESS)
        layer = Sdf.Layer.FindOrOpen(self.path)
        self.assertEqual(layer.GetAttributeAtPath("/World/Deformable.newton:masses").default, MASSES)
        self.assertIsNone(layer.GetAttributeAtPath("/World/Deformable.physics:masses"))
        self.assertNotIn(RenamedAttributesChecker, self.issues(self.engine(RenamedAttributesChecker)))

    def test_fix_renamed_attribute_from_another_asset(self):
        """Fail to fix an attribute that the asset's layers cannot override, and author nothing."""
        source = (pathlib.Path(self.tmpdir.name) / "source.usda").as_posix()
        source_stage = Usd.Stage.CreateNew(source)
        points = UsdGeom.Points.Define(source_stage, "/Deformable").GetPrim()
        points.ApplyAPI("NewtonPointsDeformableSimAPI")
        points.CreateAttribute("physics:masses", Sdf.ValueTypeNames.FloatArray).Set(MASSES)
        source_stage.Save()
        stage = Usd.Stage.Open(self.path)
        stage.RemovePrim("/World/Deformable")
        stage.DefinePrim("/World/Instance").GetReferences().AddReference(source, "/Deformable")
        stage.Save()
        layer = Sdf.Layer.FindOrOpen(self.path)
        before = layer.ExportToString()
        issue = self.issues(self.engine(RenamedAttributesChecker))[RenamedAttributesChecker]
        (result,) = IssueFixer(self.path).fix_at([issue], layer)
        self.assertEqual(result.status, FixStatus.FAILURE)
        self.assertEqual(layer.ExportToString(), before)

    def test_fix_renamed_api_schema(self):
        self.patch_api_schema_renames({"NewtonLegacyMimicAPI": "NewtonMimicAPI"})
        self.apply_api_schema("NewtonLegacyMimicAPI")
        issue = self.issues(self.engine(RenamedAPISchemasChecker))[RenamedAPISchemasChecker]
        self.assertEqual(self.fix(issue), FixStatus.SUCCESS)
        layer = Sdf.Layer.FindOrOpen(self.path)
        schemas = layer.GetPrimAtPath("/World/Actuator").GetInfo("apiSchemas")
        self.assertEqual(schemas.prependedItems, ["NewtonMimicAPI"])
        self.assertNotIn(RenamedAPISchemasChecker, self.issues(self.engine(RenamedAPISchemasChecker)))


@unittest.skipUnless(HAS_USD_VALIDATE, "usd-validate is not installed")
@unittest.skipUnless(SUPPORTS_PYTHON_VALIDATORS, "Python validators require OpenUSD 26.05 or newer")
class TestNativeRules(RulesTests, unittest.TestCase):
    def test_native_validators_implemented(self):
        for rule in RULES:
            self.assertTrue(rule.is_implemented())


@unittest.skipUnless(HAS_USD_VALIDATE, "usd-validate is not installed")
class TestFallbackRules(RulesTests, unittest.TestCase):
    """The rules run their Python tasks whenever the native validators are not registered, as with OpenUSD before 26.05."""

    def setUp(self):
        super().setUp()
        for rule in RULES:
            patcher = mock.patch.object(rule, "is_implemented", classmethod(lambda cls: False))
            patcher.start()
            self.addCleanup(patcher.stop)


@unittest.skipUnless(HAS_USD_VALIDATE, "usd-validate is not installed")
class TestCommandLine(unittest.TestCase):
    """Select and skip the rules with usd-validate's command line options."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.path = (pathlib.Path(self.tmpdir.name) / "asset.usda").as_posix()
        author_asset(self.path)

    def reporting_rules(self, *args: str) -> set[str]:
        """Return the names of the rules that report issues when usd-validate validates the asset with the arguments."""
        report = pathlib.Path(self.tmpdir.name) / "report.json"
        command = [sys.executable, "-m", "usd_validate", *args, "--json-output", report.as_posix(), self.path]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertTrue(report.exists(), result.stderr)
        return {rule["rule"]["name"] for rule in json.loads(report.read_text())["rules"]}

    def test_category(self):
        """Run only the rules in the selected category."""
        self.assertEqual(self.reporting_rules("--category", "NewtonJoints"), {"MimicJointChecker"})

    def test_disable_category(self):
        """Run the default rules except the ones in the disabled category."""
        rules = self.reporting_rules("--disable-category", "NewtonJoints")
        self.assertNotIn("MimicJointChecker", rules)
        self.assertIn("SdfMaxResolutionChecker", rules)

    def test_rule(self):
        """Run only the selected rule."""
        self.assertEqual(self.reporting_rules("--rule", "MimicJointChecker"), {"MimicJointChecker"})


if __name__ == "__main__":
    unittest.main()
