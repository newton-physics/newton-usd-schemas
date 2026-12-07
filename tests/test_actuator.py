# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest

from pxr import Plug, Sdf, Usd, UsdGeom

import newton_usd_schemas  # noqa: F401

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


class TestNewtonActuator(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_typed_schema_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsActuator")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsActuator")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsActuator")
        self.assertEqual(schema_type, "NewtonActuator")

    def test_prim_is_actuator(self):
        self.assertEqual(self.prim.GetTypeName(), "NewtonActuator")
        self.assertTrue(self.prim.IsValid())
        self.assertTrue(self.prim.HasRelationship("newton:targets"))
        self.assertFalse(self.prim.HasRelationship("newton:powerSupply"))

    def test_targets_relationship(self):
        rel = self.prim.GetRelationship("newton:targets")
        self.assertFalse(rel.HasAuthoredTargets())
        rel.SetTargets([Sdf.Path("/World/Joint")])
        targets = rel.GetTargets()
        self.assertEqual(len(targets), 1)
        self.assertEqual(str(targets[0]), "/World/Joint")

    def test_not_imageable(self):
        # Actuators carry a control law bound to a joint; they have no extent and are
        # never rendered, so they derive from UsdTyped rather than UsdGeomImageable.
        self.assertFalse(self.prim.IsA(UsdGeom.Imageable))

        # The prim definition must not advertise Imageable properties it does not have.
        definition = Usd.SchemaRegistry().FindConcretePrimDefinition("NewtonActuator")
        self.assertIsNotNone(definition)
        self.assertEqual(sorted(definition.GetPropertyNames()), ["newton:targets"])

    def test_bbox_cache_skips_actuator(self):
        # Regression test: when NewtonActuator declared UsdGeomImageable as its base
        # without baking in the inherited visibility/purpose/proxyPrim properties,
        # UsdGeom.BBoxCache treated the prim as Imageable and then failed to read its
        # visibility attribute, raising from _GetOrCreateVisibilityQuery.
        root = self.stage.DefinePrim("/World", "Xform")
        self.stage.DefinePrim("/World/Actuator", "NewtonActuator")
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_])
        bound = cache.ComputeWorldBound(root)
        self.assertTrue(bound.GetRange().IsEmpty())


class TestNewtonPowerSupply(unittest.TestCase):
    def test_typed_schema_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsPowerSupply")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsPowerSupply")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsPowerSupply")
        self.assertEqual(schema_type, "NewtonPowerSupply")

    def test_abstract(self):
        self.assertEqual(Usd.SchemaRegistry().GetSchemaKind("NewtonPowerSupply"), Usd.SchemaKind.AbstractTyped)
        self.assertIsNone(Usd.SchemaRegistry().FindConcretePrimDefinition("NewtonPowerSupply"))


