# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import json
import pathlib
import re
import unittest
import warnings
from unittest import mock

from deprecations import ignore_deprecations
from pxr import Sdf, Tf, Usd, UsdGeom, UsdPhysics, UsdShade

import newton_usd_schemas

PACKAGE = pathlib.Path(newton_usd_schemas.__file__).parent
GENERATED_SCHEMA = Sdf.Layer.FindOrOpen((PACKAGE / "resources" / "generatedSchema.usda").as_posix())

# a concrete prim type for each type that the API schemas can only be applied to
PRIM_TYPES = {
    Usd.SchemaRegistry.GetSchemaTypeName(UsdGeom.Gprim): UsdGeom.Cube,
    Usd.SchemaRegistry.GetSchemaTypeName(UsdShade.Material): UsdShade.Material,
    Usd.SchemaRegistry.GetSchemaTypeName(UsdGeom.Mesh): UsdGeom.Mesh,
    newton_usd_schemas.Tokens.NewtonActuator: newton_usd_schemas.Actuator,
    Usd.SchemaRegistry.GetSchemaTypeName(UsdPhysics.Joint): UsdPhysics.RevoluteJoint,
    Usd.SchemaRegistry.GetSchemaTypeName(UsdPhysics.Scene): UsdPhysics.Scene,
    Usd.SchemaRegistry.GetSchemaTypeName(UsdGeom.Points): UsdGeom.Points,
    Usd.SchemaRegistry.GetSchemaTypeName(UsdGeom.Xformable): UsdGeom.Xform,
}

SCHEMA_KINDS = {
    "singleApplyAPI": Usd.SchemaKind.SingleApplyAPI,
    "concreteTyped": Usd.SchemaKind.ConcreteTyped,
    "abstractTyped": Usd.SchemaKind.AbstractTyped,
}


def _plugin_types() -> dict:
    with (PACKAGE / "resources" / "plugInfo.json").open() as f:
        text = "\n".join(line for line in f if not line.lstrip().startswith("#"))
    (plugin,) = json.loads(text)["Plugins"]
    return plugin["Info"]["Types"]


def _other_value(attr: Usd.Attribute, fallback):
    """A value of the attribute's type that is not its fallback."""
    type_name = attr.GetTypeName()
    scalar = str(type_name.scalarType)
    if scalar == "bool":
        other = not fallback
    elif scalar == "token":
        other = next(token for token in [*(attr.GetMetadata("allowedTokens") or []), "other"] if token != fallback)
    elif scalar == "asset":
        other = Sdf.AssetPath("other.usd")
    else:
        other = 2 if fallback == 1 else 1
    if type_name.isArray:
        return [*(fallback or []), other]
    return other


def _api_name(property_name: str) -> str:
    """The name of a property in the methods of its schema class: its name without the newton namespace, in camel case."""
    parts = property_name.split(":")[1:]
    return parts[0][0].upper() + parts[0][1:] + "".join(part[0].upper() + part[1:] for part in parts[1:])


