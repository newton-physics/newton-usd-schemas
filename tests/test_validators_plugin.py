# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import pathlib
import unittest

from pxr import Plug, Usd, UsdGeom
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase, run_python

import newton_usd_schemas
from newton_usd_schemas import SDFCollisionAPI, validators
from newton_usd_schemas.validators._registration import Finding, native_prim_task, register_prim_validator

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation


class TestValidatorsImport(unittest.TestCase):
    def test_schemas_do_not_register_validators(self):
        result = run_python("""
            import sys
            import newton_usd_schemas
            from pxr import Plug

            assert "newton_usd_schemas.validators" not in sys.modules
            assert not Plug.Registry().GetPluginWithName("newton_usd_schemas.validators")
            """)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipIf(SUPPORTS_PYTHON_VALIDATORS, "Python validators are supported")
    def test_plugin_not_registered_without_python_validators(self):
        self.assertIsNone(Plug.Registry().GetPluginWithName("newton_usd_schemas.validators"))

    @unittest.skipUnless(SUPPORTS_PYTHON_VALIDATORS, "Python validators require OpenUSD 26.05 or newer")
    def test_plugin_registered(self):
        plugin = Plug.Registry().GetPluginWithName("newton_usd_schemas.validators")
        self.assertIsInstance(plugin, Plug.Plugin)
        self.assertTrue(plugin.isPythonModule)
        self.assertEqual(plugin.name, validators.PLUGIN_NAME)
        expected = (pathlib.Path(newton_usd_schemas.__file__).parent / "validators").as_posix()
        self.assertEqual(pathlib.Path(plugin.resourcePath).as_posix(), expected)

    @unittest.skipUnless(SUPPORTS_PYTHON_VALIDATORS, "Python validators require OpenUSD 26.05 or newer")
    def test_register_before_registry_created(self):
        result = run_python("""
            import newton_usd_schemas.validators
            from pxr import UsdValidation

            metadata = UsdValidation.ValidationRegistry().GetValidatorMetadata(newton_usd_schemas.validators.MIMIC_JOINT_VALIDATOR)
            assert metadata.plugin, "expected metadata from plugInfo.json"
            """)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(SUPPORTS_PYTHON_VALIDATORS, "Python validators require OpenUSD 26.05 or newer")
    def test_finding_severity(self):
        stage = Usd.Stage.CreateInMemory()
        prim = stage.DefinePrim("/Prim")
        task = native_prim_task(
            lambda prim, time_range: [Finding("Bad", prim, "bad"), Finding("Old", prim, "old", UsdValidation.ValidationErrorType.Warn)]
        )
        errors = task(prim, UsdValidation.ValidationTimeRange())
        self.assertEqual(
            [(error.GetName(), error.GetType()) for error in errors],
            [("Bad", UsdValidation.ValidationErrorType.Error), ("Old", UsdValidation.ValidationErrorType.Warn)],
        )

    @unittest.skipUnless(SUPPORTS_PYTHON_VALIDATORS, "Python validators require OpenUSD 26.05 or newer")
    def test_register_existing_validator(self):
        register_prim_validator("SdfMaxResolutionValidator", lambda prim, time_range: [])
        stage = Usd.Stage.CreateInMemory()
        prim = UsdGeom.Cube.Define(stage, "/Collider").GetPrim()
        SDFCollisionAPI.Apply(prim).GetSdfMaxResolutionAttr().Set(100)
        validator = UsdValidation.ValidationRegistry().GetOrLoadValidatorByName(validators.SDF_MAX_RESOLUTION_VALIDATOR)
        self.assertEqual([error.GetName() for error in validator.Validate(prim)], ["SdfMaxResolutionNotDivisibleBy8"])

    @unittest.skipUnless(SUPPORTS_PYTHON_VALIDATORS, "Python validators require OpenUSD 26.05 or newer")
    def test_register_after_registry_created(self):
        result = run_python("""
            from pxr import UsdValidation

            registry = UsdValidation.ValidationRegistry()
            import newton_usd_schemas.validators

            name = newton_usd_schemas.validators.SDF_MAX_RESOLUTION_VALIDATOR
            metadata = registry.GetOrLoadValidatorByName(name).GetMetadata()
            assert not metadata.plugin, "expected explicitly registered metadata"
            assert sorted(metadata.GetKeywords()) == ["NewtonCollision", "NewtonSDFCollisionAPI", "NewtonValidators"], metadata.GetKeywords()
            assert list(metadata.GetSchemaTypes()) == ["NewtonSDFCollisionAPI"], metadata.GetSchemaTypes()
            """)
        self.assertEqual(result.returncode, 0, result.stderr)


