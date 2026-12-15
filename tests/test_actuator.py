# SPDX-FileCopyrightText: Copyright (c) 2025 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

import math
import unittest
import warnings

from pxr import Plug, Sdf, Usd, UsdGeom

from newton_usd_schemas import (
    Actuator,
    ActuatorClampingBaseAPI,
    ActuatorControlBaseAPI,
    ActuatorDelayAPI,
    ActuatorMotorBaseAPI,
    Battery,
    CurrentDutyClampingAPI,
    DCMotorAPI,
    DCMotorClampingAPI,
    DCSource,
    EffortSpeedClampingAPI,
    MaxEffortClampingAPI,
    NeuralControlAPI,
    PDControlAPI,
    PIDControlAPI,
    PositionBasedClampingAPI,
    Tokens,
)

USD_HAS_LIMITS = Usd.GetVersion() >= (0, 25, 11)


def _ignore_deprecations(test: unittest.TestCase) -> None:
    catcher = warnings.catch_warnings()
    catcher.__enter__()
    test.addCleanup(catcher.__exit__, None, None, None)
    warnings.filterwarnings("ignore", message=r".* is deprecated\. Use ", category=DeprecationWarning)


class TestNewtonActuator(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.actuator = Actuator.Define(self.stage, "/Actuator")
        self.prim: Usd.Prim = self.actuator.GetPrim()

    def test_typed_schema_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonActuator")
        self.assertEqual(plug_type.typeName, "NewtonActuator")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonActuator")
        self.assertEqual(schema_type, Tokens.NewtonActuator)

    def test_prim_is_actuator(self):
        self.assertEqual(self.prim.GetTypeName(), Tokens.NewtonActuator)
        self.assertTrue(self.prim.IsValid())
        self.assertTrue(self.actuator.GetTargetsRel())
        self.assertFalse(self.prim.HasRelationship(Tokens.newtonPowerSupply))

    def test_targets_relationship(self):
        rel = self.actuator.GetTargetsRel()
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
        definition = Usd.SchemaRegistry().FindConcretePrimDefinition(Tokens.NewtonActuator)
        self.assertIsNotNone(definition)
        self.assertEqual(sorted(definition.GetPropertyNames()), [Tokens.newtonTargets])

    def test_bbox_cache_skips_actuator(self):
        # Regression test: when NewtonActuator declared UsdGeomImageable as its base
        # without baking in the inherited visibility/purpose/proxyPrim properties,
        # UsdGeom.BBoxCache treated the prim as Imageable and then failed to read its
        # visibility attribute, raising from _GetOrCreateVisibilityQuery.
        root = UsdGeom.Xform.Define(self.stage, "/World").GetPrim()
        Actuator.Define(self.stage, "/World/Actuator")
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_])
        bound = cache.ComputeWorldBound(root)
        self.assertTrue(bound.GetRange().IsEmpty())


class TestNewtonPowerSupply(unittest.TestCase):
    def test_typed_schema_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPowerSupply")
        self.assertEqual(plug_type.typeName, "NewtonPowerSupply")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPowerSupply")
        self.assertEqual(schema_type, Tokens.NewtonPowerSupply)

    def test_abstract(self):
        self.assertEqual(Usd.SchemaRegistry().GetSchemaKind(Tokens.NewtonPowerSupply), Usd.SchemaKind.AbstractTyped)
        self.assertIsNone(Usd.SchemaRegistry().FindConcretePrimDefinition(Tokens.NewtonPowerSupply))


