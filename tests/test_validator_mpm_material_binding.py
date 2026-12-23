# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import pathlib
import unittest

from pxr import Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, Vt
from validator_test_case import SUPPORTS_PYTHON_VALIDATORS, ValidatorTestCase

from newton_usd_schemas import MPMMaterialAPI, PointsDeformableSimAPI, Tokens, validators

if SUPPORTS_PYTHON_VALIDATORS:
    from pxr import UsdValidation

MATERIAL = "MpmBoundMaterialMissingAPI"
PHYSICS = "physics"
BINDING = "material:binding:physics"


class TestMpmMaterialBindingValidator(ValidatorTestCase):
    validator_name = validators.MPM_MATERIAL_BINDING_VALIDATOR

    def setUp(self):
        super().setUp()
        self.parent = UsdGeom.Xform.Define(self.stage, "/World").GetPrim()
        self.points = UsdGeom.Points.Define(self.stage, "/World/Points").GetPrim()
        PointsDeformableSimAPI.Apply(self.points)
        self.material = UsdShade.Material.Define(self.stage, "/World/Material")

    def bind(self, prim: Usd.Prim, material: UsdShade.Material | None = None, purpose: str = PHYSICS) -> None:
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(material or self.material, materialPurpose=purpose)

    def define_subset(self, element_type: str = UsdGeom.Tokens.point) -> Usd.Prim:
        api = UsdShade.MaterialBindingAPI.Apply(self.points)
        return api.CreateMaterialBindSubset("Subset", Vt.IntArray([0]), element_type).GetPrim()

    def test_unbound(self):
        self.assertEqual(self.validate(self.points), [])

    def test_mpm_material(self):
        MPMMaterialAPI.Apply(self.material.GetPrim())
        self.bind(self.points)
        self.assertEqual(self.validate(self.points), [])

    def test_physics_material(self):
        UsdPhysics.MaterialAPI.Apply(self.material.GetPrim())
        self.bind(self.points)
        self.assertEqual(self.validate(self.points), [])

    def test_volume_deformable_material(self):
        """Accept PhysicsVolumeDeformableMaterialAPI, which OpenUSD does not define yet."""
        self.material.GetPrim().AddAppliedSchema("PhysicsVolumeDeformableMaterialAPI")
        self.bind(self.points)
        self.assertEqual(self.validate(self.points), [])

    def test_material_without_api(self):
        self.bind(self.points)
        self.assertEqual(self.validate(self.points), [(MATERIAL, self.points.GetPath().AppendProperty(BINDING))])

    def test_material_with_other_api(self):
        self.material.GetPrim().AddAppliedSchema("PhysicsSurfaceDeformableMaterialAPI")
        self.bind(self.points)
        self.assertEqual(self.validate(self.points), [(MATERIAL, self.points.GetPath().AppendProperty(BINDING))])

    def test_inherited_binding(self):
        self.bind(self.parent)
        self.assertEqual(self.validate(self.points), [(MATERIAL, self.parent.GetPath().AppendProperty(BINDING))])

    def test_collection_binding(self):
        collection = Usd.CollectionAPI.Apply(self.parent, "particles")
        collection.CreateIncludesRel().AddTarget(self.points.GetPath())
        api = UsdShade.MaterialBindingAPI.Apply(self.parent)
        api.Bind(collection, self.material, "sand", materialPurpose=PHYSICS)
        expected = self.parent.GetPath().AppendProperty("material:binding:collection:physics:sand")
        self.assertEqual(self.validate(self.points), [(MATERIAL, expected)])

    def test_all_purpose_binding(self):
        """Ignore an all-purpose binding, which only selects a render material."""
        self.bind(self.points, purpose=UsdShade.Tokens.allPurpose)
        self.assertEqual(self.validate(self.points), [])

    def test_all_purpose_collection_binding(self):
        """Ignore an all-purpose collection binding, also when it is named after the physics purpose."""
        collection = Usd.CollectionAPI.Apply(self.parent, "particles")
        collection.CreateIncludesRel().AddTarget(self.points.GetPath())
        UsdShade.MaterialBindingAPI.Apply(self.parent).Bind(collection, self.material, PHYSICS)
        self.assertEqual(self.validate(self.points), [])

    def test_missing_material(self):
        UsdShade.MaterialBindingAPI.Apply(self.points)
        self.points.CreateRelationship(BINDING).SetTargets([Sdf.Path("/World/Missing")])
        self.assertEqual(self.validate(self.points), [])

    def test_subset(self):
        """Report a material bound to some of the points."""
        subset = self.define_subset()
        self.bind(subset)
        self.assertEqual(self.validate(self.points), [(MATERIAL, subset.GetPath().AppendProperty(BINDING))])
        MPMMaterialAPI.Apply(self.material.GetPrim())
        self.assertEqual(self.validate(self.points), [])

    def test_points_and_subset(self):
        subset = self.define_subset()
        self.bind(self.points)
        self.bind(subset)
        expected = [(MATERIAL, prim.GetPath().AppendProperty(BINDING)) for prim in (self.points, subset)]
        self.assertEqual(self.validate(self.points), expected)

    def test_subset_without_physics_binding(self):
        self.define_subset()
        self.assertEqual(self.validate(self.points), [])

    def test_subset_all_purpose_binding(self):
        self.bind(self.define_subset(), purpose=UsdShade.Tokens.allPurpose)
        self.assertEqual(self.validate(self.points), [])

    def test_subset_of_other_elements(self):
        """Ignore a subset that is not of points, which breaks a generic requirement of subsets instead."""
        self.bind(self.define_subset(UsdGeom.Tokens.face))
        self.assertEqual(self.validate(self.points), [])

    def author_body(self, prim: Usd.Prim, enabled: bool | None = None) -> Usd.Attribute:
        """Author the proposed deformable body API, which OpenUSD does not define yet."""
        prim.AddAppliedSchema("PhysicsDeformableBodyAPI")
        attr = prim.CreateAttribute("physics:bodyEnabled", Sdf.ValueTypeNames.Bool)
        if enabled is not None:
            attr.Set(enabled)
        return attr

    def test_disabled_body(self):
        """Ignore the materials of a disabled body, which is not simulated, on the points or on their parent."""
        subset = self.define_subset()
        self.bind(self.points)
        self.bind(subset)
        for prim in (self.parent, self.points):
            with self.subTest(prim=prim.GetPath()):
                enabled = self.author_body(prim, False)
                self.assertEqual(self.validate(self.points), [])
                enabled.Set(True)
                self.assertEqual(len(self.validate(self.points)), 2)

    def test_body_enabled_by_default(self):
        self.bind(self.points)
        enabled = self.author_body(self.points)
        self.assertEqual(len(self.validate(self.points)), 1)
        enabled.Block()
        self.assertEqual(len(self.validate(self.points)), 1)

    def test_disabled_body_that_does_not_govern_the_points(self):
        """Only a body on the points, or else on their direct parent, governs them."""
        self.bind(self.points)
        self.author_body(self.parent, False)
        self.author_body(self.points, True)
        self.assertEqual(len(self.validate(self.points)), 1)

        group = UsdGeom.Xform.Define(self.stage, "/World/Group")
        points = UsdGeom.Points.Define(self.stage, group.GetPath().AppendChild("Points")).GetPrim()
        PointsDeformableSimAPI.Apply(points)
        self.bind(points)
        self.assertEqual(len(self.validate(points)), 1)

    def test_body_enabled_requires_api(self):
        """Ignore physics:bodyEnabled on a prim without PhysicsDeformableBodyAPI."""
        self.bind(self.points)
        self.points.CreateAttribute("physics:bodyEnabled", Sdf.ValueTypeNames.Bool).Set(False)
        self.assertEqual(len(self.validate(self.points)), 1)

    def test_sand_fixture(self):
        fixture = pathlib.Path(__file__).parent / "assets" / "sand.usda"
        stage = Usd.Stage.Open(fixture.as_posix())
        self.assertEqual(self.validate(stage.GetPrimAtPath("/World/Sand")), [])

    def test_message(self):
        self.bind(self.points)
        (finding,) = self.validator.Validate(self.points)
        self.assertEqual(finding.GetType(), UsdValidation.ValidationErrorType.Error)
        self.assertEqual(finding.GetFixersByErrorName(), [])
        apis = [Tokens.NewtonMPMMaterialAPI, "PhysicsMaterialAPI", "PhysicsVolumeDeformableMaterialAPI"]
        for text in [BINDING, "</World/Points>", "</World/Material>", *apis]:
            self.assertIn(text, finding.GetMessage())

    def test_requires_api(self):
        """Ignore Points without NewtonPointsDeformableSimAPI."""
        points = UsdGeom.Points.Define(self.stage, "/World/Other").GetPrim()
        self.bind(points)
        self.assertEqual(self.validate(points), [])

    def test_requires_points(self):
        """Ignore a prim that is not Points, which NewtonPointsDeformableSimAPI cannot be applied to."""
        mesh = UsdGeom.Mesh.Define(self.stage, "/World/Mesh").GetPrim()
        mesh.AddAppliedSchema(Tokens.NewtonPointsDeformableSimAPI)
        self.bind(mesh)
        self.assertEqual(self.validate(mesh), [])

    def test_selected_by_keywords(self):
        self.bind(self.points)
        for keyword in ["NewtonPointsDeformableSimAPI", "NewtonMPM", "NewtonValidators"]:
            with self.subTest(keyword=keyword):
                self.assertIn(MATERIAL, self.validate_with_keywords(keyword))


if __name__ == "__main__":
    unittest.main()
