# SPDX-FileCopyrightText: Copyright (c) 2026 The Newton Developers
# SPDX-License-Identifier: Apache-2.0

"""The names of every Newton schema's properties and allowed tokens, as strings.

They are the file format of the schemas. The other tests reach them through the generated API and `Tokens`, which are generated from the
same `schema.usda`, so they would not notice a renamed property or token. Update these only for an intended rename, which content that
authors the old name needs to migrate from.
"""

import unittest

from pxr import Plug, Tf, Usd

import newton_usd_schemas  # noqa: F401

# Each schema's own properties, without those of its built-in API schemas, and the allowed tokens of each attribute that has them. An
# abstract schema has no prim definition, so its properties are listed with the concrete schemas that inherit them.
SCHEMAS = {
    "NewtonActuator": {
        "newton:targets": None,
    },
    "NewtonActuatorClampingBaseAPI": {},
    "NewtonActuatorControlBaseAPI": {
        "newton:outputSpace": ["effort", "duty"],
    },
    "NewtonActuatorDelayAPI": {
        "newton:delaySteps": None,
    },
    "NewtonActuatorMotorBaseAPI": {},
    "NewtonArticulationRootAPI": {
        "newton:jointsAddMobility": None,
        "newton:selfCollisionEnabled": None,
    },
    "NewtonBattery": {
        "newton:capacity": None,
        "newton:coulombicEfficiency": None,
        "newton:initialStateOfCharge": None,
        "newton:maxChargeCurrent": None,
        "newton:maxVoltage": None,
        "newton:minVoltage": None,
        "newton:openCircuitVoltage": None,
        "newton:polarizationResistance": None,
        "newton:polarizationTimeConstant": None,
        "newton:resistance": None,
        "newton:stateOfChargeBreakpoints": None,
    },
    "NewtonCollisionAPI": {
        "newton:contactGap": None,
        "newton:contactMargin": None,
    },
    "NewtonCollisionPipelineAPI": {
        "newton:collision:broadPhase": ["nxn", "sap", "explicit"],
        "newton:collision:contactMatching": ["disabled", "latest", "sticky"],
        "newton:collision:contactMatchingNormalDotThreshold": None,
        "newton:collision:contactMatchingPosThreshold": None,
        "newton:collision:contactReductionHashtableSizeFactor": None,
        "newton:collision:contactReport": None,
        "newton:collision:deterministic": None,
        "newton:collision:enableRigidSoftFullSurfaceContact": None,
        "newton:collision:includeStaticKinematicPairs": None,
        "newton:collision:maxRigidContacts": None,
        "newton:collision:maxShapePairs": None,
        "newton:collision:maxSoftContacts": None,
        "newton:collision:maxSpeculativeContactGap": None,
        "newton:collision:maxTrianglePairs": None,
        "newton:collision:reduceContacts": None,
        "newton:collision:requiresGrad": ["inherit", "true", "false"],
        "newton:collision:softContactGap": None,
        "newton:collision:verifyBuffers": None,
    },
    "NewtonCurrentDutyClampingAPI": {
        "newton:ktEstimate": None,
        "newton:maxCurrent": None,
        "newton:maxDuty": None,
        "newton:minVoltageEstimate": None,
        "newton:resistanceEstimate": None,
        "newton:voltageEstimate": None,
        "newton:voltageSource": ["input", "nominal"],
    },
    "NewtonCurvesDeformableMaterialAPI": {
        "newton:curvesBendDamping": None,
        "newton:curvesShearDamping": None,
        "newton:curvesStretchDamping": None,
        "newton:curvesTwistDamping": None,
    },
    "NewtonDCMotorAPI": {
        "newton:kt": None,
        "newton:powerSupply": None,
        "newton:resistance": None,
        "newton:supplyVoltage": None,
    },
    "NewtonDCMotorClampingAPI": {
        "newton:maxMotorEffort": None,
        "newton:saturationEffort": None,
        "newton:velocityLimit": None,
    },
    "NewtonDCSource": {
        "newton:busTimeConstant": None,
        "newton:nominalVoltage": None,
        "newton:resistance": None,
    },
    "NewtonEffortSpeedClampingAPI": {
        "newton:maxMotorEffort": None,
        "newton:saturationEffort": None,
        "newton:velocityLimit": None,
    },
    "NewtonJointAPI": {
        "newton:armature": None,
        "newton:damping": None,
        "newton:friction": None,
        "newton:limitDamping": None,
        "newton:limitStiffness": None,
        "newton:velocityLimit": None,
    },
    "NewtonKaminoSccSceneAPI": {
        "newton:kamino:scc:bilateral:numericalSolver": ["lltb", "lltbrcm"],
        "newton:kamino:scc:tolerance": None,
        "newton:kamino:scc:unilateral:apgd:maxIterations": None,
        "newton:kamino:scc:unilateral:apgd:maxNonlinearCorrections": None,
        "newton:kamino:scc:unilateral:apgd:tolerance": None,
        "newton:kamino:scc:unilateral:numericalSolver": ["pgs", "apgd"],
        "newton:kamino:scc:unilateral:pgs:omega": None,
        "newton:kamino:scc:unilateral:pgs:sweepsPerIteration": None,
        "newton:kamino:scc:warmstarting": ["none", "internal", "containers"],
    },
    "NewtonKaminoSceneAPI": {
        "newton:kamino:constraints:alpha": None,
        "newton:kamino:constraints:beta": None,
        "newton:kamino:constraints:contactCompliance": None,
        "newton:kamino:constraints:contactRecoverySpeed": None,
        "newton:kamino:constraints:contactRecoveryTime": None,
        "newton:kamino:constraints:gamma": None,
        "newton:kamino:constraints:jointRecoverySpeed": None,
        "newton:kamino:constraints:jointRecoveryTime": None,
        "newton:kamino:constraints:limitCompliance": None,
        "newton:kamino:constraints:limitRecoverySpeed": None,
        "newton:kamino:constraints:limitRecoveryTime": None,
        "newton:kamino:constraints:usePreconditioning": None,
        "newton:kamino:contactCapacityMethod": ["estimate", "upperBound"],
        "newton:kamino:dynamicsSolver": ["padmm", "scc"],
        "newton:kamino:jointCorrection": ["none", "twopi", "continuous"],
        "newton:kamino:maxContactsPerWorld": None,
        "newton:kamino:padmm:complementarityTolerance": None,
        "newton:kamino:padmm:dualTolerance": None,
        "newton:kamino:padmm:primalTolerance": None,
        "newton:kamino:padmm:useAcceleration": None,
        "newton:kamino:padmm:warmstarting": ["none", "internal", "containers"],
    },
    "NewtonMPMMaterialAPI": {
        "newton:mpm:dilatancy": None,
        "newton:mpm:elasticDamping": None,
        "newton:mpm:hardening": None,
        "newton:mpm:hardeningRate": None,
        "newton:mpm:initialPlasticVolumeStrain": None,
        "newton:mpm:internalFriction": None,
        "newton:mpm:poissonsRatio": None,
        "newton:mpm:softeningRate": None,
        "newton:mpm:tensileYieldRatio": None,
        "newton:mpm:viscosity": None,
        "newton:mpm:yieldPressure": None,
        "newton:mpm:yieldStress": None,
        "newton:mpm:youngsModulus": None,
    },
    "NewtonMPMSceneAPI": {
        "newton:mpm:airDrag": None,
        "newton:mpm:colliderBasisOrder": None,
        "newton:mpm:colliderBasisType": ["linear", "trilinear", "bspline", "serendipity", "particle"],
        "newton:mpm:colliderDiscontinuousBasis": None,
        "newton:mpm:criticalFraction": None,
        "newton:mpm:gridPadding": None,
        "newton:mpm:gridType": ["sparse", "dense", "fixed"],
        "newton:mpm:integrationScheme": ["pic", "gimp"],
        "newton:mpm:maxActiveCellCount": None,
        "newton:mpm:rheologySolvers": [
            "auto",
            "gauss-seidel",
            "gauss-seidel-soa",
            "gauss-seidel-batched",
            "jacobi",
            "conjugate-gradient",
            "conjugate-residual",
            "generalized-minimal-residual",
        ],
        "newton:mpm:strainBasisOrder": None,
        "newton:mpm:strainBasisType": ["linear", "trilinear", "particle"],
        "newton:mpm:strainDiscontinuousBasis": None,
        "newton:mpm:tolerance": None,
        "newton:mpm:transferScheme": ["apic", "pic"],
        "newton:mpm:velocityBasisOrder": None,
        "newton:mpm:velocityBasisType": ["trilinear", "bspline"],
        "newton:mpm:voxelSize": None,
    },
    "NewtonMassAPI": {
        "newton:inertia": None,
        "newton:massModel": ["solid", "shell"],
        "newton:shellThickness": None,
    },
    "NewtonMaterialAPI": {
        "newton:contactAdhesion": None,
        "newton:contactDamping": None,
        "newton:contactFrictionGain": None,
        "newton:contactStiffness": None,
        "newton:rollingFriction": None,
        "newton:torsionalFriction": None,
    },
    "NewtonMaxEffortClampingAPI": {
        "newton:maxEffort": None,
    },
    "NewtonMeshCollisionAPI": {
        "newton:maxHullVertices": None,
    },
    "NewtonMimicAPI": {
        "newton:mimicCoef0": None,
        "newton:mimicCoef1": None,
        "newton:mimicEnabled": None,
        "newton:mimicJoint": None,
    },
    "NewtonNeuralControlAPI": {
        "newton:modelPath": None,
    },
    "NewtonPDControlAPI": {
        "newton:bias": None,
        "newton:constEffort": None,
        "newton:kd": None,
        "newton:kp": None,
    },
    "NewtonPIDControlAPI": {
        "newton:bias": None,
        "newton:constEffort": None,
        "newton:integralMax": None,
        "newton:kd": None,
        "newton:ki": None,
        "newton:kp": None,
    },
    "NewtonPointsDeformableSimAPI": {
        "newton:masses": None,
    },
    "NewtonPositionBasedClampingAPI": {
        "newton:lookupEfforts": None,
        "newton:lookupPositions": None,
    },
    "NewtonSDFCollisionAPI": {
        "newton:hydroelasticEnabled": None,
        "newton:hydroelasticStiffness": None,
        "newton:sdfMaxResolution": None,
        "newton:sdfNarrowBandInner": None,
        "newton:sdfNarrowBandOuter": None,
        "newton:sdfPadding": None,
        "newton:sdfTargetVoxelSize": None,
        "newton:sdfTextureFormat": ["uint8", "uint16", "float32"],
    },
    "NewtonSceneAPI": {
        "newton:deterministic": ["inherit", "notGuaranteed", "runToRun", "gpuToGpu"],
        "newton:gravityEnabled": None,
        "newton:maxSolverIterations": None,
        "newton:timeStepsPerSecond": None,
    },
    "NewtonSiteAPI": {},
    "NewtonVbdSceneAPI": {
        "newton:vbd:rigid:contactHistory": None,
        "newton:vbd:rigid:jointAngularDamping": None,
        "newton:vbd:rigid:jointAngularStiffness": None,
        "newton:vbd:rigid:jointLinearDamping": None,
        "newton:vbd:rigid:jointLinearStiffness": None,
    },
    "NewtonXpbdSceneAPI": {
        "newton:xpbd:angularDamping": None,
        "newton:xpbd:jointAngularCompliance": None,
        "newton:xpbd:jointAngularRelaxation": None,
        "newton:xpbd:jointLinearCompliance": None,
        "newton:xpbd:jointLinearRelaxation": None,
        "newton:xpbd:restitutionEnabled": None,
        "newton:xpbd:rigidContactConWeighting": None,
        "newton:xpbd:rigidContactRelaxation": None,
        "newton:xpbd:softBodyRelaxation": None,
        "newton:xpbd:softContactRelaxation": None,
    },
}