class TestNewtonDCSource(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.source = DCSource.Define(self.stage, "/Source")
        self.prim: Usd.Prim = self.source.GetPrim()

    def test_typed_schema_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonDCSource")
        self.assertEqual(plug_type.typeName, "NewtonDCSource")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonDCSource")
        self.assertEqual(schema_type, Tokens.NewtonDCSource)

    def test_prim_is_power_supply(self):
        self.assertEqual(self.prim.GetTypeName(), Tokens.NewtonDCSource)
        self.assertTrue(self.prim.IsValid())
        self.assertTrue(self.prim.IsA(Tokens.NewtonPowerSupply))

    def test_not_imageable(self):
        self.assertFalse(self.prim.IsA(UsdGeom.Imageable))
        definition = Usd.SchemaRegistry().FindConcretePrimDefinition(Tokens.NewtonDCSource)
        self.assertIsNotNone(definition)
        self.assertEqual(
            sorted(definition.GetPropertyNames()),
            [Tokens.newtonBusTimeConstant, Tokens.newtonNominalVoltage, Tokens.newtonResistance],
        )

    def test_bbox_cache_skips_source(self):
        root = UsdGeom.Xform.Define(self.stage, "/World").GetPrim()
        DCSource.Define(self.stage, "/World/Source")
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_])
        self.assertTrue(cache.ComputeWorldBound(root).GetRange().IsEmpty())

    def test_nominal_voltage(self):
        attr = self.source.GetNominalVoltageAttr()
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
        attr = self.source.GetResistanceAttr()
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
        attr = self.source.GetBusTimeConstantAttr()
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
        self.assertFalse(self.prim.HasAttribute(Tokens.newtonMinVoltage))


class TestNewtonBattery(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.battery = Battery.Define(self.stage, "/Battery")
        self.prim: Usd.Prim = self.battery.GetPrim()

    def test_typed_schema_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonBattery")
        self.assertEqual(plug_type.typeName, "NewtonBattery")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonBattery")
        self.assertEqual(schema_type, Tokens.NewtonBattery)

    def test_prim_is_power_supply(self):
        self.assertEqual(self.prim.GetTypeName(), Tokens.NewtonBattery)
        self.assertTrue(self.prim.IsValid())
        self.assertTrue(self.prim.IsA(Tokens.NewtonPowerSupply))

    def test_not_imageable(self):
        self.assertFalse(self.prim.IsA(UsdGeom.Imageable))
        definition = Usd.SchemaRegistry().FindConcretePrimDefinition(Tokens.NewtonBattery)
        self.assertIsNotNone(definition)
        self.assertEqual(
            sorted(definition.GetPropertyNames()),
            [
                Tokens.newtonCapacity,
                Tokens.newtonCoulombicEfficiency,
                Tokens.newtonInitialStateOfCharge,
                Tokens.newtonMaxChargeCurrent,
                Tokens.newtonMaxVoltage,
                Tokens.newtonMinVoltage,
                Tokens.newtonOpenCircuitVoltage,
                Tokens.newtonPolarizationResistance,
                Tokens.newtonPolarizationTimeConstant,
                Tokens.newtonResistance,
                Tokens.newtonStateOfChargeBreakpoints,
            ],
        )

    def test_bbox_cache_skips_battery(self):
        root = UsdGeom.Xform.Define(self.stage, "/World").GetPrim()
        Battery.Define(self.stage, "/World/Battery")
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_])
        self.assertTrue(cache.ComputeWorldBound(root).GetRange().IsEmpty())

    def test_capacity(self):
        attr = self.battery.GetCapacityAttr()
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
        attr = self.battery.GetOpenCircuitVoltageAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set([18.0, 22.5, 25.0]))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [18.0, 22.5, 25.0])

    def test_state_of_charge_breakpoints(self):
        attr = self.battery.GetStateOfChargeBreakpointsAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertIsNone(attr.Get())

        self.assertTrue(attr.Set([0.0, 0.25, 1.0]))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [0.0, 0.25, 1.0])

    def test_resistance(self):
        attr = self.battery.GetResistanceAttr()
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
        attr = self.battery.GetPolarizationResistanceAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [])

        self.assertTrue(attr.Set([0.25, 0.5]))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [0.25, 0.5])

    def test_polarization_time_constant(self):
        attr = self.battery.GetPolarizationTimeConstantAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [])

        self.assertTrue(attr.Set([10.0, 200.0]))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [10.0, 200.0])

    def test_coulombic_efficiency(self):
        attr = self.battery.GetCoulombicEfficiencyAttr()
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
        attr = self.battery.GetMinVoltageAttr()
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
        attr = self.battery.GetMaxVoltageAttr()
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
        attr = self.battery.GetMaxChargeCurrentAttr()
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
        attr = self.battery.GetInitialStateOfChargeAttr()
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
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonActuatorDelayAPI")
        self.assertEqual(plug_type.typeName, "NewtonActuatorDelayAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonActuatorDelayAPI")
        self.assertEqual(schema_type, Tokens.NewtonActuatorDelayAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorDelayAPI))
        delay = ActuatorDelayAPI.Apply(self.prim)
        self.assertTrue(delay)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorDelayAPI))
        self.assertTrue(delay.GetDelayStepsAttr())

    def test_delay_steps(self):
        attr = ActuatorDelayAPI.Apply(self.prim).GetDelayStepsAttr()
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
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(ActuatorDelayAPI.CanApply(xform))


class TestNewtonActuatorControlBaseAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonActuatorControlBaseAPI")
        self.assertEqual(plug_type.typeName, "NewtonActuatorControlBaseAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonActuatorControlBaseAPI")
        self.assertEqual(schema_type, Tokens.NewtonActuatorControlBaseAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorControlBaseAPI))
        self.assertTrue(ActuatorControlBaseAPI.Apply(self.prim))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorControlBaseAPI))

    def test_output_space(self):
        self.assertFalse(ActuatorControlBaseAPI(self.prim).GetOutputSpaceAttr())

        attr = ActuatorControlBaseAPI.Apply(self.prim).GetOutputSpaceAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.effort)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.effort, Tokens.duty})

        self.assertTrue(attr.Set(Tokens.duty))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.duty)

    def test_api_limitations(self):
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(ActuatorControlBaseAPI.CanApply(xform))


class TestNewtonPDControlAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()
        _ignore_deprecations(self)

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPDControlAPI")
        self.assertEqual(plug_type.typeName, "NewtonPDControlAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPDControlAPI")
        self.assertEqual(schema_type, Tokens.NewtonPDControlAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonPDControlAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorControlBaseAPI))
        control = PDControlAPI.Apply(self.prim)
        self.assertTrue(control)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonPDControlAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorControlBaseAPI))
        self.assertTrue(control.GetBiasAttr())
        self.assertTrue(control.GetKpAttr())
        self.assertTrue(control.GetKdAttr())

    def test_bias(self):
        self.assertFalse(PDControlAPI(self.prim).GetBiasAttr())

        attr = PDControlAPI.Apply(self.prim).GetBiasAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(-0.25))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), -0.25)

    def test_const_effort(self):
        self.assertFalse(PDControlAPI(self.prim).GetConstEffortAttr())

        attr = PDControlAPI.Apply(self.prim).GetConstEffortAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(1.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.5)

    def test_kp(self):
        attr = PDControlAPI.Apply(self.prim).GetKpAttr()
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
        attr = PDControlAPI.Apply(self.prim).GetKdAttr()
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
        self.assertFalse(ActuatorControlBaseAPI(self.prim).GetOutputSpaceAttr())

        self.assertTrue(PDControlAPI.Apply(self.prim))
        attr = ActuatorControlBaseAPI(self.prim).GetOutputSpaceAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.effort)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.effort, Tokens.duty})

        self.assertTrue(attr.Set(Tokens.duty))
        self.assertEqual(attr.Get(), Tokens.duty)


class TestNewtonPIDControlAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()
        _ignore_deprecations(self)

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPIDControlAPI")
        self.assertEqual(plug_type.typeName, "NewtonPIDControlAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPIDControlAPI")
        self.assertEqual(schema_type, Tokens.NewtonPIDControlAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonPIDControlAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorControlBaseAPI))
        control = PIDControlAPI.Apply(self.prim)
        self.assertTrue(control)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonPIDControlAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorControlBaseAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonPDControlAPI))
        self.assertTrue(control.GetBiasAttr())
        self.assertTrue(control.GetKpAttr())
        self.assertTrue(control.GetKdAttr())
        self.assertTrue(control.GetKiAttr())
        self.assertTrue(control.GetIntegralMaxAttr())

    def test_bias(self):
        self.assertFalse(PIDControlAPI(self.prim).GetBiasAttr())

        attr = PIDControlAPI.Apply(self.prim).GetBiasAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(-0.25))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), -0.25)

    def test_const_effort(self):
        self.assertFalse(PIDControlAPI(self.prim).GetConstEffortAttr())

        attr = PIDControlAPI.Apply(self.prim).GetConstEffortAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 0.0)

        self.assertTrue(attr.Set(1.5))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertAlmostEqual(attr.Get(), 1.5)

    def test_kp(self):
        self.assertFalse(PIDControlAPI(self.prim).GetKpAttr())

        attr = PIDControlAPI.Apply(self.prim).GetKpAttr()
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
        self.assertFalse(PIDControlAPI(self.prim).GetKdAttr())

        attr = PIDControlAPI.Apply(self.prim).GetKdAttr()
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
        attr = PIDControlAPI.Apply(self.prim).GetKiAttr()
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
        attr = PIDControlAPI.Apply(self.prim).GetIntegralMaxAttr()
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
        self.assertFalse(ActuatorControlBaseAPI(self.prim).GetOutputSpaceAttr())

        self.assertTrue(PIDControlAPI.Apply(self.prim))
        attr = ActuatorControlBaseAPI(self.prim).GetOutputSpaceAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.effort)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.effort, Tokens.duty})

        self.assertTrue(attr.Set(Tokens.duty))
        self.assertEqual(attr.Get(), Tokens.duty)


class TestNewtonNeuralControlAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonNeuralControlAPI")
        self.assertEqual(plug_type.typeName, "NewtonNeuralControlAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonNeuralControlAPI")
        self.assertEqual(schema_type, Tokens.NewtonNeuralControlAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonNeuralControlAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorControlBaseAPI))
        control = NeuralControlAPI.Apply(self.prim)
        self.assertTrue(control)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonNeuralControlAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorControlBaseAPI))
        self.assertTrue(control.GetModelPathAttr())

    def test_model_path(self):
        attr = NeuralControlAPI.Apply(self.prim).GetModelPathAttr()
        self.assertFalse(attr.HasAuthoredValue())

        attr.Set("path/to/model.pt")
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get().path, "path/to/model.pt")

    def test_api_limitations(self):
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(NeuralControlAPI.CanApply(xform))

    def test_output_space(self):
        self.assertFalse(ActuatorControlBaseAPI(self.prim).GetOutputSpaceAttr())

        self.assertTrue(NeuralControlAPI.Apply(self.prim))
        attr = ActuatorControlBaseAPI(self.prim).GetOutputSpaceAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.effort)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.effort, Tokens.duty})

        self.assertTrue(attr.Set(Tokens.duty))
        self.assertEqual(attr.Get(), Tokens.duty)


class TestNewtonActuatorClampingBaseAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonActuatorClampingBaseAPI")
        self.assertEqual(plug_type.typeName, "NewtonActuatorClampingBaseAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonActuatorClampingBaseAPI")
        self.assertEqual(schema_type, Tokens.NewtonActuatorClampingBaseAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        self.assertTrue(ActuatorClampingBaseAPI.Apply(self.prim))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        self.assertEqual(Usd.SchemaRegistry().FindAppliedAPIPrimDefinition(Tokens.NewtonActuatorClampingBaseAPI).GetPropertyNames(), [])

    def test_api_limitations(self):
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(ActuatorClampingBaseAPI.CanApply(xform))


class TestNewtonMaxEffortClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonMaxEffortClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonMaxEffortClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonMaxEffortClampingAPI")
        self.assertEqual(schema_type, Tokens.NewtonMaxEffortClampingAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonMaxEffortClampingAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        clamping = MaxEffortClampingAPI.Apply(self.prim)
        self.assertTrue(clamping)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonMaxEffortClampingAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        self.assertTrue(clamping.GetMaxEffortAttr())

    def test_max_effort(self):
        attr = MaxEffortClampingAPI.Apply(self.prim).GetMaxEffortAttr()
        self.assertTrue(attr)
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
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(MaxEffortClampingAPI.CanApply(xform))


class TestNewtonEffortSpeedClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonEffortSpeedClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonEffortSpeedClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonEffortSpeedClampingAPI")
        self.assertEqual(schema_type, Tokens.NewtonEffortSpeedClampingAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonEffortSpeedClampingAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        clamping = EffortSpeedClampingAPI.Apply(self.prim)
        self.assertTrue(clamping)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonEffortSpeedClampingAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonMaxEffortClampingAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonDCMotorClampingAPI))
        self.assertTrue(clamping.GetMaxMotorEffortAttr())
        self.assertTrue(clamping.GetSaturationEffortAttr())
        self.assertTrue(clamping.GetVelocityLimitAttr())

    def test_max_motor_effort(self):
        self.assertFalse(EffortSpeedClampingAPI(self.prim).GetMaxMotorEffortAttr())

        attr = EffortSpeedClampingAPI.Apply(self.prim).GetMaxMotorEffortAttr()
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
        self.assertFalse(EffortSpeedClampingAPI(self.prim).GetSaturationEffortAttr())

        attr = EffortSpeedClampingAPI.Apply(self.prim).GetSaturationEffortAttr()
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
        self.assertFalse(EffortSpeedClampingAPI(self.prim).GetVelocityLimitAttr())

        attr = EffortSpeedClampingAPI.Apply(self.prim).GetVelocityLimitAttr()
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
        new = registry.FindAppliedAPIPrimDefinition(Tokens.NewtonEffortSpeedClampingAPI)
        old = registry.FindAppliedAPIPrimDefinition(Tokens.NewtonDCMotorClampingAPI)
        self.assertEqual(sorted(new.GetPropertyNames()), sorted(old.GetPropertyNames()))
        for name in new.GetPropertyNames():
            new_attr = new.GetAttributeDefinition(name)
            old_attr = old.GetAttributeDefinition(name)
            self.assertEqual(new_attr.GetTypeName(), old_attr.GetTypeName(), name)
            self.assertEqual(new_attr.GetFallbackValue(), old_attr.GetFallbackValue(), name)
            self.assertEqual(new_attr.GetVariability(), old_attr.GetVariability(), name)
            self.assertEqual(new_attr.GetMetadata("limits"), old_attr.GetMetadata("limits"), name)

    def test_api_limitations(self):
        self.assertTrue(EffortSpeedClampingAPI.CanApply(self.prim))
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(EffortSpeedClampingAPI.CanApply(xform))


class TestNewtonDCMotorClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()
        _ignore_deprecations(self)

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonDCMotorClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonDCMotorClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonDCMotorClampingAPI")
        self.assertEqual(schema_type, Tokens.NewtonDCMotorClampingAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonDCMotorClampingAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        clamping = DCMotorClampingAPI.Apply(self.prim)
        self.assertTrue(clamping)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonDCMotorClampingAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonMaxEffortClampingAPI))
        self.assertTrue(clamping.GetMaxMotorEffortAttr())
        self.assertTrue(clamping.GetSaturationEffortAttr())
        self.assertTrue(clamping.GetVelocityLimitAttr())

    def test_max_motor_effort(self):
        attr = DCMotorClampingAPI.Apply(self.prim).GetMaxMotorEffortAttr()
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
        attr = DCMotorClampingAPI.Apply(self.prim).GetSaturationEffortAttr()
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
        attr = DCMotorClampingAPI.Apply(self.prim).GetVelocityLimitAttr()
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
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(DCMotorClampingAPI.CanApply(xform))


class TestNewtonPositionBasedClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonPositionBasedClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonPositionBasedClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonPositionBasedClampingAPI")
        self.assertEqual(schema_type, Tokens.NewtonPositionBasedClampingAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonPositionBasedClampingAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        clamping = PositionBasedClampingAPI.Apply(self.prim)
        self.assertTrue(clamping)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonPositionBasedClampingAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        self.assertTrue(clamping.GetLookupPositionsAttr())
        self.assertTrue(clamping.GetLookupEffortsAttr())

    def test_lookup_positions(self):
        attr = PositionBasedClampingAPI.Apply(self.prim).GetLookupPositionsAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [])

        attr.Set([0.0, 45.0, 90.0])
        self.assertEqual(attr.Get(), [0.0, 45.0, 90.0])

    def test_lookup_efforts(self):
        attr = PositionBasedClampingAPI.Apply(self.prim).GetLookupEffortsAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), [])

        attr.Set([100.0, 80.0, 50.0])
        self.assertEqual(attr.Get(), [100.0, 80.0, 50.0])

    def test_api_limitations(self):
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(PositionBasedClampingAPI.CanApply(xform))


class TestNewtonCurrentDutyClampingAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonCurrentDutyClampingAPI")
        self.assertEqual(plug_type.typeName, "NewtonCurrentDutyClampingAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonCurrentDutyClampingAPI")
        self.assertEqual(schema_type, Tokens.NewtonCurrentDutyClampingAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonCurrentDutyClampingAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        clamping = CurrentDutyClampingAPI.Apply(self.prim)
        self.assertTrue(clamping)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonCurrentDutyClampingAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorClampingBaseAPI))
        self.assertFalse(self.prim.HasAttribute("newton:inputSpace"))
        for getter in (
            clamping.GetMaxCurrentAttr,
            clamping.GetMaxDutyAttr,
            clamping.GetKtEstimateAttr,
            clamping.GetResistanceEstimateAttr,
            clamping.GetVoltageSourceAttr,
            clamping.GetVoltageEstimateAttr,
            clamping.GetMinVoltageEstimateAttr,
        ):
            self.assertTrue(getter(), getter.__name__)
        for name in (Tokens.newtonNominalVoltage, Tokens.newtonMinVoltage):
            self.assertFalse(self.prim.HasAttribute(name), name)

    def test_max_current(self):
        self.assertFalse(CurrentDutyClampingAPI(self.prim).GetMaxCurrentAttr())

        attr = CurrentDutyClampingAPI.Apply(self.prim).GetMaxCurrentAttr()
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
        self.assertFalse(CurrentDutyClampingAPI(self.prim).GetMaxDutyAttr())

        attr = CurrentDutyClampingAPI.Apply(self.prim).GetMaxDutyAttr()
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
        self.assertFalse(CurrentDutyClampingAPI(self.prim).GetKtEstimateAttr())

        attr = CurrentDutyClampingAPI.Apply(self.prim).GetKtEstimateAttr()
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
        self.assertFalse(CurrentDutyClampingAPI(self.prim).GetResistanceEstimateAttr())

        attr = CurrentDutyClampingAPI.Apply(self.prim).GetResistanceEstimateAttr()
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
        self.assertFalse(CurrentDutyClampingAPI(self.prim).GetVoltageSourceAttr())

        attr = CurrentDutyClampingAPI.Apply(self.prim).GetVoltageSourceAttr()
        self.assertFalse(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.input)
        self.assertEqual(attr.GetVariability(), Sdf.VariabilityUniform)
        self.assertEqual(set(attr.GetMetadata("allowedTokens")), {Tokens.input, Tokens.nominal})

        self.assertTrue(attr.Set(Tokens.nominal))
        self.assertTrue(attr.HasAuthoredValue())
        self.assertEqual(attr.Get(), Tokens.nominal)

    def test_voltage_estimate(self):
        self.assertFalse(CurrentDutyClampingAPI(self.prim).GetVoltageEstimateAttr())

        attr = CurrentDutyClampingAPI.Apply(self.prim).GetVoltageEstimateAttr()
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
        self.assertFalse(CurrentDutyClampingAPI(self.prim).GetMinVoltageEstimateAttr())

        attr = CurrentDutyClampingAPI.Apply(self.prim).GetMinVoltageEstimateAttr()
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
        self.assertTrue(CurrentDutyClampingAPI.CanApply(self.prim))
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(CurrentDutyClampingAPI.CanApply(xform))


class TestNewtonActuatorMotorBaseAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonActuatorMotorBaseAPI")
        self.assertEqual(plug_type.typeName, "NewtonActuatorMotorBaseAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonActuatorMotorBaseAPI")
        self.assertEqual(schema_type, Tokens.NewtonActuatorMotorBaseAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorMotorBaseAPI))
        self.assertTrue(ActuatorMotorBaseAPI.Apply(self.prim))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorMotorBaseAPI))
        self.assertEqual(Usd.SchemaRegistry().FindAppliedAPIPrimDefinition(Tokens.NewtonActuatorMotorBaseAPI).GetPropertyNames(), [])

    def test_api_limitations(self):
        self.assertTrue(ActuatorMotorBaseAPI.CanApply(self.prim))
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(ActuatorMotorBaseAPI.CanApply(xform))


class TestNewtonDCMotorAPI(unittest.TestCase):
    def setUp(self):
        self.stage: Usd.Stage = Usd.Stage.CreateInMemory()
        self.prim: Usd.Prim = Actuator.Define(self.stage, "/Actuator").GetPrim()

    def test_api_registered(self):
        plug_type = Plug.Registry().FindTypeByName("NewtonDCMotorAPI")
        self.assertEqual(plug_type.typeName, "NewtonDCMotorAPI")
        schema_type = Usd.SchemaRegistry().GetSchemaTypeName("NewtonDCMotorAPI")
        self.assertEqual(schema_type, Tokens.NewtonDCMotorAPI)

    def test_api_application(self):
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonDCMotorAPI))
        self.assertFalse(self.prim.HasAPI(Tokens.NewtonActuatorMotorBaseAPI))
        motor = DCMotorAPI.Apply(self.prim)
        self.assertTrue(motor)
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonDCMotorAPI))
        self.assertTrue(self.prim.HasAPI(Tokens.NewtonActuatorMotorBaseAPI))
        for getter in (motor.GetKtAttr, motor.GetResistanceAttr, motor.GetSupplyVoltageAttr):
            self.assertTrue(getter(), getter.__name__)
        self.assertTrue(motor.GetPowerSupplyRel())
        for name in (Tokens.newtonMaxDuty, Tokens.newtonMaxCurrent):
            self.assertFalse(self.prim.HasAttribute(name), name)

    def test_kt(self):
        self.assertFalse(DCMotorAPI(self.prim).GetKtAttr())

        attr = DCMotorAPI.Apply(self.prim).GetKtAttr()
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
        self.assertFalse(DCMotorAPI(self.prim).GetResistanceAttr())

        attr = DCMotorAPI.Apply(self.prim).GetResistanceAttr()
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
        self.assertFalse(DCMotorAPI(self.prim).GetSupplyVoltageAttr())

        attr = DCMotorAPI.Apply(self.prim).GetSupplyVoltageAttr()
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
        self.assertFalse(DCMotorAPI(self.prim).GetPowerSupplyRel())

        rel = DCMotorAPI.Apply(self.prim).GetPowerSupplyRel()
        self.assertFalse(rel.HasAuthoredTargets())

        supply = DCSource.Define(self.stage, "/PowerSupply")
        self.assertTrue(rel.SetTargets([supply.GetPath()]))
        self.assertEqual(rel.GetTargets(), [supply.GetPath()])
        self.assertTrue(self.stage.GetPrimAtPath(rel.GetTargets()[0]).IsA(Tokens.NewtonPowerSupply))

    def test_api_limitations(self):
        self.assertTrue(DCMotorAPI.CanApply(self.prim))
        xform = UsdGeom.Xform.Define(self.stage, "/NotActuator").GetPrim()
        self.assertFalse(DCMotorAPI.CanApply(xform))


if __name__ == "__main__":
    unittest.main()
