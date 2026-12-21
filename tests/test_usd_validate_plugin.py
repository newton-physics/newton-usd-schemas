# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import importlib.util
import json
import pathlib
import unittest

import newton_usd_schemas  # noqa: F401
from newton_usd_schemas import validators
from newton_usd_schemas.validators._registration import validator_name

HAS_USD_VALIDATE = importlib.util.find_spec("usd_validate") is not None

if HAS_USD_VALIDATE:
    import usd_validate
    from usd_validate import CategoryRuleRegistry, ValidatorFixerProtocol

    from newton_usd_schemas.validators._usd_validate import (
        CollisionPipelineChecker,
        CurvesDeformableMaterialChecker,
        InertiaChecker,
        KaminoSccSolverChecker,
        MimicJointChecker,
        Plugin,
        PointsDeformableSimChecker,
        RenamedAPISchemasChecker,
        RenamedAttributesChecker,
        SdfCollisionChecker,
        SdfMaxResolutionChecker,
        SiteChecker,
    )

    # The validators that stand in for generic OpenUSD validators have no Newton rules, as the usd-validate rules that wrap
    # those OpenUSD validators already report their issues in the Basic category
    GENERIC_VALIDATOR_RULES = {
        validators.ATTRIBUTE_HARD_LIMITS_VALIDATOR: "UsdValidationAttributeHardLimitsChecker",
        validators.ATTRIBUTE_ALLOWED_TOKENS_VALIDATOR: "UsdValidationAttributeAllowedTokensChecker",
        validators.API_SCHEMA_APPLICABILITY_VALIDATOR: "UsdValidationAPISchemaApplicabilityChecker",
    }

    CATEGORIES = {
        "NewtonCollision": [SdfMaxResolutionChecker, SdfCollisionChecker, CollisionPipelineChecker],
        "NewtonDeformable": [PointsDeformableSimChecker, CurvesDeformableMaterialChecker],
        "NewtonJoints": [MimicJointChecker],
        "NewtonKamino": [KaminoSccSolverChecker],
        "NewtonMass": [InertiaChecker],
        "NewtonSite": [SiteChecker],
        "NewtonMigration": [RenamedAttributesChecker, RenamedAPISchemasChecker],
    }


@unittest.skipUnless(HAS_USD_VALIDATE, "usd-validate is not installed")
class TestUsdValidatePlugin(unittest.TestCase):
    def test_newton_categories(self):
        for category, rules in CATEGORIES.items():
            with self.subTest(category=category):
                self.assertEqual(CategoryRuleRegistry().get_rules(category), rules)

    def test_rule_for_every_validator(self):
        """Run every validator declared in the validators' plugInfo.json through exactly one rule.

        A validator that stands in for a generic OpenUSD validator is run by the usd-validate rule that wraps the OpenUSD
        validator, and the others by a Newton rule.
        """
        plug_info = json.loads((pathlib.Path(validators.__file__).parent / "plugInfo.json").read_text())
        names = [validator_name(name) for name in plug_info["Plugins"][0]["Info"]["Validators"] if name != "keywords"]
        newton_rules = [rule.validator_name() for _, rule in Plugin.rules]
        self.assertCountEqual(newton_rules + list(GENERIC_VALIDATOR_RULES), names)

    def test_fixers_match_protocol(self):
        """Declare every rule's fixers with the attributes usd-validate reads from them."""
        for _, rule in Plugin.rules:
            for fixer in rule.fixers:
                with self.subTest(rule=rule.__name__, fixer=fixer.name):
                    self.assertIsInstance(fixer, ValidatorFixerProtocol)

    def test_generic_rules_are_basic(self):
        basic = CategoryRuleRegistry().get_rules("Basic")
        for name in GENERIC_VALIDATOR_RULES.values():
            with self.subTest(rule=name):
                self.assertIn(getattr(usd_validate, name), basic)

    def test_shutdown_and_startup(self):
        plugin = Plugin()
        plugin.on_shutdown()
        for category in CATEGORIES:
            self.assertEqual(CategoryRuleRegistry().get_rules(category), [])
        plugin.on_startup()
        for category, rules in CATEGORIES.items():
            self.assertEqual(CategoryRuleRegistry().get_rules(category), rules)


if __name__ == "__main__":
    unittest.main()