class TestSchemaClasses(unittest.TestCase):
    """The classes that usdexGenSchema generates for every Newton schema, and their methods for every property."""

    def setUp(self):
        self.stage = Usd.Stage.CreateInMemory()
        self.types = _plugin_types()
        self.assertEqual(len(self.types), 36)
        ignore_deprecations(self)

    def _schemas(self) -> list:
        """The identifier, TfType name, plugin info and class of every schema."""
        return [
            (info["schemaIdentifier"], type_name, info, getattr(newton_usd_schemas, type_name[len("Newton") :]))
            for type_name, info in sorted(self.types.items())
        ]

    def _schema_object(self, identifier: str, info: dict, cls):
        path = Sdf.Path(f"/{identifier}")
        if info["schemaKind"] == "concreteTyped":
            return cls.Define(self.stage, path)
        if info["schemaKind"] == "abstractTyped":
            # an abstract schema has no Define, so its object holds a prim of a concrete schema derived from it
            derived = sorted(
                derived_info["schemaIdentifier"]
                for type_name, derived_info in self.types.items()
                if derived_info["schemaKind"] == "concreteTyped" and Tf.Type.FindByName(type_name).IsA(cls._GetStaticTfType())
            )
            self.assertTrue(derived, identifier)
            return cls(self.stage.DefinePrim(path, derived[0]))
        apply_to = info.get("apiSchemaCanOnlyApplyTo", ["Xformable"])
        prim = PRIM_TYPES[apply_to[0]].Define(self.stage, path).GetPrim()
        self.assertTrue(cls.CanApply(prim), identifier)
        return cls.Apply(prim)

    def _own_properties(self, identifier: str) -> list:
        spec = GENERATED_SCHEMA.GetPrimAtPath(f"/{identifier}")
        overrides = set(spec.customData.get("apiSchemaOverridePropertyNames", []))
        return [prop for prop in spec.properties if prop.name not in overrides]

    def test_exported(self):
        names = {type_name[len("Newton") :] for type_name in self.types}
        self.assertTrue(names.issubset(newton_usd_schemas.__all__))
        self.assertIn("Tokens", newton_usd_schemas.__all__)
        self.assertIn("__version__", newton_usd_schemas.__all__)

    def test_types(self):
        for identifier, type_name, info, cls in self._schemas():
            with self.subTest(identifier):
                self.assertEqual(cls._GetStaticTfType(), Tf.Type.FindByName(type_name))
                self.assertEqual(cls().GetSchemaKind(), SCHEMA_KINDS[info["schemaKind"]])
                self.assertEqual(Usd.SchemaRegistry.GetSchemaTypeName(cls._GetStaticTfType()), identifier)

    def test_application(self):
        for identifier, _, info, cls in self._schemas():
            with self.subTest(identifier):
                schema = self._schema_object(identifier, info, cls)
                self.assertTrue(schema)
                prim = schema.GetPrim()
                if info["schemaKind"] == "concreteTyped":
                    self.assertEqual(prim.GetTypeName(), identifier)
                elif info["schemaKind"] == "abstractTyped":
                    self.assertTrue(prim.IsA(cls._GetStaticTfType()))
                else:
                    self.assertTrue(prim.HasAPI(identifier))
                    self.assertFalse(cls(UsdGeom.Xform.Define(self.stage, f"/{identifier}Unapplied").GetPrim()).GetPrim().HasAPI(identifier))

    def test_schema_methods(self):
        registry = Usd.SchemaRegistry()
        for identifier, _, info, cls in self._schemas():
            with self.subTest(identifier):
                schema = self._schema_object(identifier, info, cls)
                path = schema.GetPath()
                self.assertEqual(cls.Get(self.stage, path).GetPath(), path)
                self.assertEqual(cls(schema).GetPath(), path)
                self.assertIn(f"newton_usd_schemas._impl.{cls.__name__}(", repr(schema))
                self.assertFalse(cls())
                with self.assertRaises(Tf.ErrorException):
                    cls.Get(None, path)
                if info["schemaKind"] == "abstractTyped":
                    # as for a compiled schema, an abstract schema has no prim definition of its own
                    self.assertIsNone(schema.GetSchemaClassPrimDefinition())
                else:
                    if info["schemaKind"] == "concreteTyped":
                        definition = registry.FindConcretePrimDefinition(identifier)
                    else:
                        definition = registry.FindAppliedAPIPrimDefinition(identifier)
                    self.assertEqual(schema.GetSchemaClassPrimDefinition().GetPropertyNames(), definition.GetPropertyNames())
                # the inherited attribute names include the schema's own
                self.assertTrue(set(cls.GetSchemaAttributeNames(False)).issubset(cls.GetSchemaAttributeNames(True)))
                # a prim of another type is not a schema object
                other = UsdGeom.Scope.Define(self.stage, f"/{identifier}Other").GetPrim()
                self.assertFalse(cls(other))
                if info.get("apiSchemaCanOnlyApplyTo"):
                    self.assertFalse(cls.CanApply(other))
                if info["schemaKind"] == "singleApplyAPI":
                    # OpenUSD's Python bindings raise for the prims ApplyAPI fails on, rather than returning false
                    prim = mock.Mock(spec=Usd.Prim)
                    prim.ApplyAPI.return_value = False
                    self.assertFalse(cls.Apply(prim))

    def test_schema_kind_methods(self):
        # IsConcrete, IsTyped, IsAPISchema, IsAppliedAPISchema & IsMultipleApplyAPISchema for each kind of schema
        expected = {
            "concreteTyped": (True, True, False, False, False),
            "abstractTyped": (False, True, False, False, False),
            "singleApplyAPI": (False, False, True, True, False),
        }
        for identifier, _, info, cls in self._schemas():
            with self.subTest(identifier):
                schema = self._schema_object(identifier, info, cls)
                actual = (
                    schema.IsConcrete(),
                    schema.IsTyped(),
                    schema.IsAPISchema(),
                    schema.IsAppliedAPISchema(),
                    schema.IsMultipleApplyAPISchema(),
                )
                self.assertEqual(actual, expected[info["schemaKind"]])
                if info["schemaKind"] == "concreteTyped":
                    with self.assertRaises(Tf.ErrorException):
                        cls.Define(None, f"/{identifier}Invalid")

    def test_attribute_values(self):
        for identifier, _, info, cls in self._schemas():
            schema = self._schema_object(identifier, info, cls)
            for prop in self._own_properties(identifier):
                if not isinstance(prop, Sdf.AttributeSpec):
                    continue
                with self.subTest(prop.name, schema=identifier):
                    create = getattr(schema, f"Create{_api_name(prop.name)}Attr")
                    # without a value, written sparsely, the attribute is not authored
                    self.assertFalse(create(None, True).HasAuthoredValue())
                    # a value that does not convert to the attribute's type is not authored
                    with self.assertRaises(Tf.ErrorException):
                        create(object(), True)
                    self.assertFalse(schema.GetPrim().GetAttribute(prop.name).HasAuthoredValue())

    def test_attribute_names(self):
        for identifier, _, _, cls in self._schemas():
            with self.subTest(identifier):
                own = [prop.name for prop in self._own_properties(identifier) if isinstance(prop, Sdf.AttributeSpec)]
                self.assertEqual(sorted(cls.GetSchemaAttributeNames(False)), sorted(own))

    def test_attributes(self):
        for identifier, _, info, cls in self._schemas():
            schema = self._schema_object(identifier, info, cls)
            for prop in self._own_properties(identifier):
                if not isinstance(prop, Sdf.AttributeSpec):
                    continue
                with self.subTest(prop.name, schema=identifier):
                    name = _api_name(prop.name)
                    attr = getattr(schema, f"Get{name}Attr")()
                    self.assertEqual(attr.GetName(), prop.name)
                    self.assertFalse(attr.HasAuthoredValue())
                    fallback = attr.Get()
                    if fallback is not None:
                        # the fallback value, written sparsely, is not authored
                        created = getattr(schema, f"Create{name}Attr")(fallback, True)
                        self.assertEqual(created.GetName(), prop.name)
                        self.assertFalse(created.HasAuthoredValue())
                    value = fallback if fallback is not None else attr.GetTypeName().defaultValue
                    getattr(schema, f"Create{name}Attr")(value)
                    self.assertTrue(attr.HasAuthoredValue())
                    self.assertEqual(attr.Get(), value)
                    # another value, written sparsely, is authored
                    attr.Clear()
                    other = _other_value(attr, fallback)
                    getattr(schema, f"Create{name}Attr")(other, True)
                    self.assertTrue(attr.HasAuthoredValue())
                    self.assertEqual(list(attr.Get()) if attr.GetTypeName().isArray else attr.Get(), other)

    def test_relationships(self):
        for identifier, _, info, cls in self._schemas():
            schema = self._schema_object(identifier, info, cls)
            for prop in self._own_properties(identifier):
                if not isinstance(prop, Sdf.RelationshipSpec):
                    continue
                with self.subTest(prop.name, schema=identifier):
                    name = _api_name(prop.name)
                    self.assertEqual(getattr(schema, f"Get{name}Rel")().GetName(), prop.name)
                    rel = getattr(schema, f"Create{name}Rel")()
                    self.assertTrue(rel.SetTargets([Sdf.Path("/target")]))
                    self.assertEqual(getattr(schema, f"Get{name}Rel")().GetTargets(), [Sdf.Path("/target")])

    def test_tokens(self):
        tokens = {value for key, value in vars(newton_usd_schemas.Tokens).items() if not key.startswith("_")}
        for identifier, _, _, _ in self._schemas():
            with self.subTest(identifier):
                self.assertIn(identifier, tokens)
                for prop in GENERATED_SCHEMA.GetPrimAtPath(f"/{identifier}").properties:
                    self.assertIn(prop.name, tokens)
                    if isinstance(prop, Sdf.AttributeSpec) and prop.HasInfo("allowedTokens"):
                        self.assertTrue(set(prop.GetInfo("allowedTokens")).issubset(tokens), prop.name)

    def test_deprecations(self):
        # the deprecated schemas & properties warn where they're used, with their usdexDeprecated note, such as the replacement it names
        actuator = newton_usd_schemas.Actuator.Define(self.stage, "/Actuator").GetPrim()
        message = r"DCMotorClampingAPI is deprecated\. Use `NewtonEffortSpeedClampingAPI` instead, which defines the same clamp\."
        with self.assertWarnsRegex(DeprecationWarning, message) as caught:
            newton_usd_schemas.DCMotorClampingAPI.Apply(actuator)
        self.assertEqual(caught.filename, __file__)
        self.assertRegex(newton_usd_schemas.DCMotorClampingAPI.__deprecated__, message)
        for cls in (newton_usd_schemas.PDControlAPI, newton_usd_schemas.PIDControlAPI):
            schema = cls.Apply(newton_usd_schemas.Actuator.Define(self.stage, f"/{cls.__name__}").GetPrim())
            for method in ("GetConstEffortAttr", "CreateConstEffortAttr"):
                expected = rf"{cls.__name__}\.{method}\(\) is deprecated\. Use `newton:bias` instead\."
                with self.subTest(f"{cls.__name__}.{method}"), self.assertWarnsRegex(DeprecationWarning, expected):
                    getattr(schema, method)()
        kamino = newton_usd_schemas.KaminoSceneAPI.Apply(UsdPhysics.Scene.Define(self.stage, "/Scene").GetPrim())
        for method in ("GetKaminoPadmmComplementarityToleranceAttr", "CreateKaminoPadmmComplementarityToleranceAttr"):
            expected = rf"KaminoSceneAPI\.{method}\(\) is deprecated\. It has no effect, as the PADMM solver uses primal and dual residuals only\."
            with self.subTest(f"KaminoSceneAPI.{method}"), self.assertWarnsRegex(DeprecationWarning, expected):
                getattr(kamino, method)()
        # their replacements don't warn
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            newton_usd_schemas.EffortSpeedClampingAPI.Apply(actuator)
            newton_usd_schemas.PDControlAPI(self.stage.GetPrimAtPath("/PDControlAPI")).CreateBiasAttr()

    def test_headers(self):
        # in the repository rather than in the package, as only C++ projects use them
        include = PACKAGE.parent / "include"
        self.assertTrue((include / "newton_usd_schemas" / "tokens.h").is_file())
        headers = {path.name: path.read_text() for path in (include / "newton_usd_schemas").glob("*.h")}
        self.assertEqual(len(headers), len(self.types) + 1)
        for _, type_name, _, _ in self._schemas():
            with self.subTest(type_name):
                # a deprecated class is declared with its [[deprecated]] attribute on the line before its name
                self.assertTrue(any(re.search(rf"^class (\[\[deprecated[^\n]*\]\]\n)?{type_name} :", text, re.M) for text in headers.values()))
        # a schema named for an acronym sets its fileName, so that its header and module are not named e.g. mPMSceneAPI
        modules = [path.stem for path in (PACKAGE / "_impl").glob("*.py")]
        for name in [*(pathlib.Path(header).stem for header in headers), *modules]:
            with self.subTest(name):
                self.assertNotRegex(name, "^[a-z][A-Z]")


if __name__ == "__main__":
    unittest.main()