class TestValidatorMetadata(ValidatorTestCase):
    def metadata(self, name: str):
        return UsdValidation.ValidationRegistry().GetOrLoadValidatorByName(name).GetMetadata()

    def test_sdf_max_resolution(self):
        metadata = self.metadata(validators.SDF_MAX_RESOLUTION_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:SdfMaxResolutionValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonCollision", "NewtonSDFCollisionAPI", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), ["NewtonSDFCollisionAPI"])
        self.assertFalse(metadata.isTimeDependent)

    def test_sdf_collision(self):
        metadata = self.metadata(validators.SDF_COLLISION_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:SdfCollisionValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonCollision", "NewtonSDFCollisionAPI", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), ["NewtonSDFCollisionAPI"])
        self.assertFalse(metadata.isTimeDependent)

    def test_collision_pipeline(self):
        """Register metadata for the collision pipeline requirements."""
        metadata = self.metadata(validators.COLLISION_PIPELINE_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:CollisionPipelineValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonCollision", "NewtonCollisionPipelineAPI", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), ["NewtonCollisionPipelineAPI"])
        self.assertFalse(metadata.isTimeDependent)

    def test_points_deformable_sim(self):
        """Register metadata for the points deformable requirements."""
        metadata = self.metadata(validators.POINTS_DEFORMABLE_SIM_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:PointsDeformableSimValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonDeformable", "NewtonPointsDeformableSimAPI", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), ["NewtonPointsDeformableSimAPI"])
        self.assertTrue(metadata.isTimeDependent)

    def test_curves_deformable_material(self):
        """Register metadata for the curves deformable material requirement."""
        metadata = self.metadata(validators.CURVES_DEFORMABLE_MATERIAL_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:CurvesDeformableMaterialValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonCurvesDeformableMaterialAPI", "NewtonDeformable", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), ["NewtonCurvesDeformableMaterialAPI"])
        self.assertFalse(metadata.isTimeDependent)

    def test_mimic_joint(self):
        metadata = self.metadata(validators.MIMIC_JOINT_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:MimicJointValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonJoints", "NewtonMimicAPI", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), ["NewtonMimicAPI"])
        self.assertFalse(metadata.isTimeDependent)

    def test_kamino_scc_solver(self):
        """Register metadata for the SCC solver selection requirement."""
        metadata = self.metadata(validators.KAMINO_SCC_SOLVER_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:KaminoSccSolverValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonKamino", "NewtonKaminoSccSceneAPI", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), ["NewtonKaminoSccSceneAPI"])
        self.assertFalse(metadata.isTimeDependent)

    def test_inertia(self):
        """Register metadata for the inertia tensor requirements."""
        metadata = self.metadata(validators.INERTIA_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:InertiaValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonMass", "NewtonMassAPI", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), ["NewtonMassAPI"])
        self.assertTrue(metadata.isTimeDependent)

    def test_site(self):
        """Register metadata for the site requirements."""
        metadata = self.metadata(validators.SITE_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:SiteValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonSite", "NewtonSiteAPI", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), ["NewtonSiteAPI"])
        self.assertFalse(metadata.isTimeDependent)

    def test_api_schema_applicability(self):
        metadata = self.metadata(validators.API_SCHEMA_APPLICABILITY_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:APISchemaApplicabilityValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["APISchemaApplicability", "NewtonValidators", "SchemaMetadata"])
        self.assertEqual(list(metadata.GetSchemaTypes()), [])
        self.assertFalse(metadata.isTimeDependent)

    def test_attribute_allowed_tokens(self):
        metadata = self.metadata(validators.ATTRIBUTE_ALLOWED_TOKENS_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:AttributeAllowedTokensValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["AttributeAllowedTokens", "NewtonValidators", "SchemaMetadata"])
        self.assertEqual(list(metadata.GetSchemaTypes()), [])
        self.assertTrue(metadata.isTimeDependent)

    def test_attribute_hard_limits(self):
        metadata = self.metadata(validators.ATTRIBUTE_HARD_LIMITS_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:AttributeHardLimitsValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["AttributeLimits", "NewtonValidators", "SchemaMetadata"])
        self.assertEqual(list(metadata.GetSchemaTypes()), [])
        self.assertTrue(metadata.isTimeDependent)

    def test_renamed_attributes(self):
        metadata = self.metadata(validators.RENAMED_ATTRIBUTES_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:RenamedAttributesValidator")
        self.assertTrue(metadata.doc)
        # The schema keywords and types follow the renames, whose discovery test_validator_renamed_attributes.py checks
        self.assertLessEqual({"NewtonMigration", "NewtonValidators"}, set(metadata.GetKeywords()))
        self.assertFalse(metadata.isTimeDependent)

    def test_renamed_api_schemas(self):
        metadata = self.metadata(validators.RENAMED_API_SCHEMAS_VALIDATOR)
        self.assertEqual(metadata.name, "newton_usd_schemas.validators:RenamedAPISchemasValidator")
        self.assertTrue(metadata.doc)
        self.assertEqual(sorted(metadata.GetKeywords()), ["NewtonMigration", "NewtonValidators"])
        self.assertEqual(list(metadata.GetSchemaTypes()), [])
        self.assertFalse(metadata.isTimeDependent)


class TestValidatorKeywords(ValidatorTestCase):
    def names(self, keyword: str) -> list[str]:
        return sorted(metadata.name for metadata in UsdValidation.ValidationRegistry().GetValidatorMetadataForKeyword(keyword))

    def test_newton_validators(self):
        expected = sorted(
            [
                validators.API_SCHEMA_APPLICABILITY_VALIDATOR,
                validators.ATTRIBUTE_ALLOWED_TOKENS_VALIDATOR,
                validators.ATTRIBUTE_HARD_LIMITS_VALIDATOR,
                validators.COLLISION_PIPELINE_VALIDATOR,
                validators.CURVES_DEFORMABLE_MATERIAL_VALIDATOR,
                validators.INERTIA_VALIDATOR,
                validators.KAMINO_SCC_SOLVER_VALIDATOR,
                validators.MIMIC_JOINT_VALIDATOR,
                validators.POINTS_DEFORMABLE_SIM_VALIDATOR,
                validators.RENAMED_API_SCHEMAS_VALIDATOR,
                validators.RENAMED_ATTRIBUTES_VALIDATOR,
                validators.SDF_COLLISION_VALIDATOR,
                validators.SDF_MAX_RESOLUTION_VALIDATOR,
                validators.SITE_VALIDATOR,
            ]
        )
        self.assertEqual(self.names("NewtonValidators"), expected)

    def test_newton_collision(self):
        self.assertEqual(
            self.names("NewtonCollision"),
            sorted([validators.COLLISION_PIPELINE_VALIDATOR, validators.SDF_COLLISION_VALIDATOR, validators.SDF_MAX_RESOLUTION_VALIDATOR]),
        )

    def test_newton_collision_pipeline_api(self):
        """Select the collision pipeline validator through its schema keyword."""
        self.assertEqual(self.names("NewtonCollisionPipelineAPI"), [validators.COLLISION_PIPELINE_VALIDATOR])

    def test_newton_deformable(self):
        """Select the deformable validators together through the deformable topic keyword."""
        self.assertEqual(
            self.names("NewtonDeformable"),
            sorted([validators.CURVES_DEFORMABLE_MATERIAL_VALIDATOR, validators.POINTS_DEFORMABLE_SIM_VALIDATOR]),
        )

    def test_newton_curves_deformable_material_api(self):
        """Select the curves deformable material validator through its schema keyword."""
        self.assertEqual(self.names("NewtonCurvesDeformableMaterialAPI"), [validators.CURVES_DEFORMABLE_MATERIAL_VALIDATOR])

    def test_newton_points_deformable_sim_api(self):
        """Select the points deformable validator, and the one for its renamed attribute, through the schema keyword."""
        self.assertEqual(
            self.names("NewtonPointsDeformableSimAPI"),
            sorted([validators.POINTS_DEFORMABLE_SIM_VALIDATOR, validators.RENAMED_ATTRIBUTES_VALIDATOR]),
        )

    def test_newton_joints(self):
        self.assertEqual(self.names("NewtonJoints"), [validators.MIMIC_JOINT_VALIDATOR])

    def test_api_schema_applicability(self):
        self.assertEqual(self.names("APISchemaApplicability"), [validators.API_SCHEMA_APPLICABILITY_VALIDATOR])

    def test_attribute_allowed_tokens(self):
        self.assertEqual(self.names("AttributeAllowedTokens"), [validators.ATTRIBUTE_ALLOWED_TOKENS_VALIDATOR])

    def test_attribute_limits(self):
        self.assertEqual(self.names("AttributeLimits"), [validators.ATTRIBUTE_HARD_LIMITS_VALIDATOR])

    def test_schema_metadata(self):
        """Select the generic validators of schema metadata together."""
        expected = sorted(
            [
                validators.API_SCHEMA_APPLICABILITY_VALIDATOR,
                validators.ATTRIBUTE_ALLOWED_TOKENS_VALIDATOR,
                validators.ATTRIBUTE_HARD_LIMITS_VALIDATOR,
            ]
        )
        self.assertEqual(self.names("SchemaMetadata"), expected)

    def test_newton_sdf_collision_api(self):
        self.assertEqual(
            self.names("NewtonSDFCollisionAPI"),
            sorted([validators.SDF_COLLISION_VALIDATOR, validators.SDF_MAX_RESOLUTION_VALIDATOR]),
        )

    def test_newton_mimic_api(self):
        self.assertEqual(self.names("NewtonMimicAPI"), [validators.MIMIC_JOINT_VALIDATOR])

    def test_newton_kamino(self):
        """Select the SCC validator through the Kamino topic keyword."""
        self.assertEqual(self.names("NewtonKamino"), [validators.KAMINO_SCC_SOLVER_VALIDATOR])

    def test_newton_kamino_scc_scene_api(self):
        """Select the SCC validator through its schema keyword."""
        self.assertEqual(self.names("NewtonKaminoSccSceneAPI"), [validators.KAMINO_SCC_SOLVER_VALIDATOR])

    def test_newton_mass(self):
        """Select the inertia validator through the mass topic and schema keywords."""
        self.assertEqual(self.names("NewtonMass"), [validators.INERTIA_VALIDATOR])
        self.assertEqual(self.names("NewtonMassAPI"), [validators.INERTIA_VALIDATOR])

    def test_newton_site(self):
        """Select the site validator through the site topic and schema keywords."""
        self.assertEqual(self.names("NewtonSite"), [validators.SITE_VALIDATOR])
        self.assertEqual(self.names("NewtonSiteAPI"), [validators.SITE_VALIDATOR])

    def test_newton_migration(self):
        self.assertEqual(self.names("NewtonMigration"), sorted([validators.RENAMED_API_SCHEMAS_VALIDATOR, validators.RENAMED_ATTRIBUTES_VALIDATOR]))


if __name__ == "__main__":
    unittest.main()