class TestNewtonDCSource(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Source", "NewtonDCSource")

    def test_typed_schema_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsDCSource")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsDCSource")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsDCSource")
        self.assertEqual(schema_type, "NewtonDCSource")

    def test_prim_is_power_supply(self):
        self.assertEqual(self.prim.GetTypeName(), "NewtonDCSource")
        self.assertTrue(self.prim.IsValid())
        self.assertTrue(self.prim.IsA("NewtonPowerSupply"))

    def test_not_imageable(self):
        self.assertFalse(self.prim.IsA(UsdGeom.Imageable))
        definition = Usd.SchemaRegistry().FindConcretePrimDefinition("NewtonDCSource")
        self.assertIsNotNone(definition)
        self.assertEqual(
            sorted(definition.GetPropertyNames()),
            ["newton:busTimeConstant", "newton:nominalVoltage", "newton:resistance"],
        )

    def test_bbox_cache_skips_source(self):
        root = self.stage.DefinePrim("/World", "Xform")
        self.stage.DefinePrim("/World/Source", "NewtonDCSource")
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_])
        self.assertTrue(cache.ComputeWorldBound(root).GetRange().IsEmpty())

    def test_nominal_voltage(self):
        attr = self.prim.GetAttribute("newton:nominalVoltage")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set(12.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 12.0, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_resistance(self):
        attr = self.prim.GetAttribute("newton:resistance")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(0.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_bus_time_constant(self):
        attr = self.prim.GetAttribute("newton:busTimeConstant")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(0.02))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.02, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_min_voltage_removed(self):
        self.assertFalse(self.prim.HasAttribute("newton:minVoltage"))


class TestNewtonBattery(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Battery", "NewtonBattery")

    def test_typed_schema_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsBattery")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsBattery")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsBattery")
        self.assertEqual(schema_type, "NewtonBattery")

    def test_prim_is_power_supply(self):
        self.assertEqual(self.prim.GetTypeName(), "NewtonBattery")
        self.assertTrue(self.prim.IsValid())
        self.assertTrue(self.prim.IsA("NewtonPowerSupply"))

    def test_not_imageable(self):
        self.assertFalse(self.prim.IsA(UsdGeom.Imageable))
        definition = Usd.SchemaRegistry().FindConcretePrimDefinition("NewtonBattery")
        self.assertIsNotNone(definition)
        self.assertEqual(
            sorted(definition.GetPropertyNames()),
            [
                "newton:capacity",
                "newton:coulombicEfficiency",
                "newton:initialStateOfCharge",
                "newton:maxChargeCurrent",
                "newton:maxVoltage",
                "newton:minVoltage",
                "newton:openCircuitVoltage",
                "newton:polarizationResistance",
                "newton:polarizationTimeConstant",
                "newton:resistance",
                "newton:stateOfChargeBreakpoints",
            ],
        )

    def test_bbox_cache_skips_battery(self):
        root = self.stage.DefinePrim("/World", "Xform")
        self.stage.DefinePrim("/World/Battery", "NewtonBattery")
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_])
        self.assertTrue(cache.ComputeWorldBound(root).GetRange().IsEmpty())

    def test_capacity(self):
        attr = self.prim.GetAttribute("newton:capacity")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set(7200.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 7200.0, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_open_circuit_voltage(self):
        attr = self.prim.GetAttribute("newton:openCircuitVoltage")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set([18.0, 22.5, 25.0]))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [18.0, 22.5, 25.0])

    def test_state_of_charge_breakpoints(self):
        attr = self.prim.GetAttribute("newton:stateOfChargeBreakpoints")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set([0.0, 0.25, 1.0]))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [0.0, 0.25, 1.0])

    def test_resistance(self):
        attr = self.prim.GetAttribute("newton:resistance")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(0.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_polarization_resistance(self):
        attr = self.prim.GetAttribute("newton:polarizationResistance")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [])

        self.assertTrue(attr.Set([0.25, 0.5]))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [0.25, 0.5])

    def test_polarization_time_constant(self):
        attr = self.prim.GetAttribute("newton:polarizationTimeConstant")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [])

        self.assertTrue(attr.Set([10.0, 200.0]))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [10.0, 200.0])

    def test_coulombic_efficiency(self):
        attr = self.prim.GetAttribute("newton:coulombicEfficiency")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0)

        self.assertTrue(attr.Set(0.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_min_voltage(self):
        attr = self.prim.GetAttribute("newton:minVoltage")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(18.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 18.0, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_max_voltage(self):
        attr = self.prim.GetAttribute("newton:maxVoltage")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        self.assertTrue(attr.Set(25.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 25.5, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_max_charge_current(self):
        attr = self.prim.GetAttribute("newton:maxChargeCurrent")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        self.assertTrue(attr.Set(4.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 4.0, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_initial_state_of_charge(self):
        attr = self.prim.GetAttribute("newton:initialStateOfCharge")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0)

        self.assertTrue(attr.Set(0.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)


class TestNewtonActuatorDelayAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsActuatorDelayAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsActuatorDelayAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsActuatorDelayAPI")
        self.assertEqual(schema_type, "NewtonActuatorDelayAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonActuatorDelayAPI"))
        self.prim.ApplyAPI("NewtonActuatorDelayAPI")
        self.assertTrue(self.prim.HasAPI("NewtonActuatorDelayAPI"))
        self.assertTrue(self.prim.HasAttribute("newton:delaySteps"))

    def test_delay_steps(self):
        self.prim.ApplyAPI("NewtonActuatorDelayAPI")
        attr = self.prim.GetAttribute("newton:delaySteps")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 1)

        attr.Set(0)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), 0)

        attr.Set(5)
        self.assertEqual(attr.Get(), 5)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertEqual(hard.GetMinimum(), 0)
            self.assertIsNone(hard.GetMaximum())

    def test_api_limitations(self):
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonActuatorDelayAPI"))


class TestNewtonActuatorControlBaseAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsActuatorControlBaseAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsActuatorControlBaseAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsActuatorControlBaseAPI")
        self.assertEqual(schema_type, "NewtonActuatorControlBaseAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonActuatorControlBaseAPI"))
        self.prim.ApplyAPI("NewtonActuatorControlBaseAPI")
        self.assertTrue(self.prim.HasAPI("NewtonActuatorControlBaseAPI"))

    def test_output_space(self):
        self.assertFalse(self.prim.HasAttribute("newton:outputSpace"))

        self.prim.ApplyAPI("NewtonActuatorControlBaseAPI")
        attr = self.prim.GetAttribute("newton:outputSpace")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), "effort")
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {"effort", "duty"})

        self.assertTrue(attr.Set("duty"))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), "duty")

    def test_api_limitations(self):
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonActuatorControlBaseAPI"))


class TestNewtonPDControlAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsPDControlAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsPDControlAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsPDControlAPI")
        self.assertEqual(schema_type, "NewtonPDControlAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonPDControlAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonActuatorControlBaseAPI"))
        self.prim.ApplyAPI("NewtonPDControlAPI")
        self.assertTrue(self.prim.HasAPI("NewtonPDControlAPI"))
        self.assertTrue(self.prim.HasAPI("NewtonActuatorControlBaseAPI"))
        self.assertTrue(self.prim.HasAttribute("newton:bias"))
        self.assertTrue(self.prim.HasAttribute("newton:kp"))
        self.assertTrue(self.prim.HasAttribute("newton:kd"))

    def test_bias(self):
        self.assertFalse(self.prim.HasAttribute("newton:bias"))

        self.prim.ApplyAPI("NewtonPDControlAPI")
        attr = self.prim.GetAttribute("newton:bias")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(-0.25))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), -0.25)

    def test_const_effort(self):
        self.assertFalse(self.prim.HasAttribute("newton:constEffort"))

        self.prim.ApplyAPI("NewtonPDControlAPI")
        attr = self.prim.GetAttribute("newton:constEffort")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(1.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.5)

    def test_kp(self):
        self.prim.ApplyAPI("NewtonPDControlAPI")
        attr = self.prim.GetAttribute("newton:kp")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        attr.Set(50.0)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 50.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_kd(self):
        self.prim.ApplyAPI("NewtonPDControlAPI")
        attr = self.prim.GetAttribute("newton:kd")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        attr.Set(5.0)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 5.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_output_space(self):
        self.assertFalse(self.prim.HasAttribute("newton:outputSpace"))

        self.prim.ApplyAPI("NewtonPDControlAPI")
        attr = self.prim.GetAttribute("newton:outputSpace")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), "effort")
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {"effort", "duty"})

        self.assertTrue(attr.Set("duty"))
        self.assertEqual(attr.Get(), "duty")


class TestNewtonPIDControlAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsPIDControlAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsPIDControlAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsPIDControlAPI")
        self.assertEqual(schema_type, "NewtonPIDControlAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonPIDControlAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonActuatorControlBaseAPI"))
        self.prim.ApplyAPI("NewtonPIDControlAPI")
        self.assertTrue(self.prim.HasAPI("NewtonPIDControlAPI"))
        self.assertTrue(self.prim.HasAPI("NewtonActuatorControlBaseAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonPDControlAPI"))
        self.assertTrue(self.prim.HasAttribute("newton:bias"))
        self.assertTrue(self.prim.HasAttribute("newton:kp"))
        self.assertTrue(self.prim.HasAttribute("newton:kd"))
        self.assertTrue(self.prim.HasAttribute("newton:ki"))
        self.assertTrue(self.prim.HasAttribute("newton:integralMax"))

    def test_bias(self):
        self.assertFalse(self.prim.HasAttribute("newton:bias"))

        self.prim.ApplyAPI("NewtonPIDControlAPI")
        attr = self.prim.GetAttribute("newton:bias")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(-0.25))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), -0.25)

    def test_const_effort(self):
        self.assertFalse(self.prim.HasAttribute("newton:constEffort"))

        self.prim.ApplyAPI("NewtonPIDControlAPI")
        attr = self.prim.GetAttribute("newton:constEffort")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(1.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.5)

    def test_kp(self):
        self.assertFalse(self.prim.HasAttribute("newton:kp"))

        self.prim.ApplyAPI("NewtonPIDControlAPI")
        attr = self.prim.GetAttribute("newton:kp")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        attr.Set(50.0)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 50.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_kd(self):
        self.assertFalse(self.prim.HasAttribute("newton:kd"))

        self.prim.ApplyAPI("NewtonPIDControlAPI")
        attr = self.prim.GetAttribute("newton:kd")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        attr.Set(5.0)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 5.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_ki(self):
        self.prim.ApplyAPI("NewtonPIDControlAPI")
        attr = self.prim.GetAttribute("newton:ki")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        attr.Set(10.0)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 10.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_integral_max(self):
        self.prim.ApplyAPI("NewtonPIDControlAPI")
        attr = self.prim.GetAttribute("newton:integralMax")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        attr.Set(100.0)
        self.assertAlmostEqual(attr.Get(), 100.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_output_space(self):
        self.assertFalse(self.prim.HasAttribute("newton:outputSpace"))

        self.prim.ApplyAPI("NewtonPIDControlAPI")
        attr = self.prim.GetAttribute("newton:outputSpace")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), "effort")
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {"effort", "duty"})

        self.assertTrue(attr.Set("duty"))
        self.assertEqual(attr.Get(), "duty")


class TestNewtonNeuralControlAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsNeuralControlAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsNeuralControlAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsNeuralControlAPI")
        self.assertEqual(schema_type, "NewtonNeuralControlAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonNeuralControlAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonActuatorControlBaseAPI"))
        self.prim.ApplyAPI("NewtonNeuralControlAPI")
        self.assertTrue(self.prim.HasAPI("NewtonNeuralControlAPI"))
        self.assertTrue(self.prim.HasAPI("NewtonActuatorControlBaseAPI"))
        self.assertTrue(self.prim.HasAttribute("newton:modelPath"))

    def test_model_path(self):
        self.prim.ApplyAPI("NewtonNeuralControlAPI")
        attr = self.prim.GetAttribute("newton:modelPath")
        self.assertFalse(attr.HasAuthoredValue())

        attr.Set("path/to/model.pt")
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get().path, "path/to/model.pt")

    def test_api_limitations(self):
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonNeuralControlAPI"))

    def test_output_space(self):
        self.assertFalse(self.prim.HasAttribute("newton:outputSpace"))

        self.prim.ApplyAPI("NewtonNeuralControlAPI")
        attr = self.prim.GetAttribute("newton:outputSpace")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), "effort")
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {"effort", "duty"})

        self.assertTrue(attr.Set("duty"))
        self.assertEqual(attr.Get(), "duty")


class TestNewtonActuatorClampingBaseAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsActuatorClampingBaseAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsActuatorClampingBaseAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsActuatorClampingBaseAPI")
        self.assertEqual(schema_type, "NewtonActuatorClampingBaseAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.prim.ApplyAPI("NewtonActuatorClampingBaseAPI")
        self.assertTrue(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.assertEqual(Usd.SchemaRegistry().FindAppliedAPIPrimDefinition("NewtonActuatorClampingBaseAPI").GetPropertyNames(), [])

    def test_api_limitations(self):
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonActuatorClampingBaseAPI"))


class TestNewtonMaxEffortClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsMaxEffortClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsMaxEffortClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsMaxEffortClampingAPI")
        self.assertEqual(schema_type, "NewtonMaxEffortClampingAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonMaxEffortClampingAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.prim.ApplyAPI("NewtonMaxEffortClampingAPI")
        self.assertTrue(self.prim.HasAPI("NewtonMaxEffortClampingAPI"))
        self.assertTrue(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        self.assertTrue(self.prim.HasAttribute("newton:maxEffort"))

    def test_max_effort(self):
        self.prim.ApplyAPI("NewtonMaxEffortClampingAPI")
        attr = self.prim.GetAttribute("newton:maxEffort")
        self.assertIsNotNone(attr)
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        attr.Set(100.0)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 100.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_api_limitations(self):
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonMaxEffortClampingAPI"))


class TestNewtonEffortSpeedClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsEffortSpeedClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsEffortSpeedClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsEffortSpeedClampingAPI")
        self.assertEqual(schema_type, "NewtonEffortSpeedClampingAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonEffortSpeedClampingAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.prim.ApplyAPI("NewtonEffortSpeedClampingAPI")
        self.assertTrue(self.prim.HasAPI("NewtonEffortSpeedClampingAPI"))
        self.assertTrue(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        self.assertFalse(self.prim.HasAPI("NewtonMaxEffortClampingAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonDCMotorClampingAPI"))
        self.assertTrue(self.prim.HasAttribute("newton:maxMotorEffort"))
        self.assertTrue(self.prim.HasAttribute("newton:saturationEffort"))
        self.assertTrue(self.prim.HasAttribute("newton:velocityLimit"))

    def test_max_motor_effort(self):
        self.assertFalse(self.prim.HasAttribute("newton:maxMotorEffort"))

        self.prim.ApplyAPI("NewtonEffortSpeedClampingAPI")
        attr = self.prim.GetAttribute("newton:maxMotorEffort")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        self.assertTrue(attr.Set(100.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 100.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_saturation_effort(self):
        self.assertFalse(self.prim.HasAttribute("newton:saturationEffort"))

        self.prim.ApplyAPI("NewtonEffortSpeedClampingAPI")
        attr = self.prim.GetAttribute("newton:saturationEffort")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        self.assertTrue(attr.Set(10.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 10.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_velocity_limit(self):
        self.assertFalse(self.prim.HasAttribute("newton:velocityLimit"))

        self.prim.ApplyAPI("NewtonEffortSpeedClampingAPI")
        attr = self.prim.GetAttribute("newton:velocityLimit")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        attr.Set(30.0)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 30.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_same_properties_as_deprecated_dc_motor_clamping(self):
        registry = Usd.SchemaRegistry()
        new = registry.FindAppliedAPIPrimDefinition("NewtonEffortSpeedClampingAPI")
        old = registry.FindAppliedAPIPrimDefinition("NewtonDCMotorClampingAPI")
        self.assertEqual(sorted(new.GetPropertyNames()), sorted(old.GetPropertyNames()))
        for name in new.GetPropertyNames():
            new_attr = new.GetAttributeDefinition(name)
            old_attr = old.GetAttributeDefinition(name)
            self.assertEqual(new_attr.GetTypeName(), old_attr.GetTypeName(), name)
            self.assertEqual(new_attr.GetFallbackValue(), old_attr.GetFallbackValue(), name)
            self.assertEqual(new_attr.GetVariability(), old_attr.GetVariability(), name)
            self.assertEqual(new_attr.GetMetadata("limits"), old_attr.GetMetadata("limits"), name)

    def test_api_limitations(self):
        self.assertTrue(self.prim.CanApplyAPI("NewtonEffortSpeedClampingAPI"))
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonEffortSpeedClampingAPI"))


class TestNewtonDCMotorClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsDCMotorClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsDCMotorClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsDCMotorClampingAPI")
        self.assertEqual(schema_type, "NewtonDCMotorClampingAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonDCMotorClampingAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.prim.ApplyAPI("NewtonDCMotorClampingAPI")
        self.assertTrue(self.prim.HasAPI("NewtonDCMotorClampingAPI"))
        self.assertTrue(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        self.assertFalse(self.prim.HasAPI("NewtonMaxEffortClampingAPI"))
        self.assertTrue(self.prim.HasAttribute("newton:maxMotorEffort"))
        self.assertTrue(self.prim.HasAttribute("newton:saturationEffort"))
        self.assertTrue(self.prim.HasAttribute("newton:velocityLimit"))

    def test_max_motor_effort(self):
        self.prim.ApplyAPI("NewtonDCMotorClampingAPI")
        attr = self.prim.GetAttribute("newton:maxMotorEffort")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        attr.Set(100.0)
        self.assertAlmostEqual(attr.Get(), 100.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_saturation_effort(self):
        self.prim.ApplyAPI("NewtonDCMotorClampingAPI")
        attr = self.prim.GetAttribute("newton:saturationEffort")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        attr.Set(10.0)
        self.assertAlmostEqual(attr.Get(), 10.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_velocity_limit(self):
        self.prim.ApplyAPI("NewtonDCMotorClampingAPI")
        attr = self.prim.GetAttribute("newton:velocityLimit")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), math.inf)

        attr.Set(30.0)
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 30.0)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_api_limitations(self):
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonDCMotorClampingAPI"))


class TestNewtonPositionBasedClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsPositionBasedClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsPositionBasedClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsPositionBasedClampingAPI")
        self.assertEqual(schema_type, "NewtonPositionBasedClampingAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonPositionBasedClampingAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.prim.ApplyAPI("NewtonPositionBasedClampingAPI")
        self.assertTrue(self.prim.HasAPI("NewtonPositionBasedClampingAPI"))
        self.assertTrue(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        self.assertTrue(self.prim.HasAttribute("newton:lookupPositions"))
        self.assertTrue(self.prim.HasAttribute("newton:lookupEfforts"))

    def test_lookup_positions(self):
        self.prim.ApplyAPI("NewtonPositionBasedClampingAPI")
        attr = self.prim.GetAttribute("newton:lookupPositions")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [])

        attr.Set([0.0, 45.0, 90.0])
        self.assertEqual(attr.Get(), [0.0, 45.0, 90.0])

    def test_lookup_efforts(self):
        self.prim.ApplyAPI("NewtonPositionBasedClampingAPI")
        attr = self.prim.GetAttribute("newton:lookupEfforts")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [])

        attr.Set([100.0, 80.0, 50.0])
        self.assertEqual(attr.Get(), [100.0, 80.0, 50.0])

    def test_api_limitations(self):
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonPositionBasedClampingAPI"))


class TestNewtonCurrentDutyClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsCurrentDutyClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsCurrentDutyClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsCurrentDutyClampingAPI")
        self.assertEqual(schema_type, "NewtonCurrentDutyClampingAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonCurrentDutyClampingAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.prim.ApplyAPI("NewtonCurrentDutyClampingAPI")
        self.assertTrue(self.prim.HasAPI("NewtonCurrentDutyClampingAPI"))
        self.assertTrue(self.prim.HasAPI("NewtonActuatorClampingBaseAPI"))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        for name in ("maxCurrent", "maxDuty", "ktEstimate", "resistanceEstimate", "voltageSource", "voltageEstimate", "minVoltageEstimate"):
            self.assertTrue(self.prim.HasAttribute(f"newton:{name}"), name)
        for name in ("nominalVoltage", "minVoltage"):
            self.assertFalse(self.prim.HasAttribute(f"newton:{name}"), name)

    def test_max_current(self):
        self.assertFalse(self.prim.HasAttribute("newton:maxCurrent"))

        self.prim.ApplyAPI("NewtonCurrentDutyClampingAPI")
        attr = self.prim.GetAttribute("newton:maxCurrent")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(1.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.5, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_max_duty(self):
        self.assertFalse(self.prim.HasAttribute("newton:maxDuty"))

        self.prim.ApplyAPI("NewtonCurrentDutyClampingAPI")
        attr = self.prim.GetAttribute("newton:maxDuty")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0)

        self.assertTrue(attr.Set(0.9))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.9, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertAlmostEqual(hard.GetMaximum(), 1.0)

    def test_kt_estimate(self):
        self.assertFalse(self.prim.HasAttribute("newton:ktEstimate"))

        self.prim.ApplyAPI("NewtonCurrentDutyClampingAPI")
        attr = self.prim.GetAttribute("newton:ktEstimate")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set(0.6))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.6, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_resistance_estimate(self):
        self.assertFalse(self.prim.HasAttribute("newton:resistanceEstimate"))

        self.prim.ApplyAPI("NewtonCurrentDutyClampingAPI")
        attr = self.prim.GetAttribute("newton:resistanceEstimate")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set(2.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 2.5, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_voltage_source(self):
        self.assertFalse(self.prim.HasAttribute("newton:voltageSource"))

        self.prim.ApplyAPI("NewtonCurrentDutyClampingAPI")
        attr = self.prim.GetAttribute("newton:voltageSource")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), "input")
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {"input", "nominal"})

        self.assertTrue(attr.Set("nominal"))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), "nominal")

    def test_voltage_estimate(self):
        self.assertFalse(self.prim.HasAttribute("newton:voltageEstimate"))

        self.prim.ApplyAPI("NewtonCurrentDutyClampingAPI")
        attr = self.prim.GetAttribute("newton:voltageEstimate")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set(12.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 12.0, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_min_voltage_estimate(self):
        self.assertFalse(self.prim.HasAttribute("newton:minVoltageEstimate"))

        self.prim.ApplyAPI("NewtonCurrentDutyClampingAPI")
        attr = self.prim.GetAttribute("newton:minVoltageEstimate")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.0e-6)

        self.assertTrue(attr.Set(0.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.5, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_api_limitations(self):
        self.assertTrue(self.prim.CanApplyAPI("NewtonCurrentDutyClampingAPI"))
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonCurrentDutyClampingAPI"))


class TestNewtonActuatorMotorBaseAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsActuatorMotorBaseAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsActuatorMotorBaseAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsActuatorMotorBaseAPI")
        self.assertEqual(schema_type, "NewtonActuatorMotorBaseAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonActuatorMotorBaseAPI"))
        self.prim.ApplyAPI("NewtonActuatorMotorBaseAPI")
        self.assertTrue(self.prim.HasAPI("NewtonActuatorMotorBaseAPI"))
        self.assertEqual(Usd.SchemaRegistry().FindAppliedAPIPrimDefinition("NewtonActuatorMotorBaseAPI").GetPropertyNames(), [])

    def test_api_limitations(self):
        self.assertTrue(self.prim.CanApplyAPI("NewtonActuatorMotorBaseAPI"))
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonActuatorMotorBaseAPI"))


class TestNewtonDCMotorAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = self.stage.DefinePrim("/Actuator", "NewtonActuator")

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPhysicsDCMotorAPI")
        self.assertEqual(plug_type.typeName, "NewtonPhysicsDCMotorAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPhysicsDCMotorAPI")
        self.assertEqual(schema_type, "NewtonDCMotorAPI")

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI("NewtonDCMotorAPI"))
        self.assertFalse(self.prim.HasAPI("NewtonActuatorMotorBaseAPI"))
        self.prim.ApplyAPI("NewtonDCMotorAPI")
        self.assertTrue(self.prim.HasAPI("NewtonDCMotorAPI"))
        self.assertTrue(self.prim.HasAPI("NewtonActuatorMotorBaseAPI"))
        for name in ("kt", "resistance", "supplyVoltage"):
            self.assertTrue(self.prim.HasAttribute(f"newton:{name}"), name)
        self.assertTrue(self.prim.HasRelationship("newton:powerSupply"))
        for name in ("maxDuty", "maxCurrent"):
            self.assertFalse(self.prim.HasAttribute(f"newton:{name}"), name)

    def test_kt(self):
        self.assertFalse(self.prim.HasAttribute("newton:kt"))

        self.prim.ApplyAPI("NewtonDCMotorAPI")
        attr = self.prim.GetAttribute("newton:kt")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set(0.6))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.6, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_resistance(self):
        self.assertFalse(self.prim.HasAttribute("newton:resistance"))

        self.prim.ApplyAPI("NewtonDCMotorAPI")
        attr = self.prim.GetAttribute("newton:resistance")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set(2.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 2.0, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_supply_voltage(self):
        self.assertFalse(self.prim.HasAttribute("newton:supplyVoltage"))

        self.prim.ApplyAPI("NewtonDCMotorAPI")
        attr = self.prim.GetAttribute("newton:supplyVoltage")
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set(12.0))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 12.0, places=6)

        if USD_HAS_LIMITS:
            hard = attr.GetHardLimits()
            self.assertTrue(hard.IsValid())
            self.assertAlmostEqual(hard.GetMinimum(), 0.0)
            self.assertIsNone(hard.GetMaximum())

    def test_power_supply(self):
        self.assertFalse(self.prim.HasRelationship("newton:powerSupply"))

        self.prim.ApplyAPI("NewtonDCMotorAPI")
        rel = self.prim.GetRelationship("newton:powerSupply")
        self.assertFalse(rel.HasAuthoredTargets())

        supply = self.stage.DefinePrim("/PowerSupply", "NewtonDCSource")
        self.assertTrue(rel.SetTargets([supply.GetPath()]))
        self.assertEqual(rel.GetTargets(), [supply.GetPath()])
        self.assertTrue(self.stage.GetPrimAtPath(rel.GetTargets()[0]).IsA("NewtonPowerSupply"))

    def test_api_limitations(self):
        self.assertTrue(self.prim.CanApplyAPI("NewtonDCMotorAPI"))
        xform = self.stage.DefinePrim("/NotActuator", "Xform")
        self.assertFalse(xform.CanApplyAPI("NewtonDCMotorAPI"))


if __name__ == "__main__":
    unittest.main()