def _registered_schemas() -> dict:
    """The own properties of every schema of the Newton plugin that has a prim definition, and their allowed tokens."""
    registry = Usd.SchemaRegistry()
    plugin = Plug.Registry().GetPluginWithName("newton")
    schemas = {}
    for tf_type in Tf.Type.Find(Usd.SchemaBase).GetAllDerivedTypes():
        if not plugin.DeclaresType(tf_type):
            continue
        identifier = Usd.SchemaRegistry.GetSchemaTypeName(tf_type)
        if Usd.SchemaRegistry.GetSchemaKind(tf_type) == Usd.SchemaKind.ConcreteTyped:
            definition = registry.FindConcretePrimDefinition(identifier)
        else:
            definition = registry.FindAppliedAPIPrimDefinition(identifier)
        if definition is None:
            continue
        built_in = set()
        for api_schema in definition.GetAppliedAPISchemas():
            if api_schema != identifier:
                built_in.update(registry.FindAppliedAPIPrimDefinition(api_schema).GetPropertyNames())
        properties = {}
        for name in sorted(set(definition.GetPropertyNames()) - built_in):
            attribute = definition.GetAttributeDefinition(name)
            allowed_tokens = attribute.GetMetadata("allowedTokens") if attribute else None
            properties[name] = list(allowed_tokens) if allowed_tokens else None
        schemas[identifier] = properties
    return schemas


class TestSchemaNames(unittest.TestCase):
    def test_schemas(self):
        self.assertEqual(sorted(_registered_schemas()), sorted(SCHEMAS))

    def test_properties(self):
        registered = _registered_schemas()
        for identifier, properties in SCHEMAS.items():
            with self.subTest(identifier):
                self.assertEqual(registered.get(identifier), properties)


if __name__ == "__main__":
    unittest.main()
