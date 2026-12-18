# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import pathlib
import unittest

from pxr import Sdf, Usd, UsdGeom, UsdPhysics
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase, run_python

from newton_usd_schemas import ArticulationRootAPI, CollisionAPI, JointAPI, MeshCollisionAPI, Tokens, validators
from newton_usd_schemas.validators._applicability import OPENUSD_API_SCHEMA_APPLICABILITY_VALIDATOR

ERROR = "APISchemaNotApplicable"

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

    HAS_OPENUSD_VALIDATOR = bool(UsdValidation.ValidationRegistry().GetValidatorMetadata(OPENUSD_API_SCHEMA_APPLICABILITY_VALIDATOR))
else:
    HAS_OPENUSD_VALIDATOR = False


def author_api_schemas(prim: Usd.Prim, *schemas: str) -> None:
    """Apply the schemas through the apiSchemas metadata, which does not check whether they can be applied."""
    prim.SetMetadata("apiSchemas", Sdf.TokenListOp.Create(prependedItems=list(schemas)))


class TestAPISchemaApplicabilityValidator(ValidatorTestCase):
    validator_name = validators.API_SCHEMA_APPLICABILITY_VALIDATOR

    def setUp(self):
        super().setUp()
        self.xform: Usd.Prim = UsdGeom.Xform.Define(self.stage, "/Xform").GetPrim()

    def test_applicable_schema(self):
        joint = UsdPhysics.RevoluteJoint.Define(self.stage, "/Joint").GetPrim()
        JointAPI.Apply(joint)
        self.assertEqual(self.validate(joint), [])

    def test_schema_applicable_to_a_base_type(self):
        """Accept a schema that can only be applied to a type the prim's type derives from."""
        cube = UsdGeom.Cube.Define(self.stage, "/Cube").GetPrim()
        CollisionAPI.Apply(cube)
        self.assertEqual(self.validate(cube), [])

    def test_inapplicable_schema(self):
        author_api_schemas(self.xform, Tokens.NewtonJointAPI)
        self.assertEqual(self.validate(self.xform), [(ERROR, self.xform.GetPath())])
        message = self.validator.Validate(self.xform)[0].GetMessage()
        self.assertIn(f"'{Tokens.NewtonJointAPI}'", message)
        self.assertIn(Usd.SchemaRegistry.GetSchemaTypeName(UsdPhysics.Joint), message)

    def test_typeless_prim(self):
        prim = self.stage.DefinePrim("/Typeless")
        author_api_schemas(prim, Tokens.NewtonCollisionAPI)
        self.assertEqual(self.validate(prim), [(ERROR, prim.GetPath())])

    def test_unrestricted_schema(self):
        ArticulationRootAPI.Apply(self.xform)
        self.assertEqual(self.validate(self.xform), [])

    def test_each_inapplicable_schema(self):
        """Report every inapplicable schema on the prim."""
        author_api_schemas(self.xform, Tokens.NewtonJointAPI, Tokens.NewtonArticulationRootAPI, Tokens.NewtonMimicAPI)
        errors = self.validator.Validate(self.xform)
        self.assertEqual([error.GetName() for error in errors], [ERROR, ERROR])
        self.assertIn(f"'{Tokens.NewtonJointAPI}'", errors[0].GetMessage())
        self.assertIn(f"'{Tokens.NewtonMimicAPI}'", errors[1].GetMessage())

    def test_built_in_schemas_are_not_checked(self):
        """Check only the authored schemas, not the ones built into them."""
        mesh = UsdGeom.Mesh.Define(self.stage, "/Mesh").GetPrim()
        MeshCollisionAPI.Apply(mesh)
        self.assertIn(Tokens.NewtonCollisionAPI, mesh.GetAppliedSchemas())
        self.assertEqual(self.validate(mesh), [])

    def test_unregistered_schema(self):
        author_api_schemas(self.xform, "UnregisteredAPI")
        self.assertEqual(self.validate(self.xform), [])

    def test_non_applied_schema(self):
        author_api_schemas(self.xform, Usd.SchemaRegistry.GetSchemaTypeName(Usd.ModelAPI))
        self.assertEqual(self.validate(self.xform), [])

    def test_multiple_apply_schema(self):
        Usd.CollectionAPI.Apply(self.xform, "things")
        self.assertEqual(self.validate(self.xform), [])

    def test_instance_proxy(self):
        """Report an inapplicable schema on an instance proxy."""
        prototype = UsdGeom.Xform.Define(self.stage, "/Prototype").GetPrim()
        author_api_schemas(UsdGeom.Xform.Define(self.stage, "/Prototype/Child").GetPrim(), Tokens.NewtonJointAPI)
        instance = self.stage.DefinePrim("/Instance")
        instance.GetReferences().AddInternalReference(prototype.GetPath())
        instance.SetInstanceable(True)
        proxy = self.stage.GetPrimAtPath("/Instance/Child")
        self.assertTrue(proxy.IsInstanceProxy())
        self.assertEqual(self.validate(proxy), [(ERROR, proxy.GetPath())])

    def test_selected_by_keyword(self):
        author_api_schemas(self.xform, Tokens.NewtonJointAPI)
        self.assertEqual(self.validate_with_keywords("APISchemaApplicability"), [ERROR])

    @unittest.skipIf(HAS_OPENUSD_VALIDATOR, "OpenUSD provides the validator, so the other tests already defer to it")
    def test_defers_to_openusd_validator(self):
        result = run_python("""
            from pxr import Sdf, Usd, UsdGeom, UsdValidation

            def openusd_task(prim, time_range):
                site = UsdValidation.ValidationErrorSite(prim.GetStage(), prim.GetPath())
                return [UsdValidation.ValidationError("FromOpenUSD", UsdValidation.ValidationErrorType.Error, [site], "")]

            registry = UsdValidation.ValidationRegistry()
            registry.RegisterPrimValidator(UsdValidation.ValidatorMetadata(name="usdValidation:APISchemaApplicability"), openusd_task)

            import newton_usd_schemas.validators

            stage = Usd.Stage.CreateInMemory()
            prim = UsdGeom.Cube.Define(stage, "/Cube").GetPrim()
            validator = registry.GetOrLoadValidatorByName(newton_usd_schemas.validators.API_SCHEMA_APPLICABILITY_VALIDATOR)
            names = [error.GetName() for error in validator.Validate(prim)]
            assert names == ["FromOpenUSD"], names
            """)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipIf(HAS_OPENUSD_VALIDATOR, "OpenUSD provides the validator, so the other tests already defer to it")
    def test_unresolvable_can_only_apply_to(self):
        """Skip a schema whose apiSchemaCanOnlyApplyTo CanApplyAPI cannot resolve, and check the prim's other schemas."""
        # A fresh interpreter, as OpenUSD only reads schemas from plugins registered before its schema registry exists
        plugin = (pathlib.Path(__file__).parent / "assets" / "malformed_api_schema").as_posix()
        result = run_python(f"""
            from pxr import Plug, Sdf, Tf, Usd, UsdShade, UsdValidation

            # Its apiSchemaCanOnlyApplyTo names the TfType UsdShadeMaterial rather than the schema Material
            Plug.Registry().RegisterPlugins([{plugin!r}])
            import newton_usd_schemas.validators
            from newton_usd_schemas import Tokens

            stage = Usd.Stage.CreateInMemory()
            material = UsdShade.Material.Define(stage, "/Material").GetPrim()
            material.SetMetadata("apiSchemas", Sdf.TokenListOp.Create(prependedItems=["MalformedCanOnlyApplyToAPI", Tokens.NewtonJointAPI]))
            schema = Usd.SchemaRegistry.GetAPITypeFromSchemaTypeName("MalformedCanOnlyApplyToAPI")
            assert not schema.isUnknown, "the malformed schema is not registered"
            try:
                material.CanApplyAPI(schema)
                raised = False
            except Tf.ErrorException:
                raised = True
            assert raised, "CanApplyAPI accepts the malformed schema"

            registry = UsdValidation.ValidationRegistry()
            validator = registry.GetOrLoadValidatorByName(newton_usd_schemas.validators.API_SCHEMA_APPLICABILITY_VALIDATOR)
            errors = [(error.GetName(), error.GetMessage().split("'")[1]) for error in validator.Validate(material)]
            assert errors == [("APISchemaNotApplicable", Tokens.NewtonJointAPI)], errors
            """)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
