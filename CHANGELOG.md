# Unreleased

## Features

- Added experimental stress relaxation and Dahl hysteresis to `NewtonCurvesDeformableMaterialAPI`
  - `newton:curvesRelaxationTime` sets up to four relaxation times. For each branch, bend, twist and axial stretch take a stiffness ratio (`newton:curvesBendRelaxationRatio`, `newton:curvesTwistRelaxationRatio`, `newton:curvesStretchRelaxationRatio`) or an absolute stiffness (`newton:curvesBendRelaxationStiffness`, `newton:curvesTwistRelaxationStiffness`, `newton:curvesStretchRelaxationStiffness`).
  - `newton:curvesDahlMaxPersistentCurvature` and `newton:curvesDahlTransitionCurvature` set the bend and twist hysteresis scales. Hysteresis is active only when both are positive.
- Added a validator for curve materials with `NewtonCurvesDeformableMaterialAPI`
  - A damping default other than `-inf`, or an authored relaxation or Dahl coefficient, requires `PhysicsCurvesDeformableMaterialAPI`
  - Relaxation and Dahl coefficients must be finite, nonnegative default-time values of their declared type, and a relaxation branch must not author a positive ratio and a positive absolute stiffness for the same mode
  - A damping default must be `-inf`, for the engine default, or a finite, nonnegative number within the float32 range
- Added component-wise validation of vector attributes, such as `float4`, to the hard limits validator

## Documentation

- Documented that `newton:contactMargin` on `NewtonCollisionAPI` may be negative, which permits some penetration, although its recommended range, declared as a soft limit, starts at 0

## Fixes

- Fixed the fallback of `newton:hydroelasticStiffness` on `NewtonSDFCollisionAPI`, which is now `-inf`, selecting the engine's default as the other attributes of the schema do, rather than `1e10`
  - Newton's USD importer already treats `-inf` as its default of `1e10`, so Newton's behavior is unchanged.
  - Consumers that read the fallback should treat `-inf` as their own default.
  - The validators no longer report an authored `-inf`, which is below the hard minimum of 0.
- Fixed attributes that declared their documented range as a soft limit, which the validators do not check, or declared no limits at all, rather than a hard limit, so the validators now report authored values outside it, such as a negative `newton:contactStiffness`
  - `newton:limitStiffness` and `newton:limitDamping` on `NewtonJointAPI` must be at least 0.
  - `newton:sdfNarrowBandInner` on `NewtonSDFCollisionAPI` must be at most 0, and `newton:sdfNarrowBandOuter` at least 0.
  - `newton:contactStiffness`, `newton:contactDamping`, `newton:contactFrictionGain` and `newton:contactAdhesion` on `NewtonMaterialAPI` must be at least 0.
  - `newton:mpm:voxelSize` and `newton:mpm:airDrag` on `NewtonMPMSceneAPI`, and `newton:mpm:youngsModulus` and `newton:mpm:yieldPressure` on `NewtonMPMMaterialAPI`, must be at least 0.
  - `newton:curvesStretchDamping`, `newton:curvesShearDamping`, `newton:curvesBendDamping` and `newton:curvesTwistDamping` on `NewtonCurvesDeformableMaterialAPI` must be at least 0.
  - `newton:collision:softContactGap` and `newton:collision:maxSpeculativeContactGap` on `NewtonCollisionPipelineAPI` must be at least 0.
  - A `-inf` fallback, which selects the engine's default, remains valid.
  - `newton:contactAdhesion` is disabled by 0, no longer by any value of 0 or less. Content that authors a negative value to disable adhesion should author 0 instead.

# 0.9.0

## Features

- Added the `validation` extra, which makes the validators available as `usd-validate` rules, including their fixes, with every OpenUSD version the schemas support
  - See [Validation](https://github.com/newton-physics/newton-usd-schemas/blob/main/docs/validation.md) for details
- Added `NewtonActuatorMotorBaseAPI`, the base of all actuator motors, which turn the duty of the control law into the effort of a motor; at most one motor may be applied to an actuator
- Added `NewtonDCMotorAPI`, a DC motor driven by an average terminal voltage following the voltage-controlled servo model of [Rhoban/bam](https://github.com/Rhoban/bam), with `newton:kt`, `newton:resistance`, `newton:supplyVoltage` and the `newton:powerSupply` relationship
  - With a motor, the control law must output a duty (`newton:outputSpace = "duty"`), and duty clamping such as `NewtonCurrentDutyClampingAPI` bounds that duty. Control laws that output an effort and effort clamping must not be combined with a motor.
- Added `newton:outputSpace` to `NewtonActuatorControlBaseAPI`, and so to every control law, which selects whether the control law outputs an effort (`"effort"`, the default) or a signed duty for a motor (`"duty"`); the units of the gains follow that space
  - Each clamping schema bounds one space, set by its type: `NewtonMaxEffortClampingAPI`, `NewtonEffortSpeedClampingAPI` and `NewtonPositionBasedClampingAPI` the effort, and `NewtonCurrentDutyClampingAPI` the duty.
- Added `newton:bias` to `NewtonPDControlAPI` and `NewtonPIDControlAPI`, the constant bias added to the output of the control law, an effort or a duty as set by `newton:outputSpace`
- Added `NewtonCurrentDutyClampingAPI`, the current and duty limits of the firmware of a servo, with `newton:maxCurrent` and `newton:maxDuty`
  - The current limit uses the firmware estimates `newton:ktEstimate` and `newton:resistanceEstimate`, by default the motor's `newton:kt` and `newton:resistance`, and the motor's supply voltage (`newton:voltageSource = "input"`) or `newton:voltageEstimate` (`"nominal"`). The current limit is skipped when `newton:maxCurrent` is 0 or the voltage estimate is at or below `newton:minVoltageEstimate`.
  - `NewtonPDControlAPI` with `newton:outputSpace = "duty"`, `newton:kp` set to the firmware gain times the error gain and `newton:kd = 0`, `NewtonCurrentDutyClampingAPI` and `NewtonDCMotorAPI` together model a BAM voltage-controlled servo without friction; its command delay is authored with `NewtonActuatorDelayAPI` and its armature on the joint.
- Added `NewtonPowerSupply`, an abstract base for power supplies shared by the motors of one or more actuators, and `NewtonDCSource`, an ideal voltage source behind a constant series resistance with `newton:nominalVoltage`, `newton:resistance` and `newton:busTimeConstant`
  - A motor draws from a power supply with its `newton:powerSupply` relationship, such as on `NewtonDCMotorAPI`, and then uses the supply's voltage instead of `newton:supplyVoltage`.
  - A net regenerative current raises the voltage of a `NewtonDCSource` above `newton:nominalVoltage`.
- Added `NewtonBattery`, a power supply modeled as an equivalent-circuit battery pack: an open-circuit voltage table over the state of charge (`newton:openCircuitVoltage`, `newton:stateOfChargeBreakpoints`) behind `newton:resistance` and the polarization pairs `newton:polarizationResistance` and `newton:polarizationTimeConstant`, with `newton:capacity`, `newton:coulombicEfficiency` and `newton:initialStateOfCharge`
  - The battery disconnects below `newton:minVoltage`, above `newton:maxVoltage` or when it runs empty, and accepts at most `newton:maxChargeCurrent` while charging.
  - All attributes are those of the whole pack, not of one cell, and `newton:capacity` is in ampere seconds.
- Deprecated `NewtonDCMotorClampingAPI` in favor of `NewtonEffortSpeedClampingAPI`, which defines the same clamp
  - Its name suggests a model of the motor, which `NewtonDCMotorAPI` now provides, while the clamp only bounds the effort by the effort-speed characteristic.
  - The validators report the old name as a warning, and their fix replaces it with the new one.
  - Consumers that read `NewtonDCMotorClampingAPI`, such as Newton's USD importer, should accept both names while the old one is deprecated.
- Deprecated `newton:constEffort` on `NewtonPDControlAPI` and `NewtonPIDControlAPI` in favor of `newton:bias`
  - With `newton:outputSpace = "duty"`, the bias is a duty, not an effort.
  - The validators report the old name as a warning, and their fix moves its value to `newton:bias`.
  - Consumers should read `newton:bias`, falling back to `newton:constEffort` while it is deprecated.

## Documentation

- Changed the example model format of `NewtonNeuralControlAPI` from TorchScript to ONNX, which Newton supports, and documented that the model must be trained for `newton:outputSpace`

## Fixes

- Fixed the API schema applicability validator raising an error, instead of validating the prim's other schemas, when an API schema's `apiSchemaCanOnlyApplyTo` names a type that OpenUSD cannot resolve, such as a TfType name rather than a schema name
  - Such schemas are not validated, like schemas that are not registered applied API schemas. Until OpenUSD 25.11, usdMtlx's `MaterialXConfigAPI` was declared this way.

# 0.8.0

## Features

- Added `newton:deterministic` to `NewtonSceneAPI`, which requests a reproducibility guarantee (`inherit`, `notGuaranteed`, `runToRun` or `gpuToGpu`) for the solver kernels
- Added `NewtonKaminoSccSceneAPI`, which extends a `PhysicsScene` with bilateral and shared unilateral SCC solver controls
  - Applying `NewtonKaminoSccSceneAPI` implicitly applies `NewtonKaminoSceneAPI` and `NewtonSceneAPI` as well
  - Defaults `newton:kamino:dynamicsSolver` to `"scc"`; authored values and earlier explicitly applied APIs take precedence
- Added dynamics solver selection, recovery times and speed caps, and contact and joint-limit compliance controls to `NewtonKaminoSceneAPI`
- Added `NewtonCollisionPipelineAPI`, which extends a `PhysicsScene` with Newton collision pipeline settings
  - Applying `NewtonCollisionPipelineAPI` implicitly applies `NewtonSceneAPI` as well
  - The schema is experimental, and its attributes may change without notice
- Added a validator that reports an error when API ordering prevents `NewtonKaminoSccSceneAPI` from selecting SCC
- Added a validator that reports an error when `newton:collision:maxTrianglePairs` or `newton:collision:maxShapePairs` is 0, or when `newton:collision:contactReport` is enabled while `newton:collision:contactMatching` is `"disabled"`
  - A fix sets a capacity of 0 to -1, so the engine chooses it.
- Added validators that report and migrate content which uses renamed attributes or API schemas
  - Renamed attributes should be authored with their new names, such as `newton:masses` rather than `physics:masses` on `NewtonPointsDeformableSimAPI`. Deprecated names are reported as warnings, and removed names as errors. A fix moves their values to the new names.
  - Renamed API schemas should be applied with their new names. Deprecated names are reported as warnings, and removed names as errors. A fix replaces the old names with the new ones.
- `NewtonMimicAPI` should only be applied to a single-DOF joint, a `PhysicsRevoluteJoint` or `PhysicsPrismaticJoint`, as its behavior on other joints is undefined. The validators now report it on other joints as a warning.
- Added a validator that reports token and string attribute values that are not one of the attribute's `allowedTokens`, including any element of a token or string array. A value equal to the schema fallback is accepted even when it is not an allowed token.
  - The new `SchemaMetadata` keyword selects it together with the hard limits validator.
- Added a validator that reports API schemas authored on prims they cannot be applied to, such as `NewtonJointAPI` on a prim that is not a `PhysicsJoint`. `ApplyAPI` refuses those prims, but authoring a schema in a prim's `apiSchemas` metadata does not.
  - The `SchemaMetadata` keyword selects it too.

## Documentation

- Clarified that the validators check content against the requirements of the Newton USD schemas, and not whether it simulates accurately

## Breaking Changes

- Renamed `physics:masses` to `newton:masses` on `NewtonPointsDeformableSimAPI`
  - The `physics:` namespace belongs to UsdPhysics and AOUSD, so a Newton schema should not define properties in it.
  - Assets that author `physics:masses` on prims with `NewtonPointsDeformableSimAPI` should rename the attribute to `newton:masses`. The validators report the old name, and their fix renames it.
  - Consumers that read `physics:masses` from these prims, such as Newton's USD importer, need a corresponding update to read `newton:masses`.

# 0.7.0

## Features

- Added automated validation for a subset of the Newton schemas
  - `NewtonSDFCollisionAPI`: `newton:sdfMaxResolution` must be divisible by 8. A fix rounds it to the nearest multiple of 8.
  - `NewtonMimicAPI`: `newton:mimicJoint` must target exactly one other joint, of the same joint type as the follower, unless the mimic is disabled
  - Any schema: authored values must lie within their attribute's hard limits. A value equal to the schema fallback is accepted even outside the hard limits, so sentinels such as `-inf` for `newton:contactGap` remain valid. Soft limits are not validated.
  - The validators are available through `UsdValidation` after importing `newton_usd_schemas.validators`, which requires OpenUSD 26.05 or newer, and 26.11 or newer for the fix. Importing `newton_usd_schemas` alone still only registers the schemas.
  - See [Validation](https://github.com/newton-physics/newton-usd-schemas/blob/main/docs/validation.md) for details
- Added the `usd` and `usdex` extras, which install `usd-core` or `usd-exchange` respectively as the OpenUSD runtime
  - The extras are optional, and should not be combined. Any other OpenUSD runtime can still be installed separately.
- Added support for Python 3.14, and removed the upper bound on the Python version
  - On Python 3.14, the `usd` extra installs `usd-core` 26.11 or newer, the first release with Python 3.14 wheels on all platforms.
  - The `usdex` extra fails to install on Python 3.14 and newer, and the `usd` extra on Python 3.15 and newer, until `usd-exchange` and `usd-core` support them. Any other OpenUSD runtime that supports them can still be installed separately.

# 0.6.0

## Features

- Added `NewtonVbdSceneAPI`, which further extends a `PhysicsScene` with Newton's VBD (Vertex Block Descent) solver configuration
  - Applying `NewtonVbdSceneAPI` implicitly applies the `NewtonSceneAPI` as well
  - Configures the compliant augmented Lagrangian method (ALM) path for rigid bodies, including body-body contact history for warm-starting and stiffness & damping for non-rod structural joint constraints.
  - Consumers constructing `SolverVBD` must pass `rigid_compliant_alm=True`. This runtime compatibility setting is intentionally not authored in USD.

# 0.5.0

## Features

- Added `NewtonCurvesDeformableMaterialAPI`, which extends the AOUSD proposed `PhysicsCurvesDeformableMaterialAPI` with damping attributes
- Added `NewtonPointsDeformableSimAPI`, which extends the AOUSD proposed Deformables schemas for particle simulation
  - Marks a `Points` prim as deformable simulation geometry. Particle positions, velocities, widths, and stable identifiers use the standard `UsdGeomPoints` `points`, `velocities`, `widths` (or `primvars:widths`), and `ids` attributes. Widths are diameters, so radius is `width / 2`.
  - As with the other `*DeformableSimAPI`, apply `PhysicsDeformableBodyAPI` to this prim or its parent to define the deformable body and associate it with a `Scene` prim via the `physics:simulationOwner` relationship on the body.
- Added `NewtonMPMSceneAPI`, which further extends a `PhysicsScene` with Newton's MPM solver configuration
  - Applying `NewtonMPMSceneAPI` implicitly applies the `NewtonSceneAPI` as well
- Added `NewtonMPMMaterialAPI`, which provides constitutive parameters for Newton's MPM solver
  - Applying this schema also applies `PhysicsMaterialAPI`, but it does not apply `NewtonMaterialAPI`, which describes surface-contact response.

## Fixes

- Document contact friction coefficients as length-dimensioned
  - `newton:torsionalFriction` and `newton:rollingFriction` were previously documented as dimensionless, but both are length-dimensioned in all solvers that use them.

# 0.4.1

## Fixes

- Fixed incorrect base type for `NewtonActuator`, it is now `UsdTyped` rather than a partially implemented `UsdGeomImagable`
  - This means actuators cannot be rendered in Hydra compatible viewers. If actuator manipulators are required, the viewer needs to handle them as a special case, or the content author needs to parent a `UsdGeomImagable` beneath them in the hierarchy.
- Improved `NewtonMimicAPI` documentation to clarify that the leader and follower must be the same joint type.
  - Multi-dof joint behavior remains undefined & unsupported

# 0.4.0

## Features

- Added `newton:jointsAddMobility` attribute to `NewtonArticulationRootAPI`
  - This attribute controls whether joints within this articulation add mobility or constrain it, which affects how engines should parse the articulation into their native formulation.
  - When false (default), joints constrain degrees of freedom between otherwise-free bodies.
  - When true, multiple single-DOF joints connecting the same body pair (stacked joints) add degrees of freedom to bodies that would otherwise be rigidly attached.
- Added `NewtonJointAPI`, which applies on top of a `PhysicsJoint`, providing joint configuration for armature, passive dynamics, and limit spring response
  - All attributes broadcast uniformly to every DOF of the joint.
  - If per-DOF variance is required for a multi-DOF joint, it is recommended to "break apart" the joint into a stack of single-DOF joints (i.e. revolute or prismatic), and set `NewtonArticulationRootAPI.newton:jointsAddMobility = True`.

# 0.3.1

## Fixes

- Renamed `newton:contactFrictionStiffness` to `newton:contactFrictionGain` on `NewtonMaterialAPI`; the parameter is a velocity-dependent friction gain, not a tangential stiffness

# 0.3.0

## Features

- Add contact response attributes (`contactStiffness`, `contactDamping`, `contactFrictionStiffness`, `contactAdhesion`) to `NewtonMaterialAPI` for describing how a material behaves on contact.
- Added `NewtonSiteAPI`, which can be applied to Gprims to declare a non-colliding, massless reference shape used for sensing, attachment, or coordinate queries.
  - `NewtonSiteAPI` and `NewtonCollisionAPI` are mutually exclusive; sites cannot be colliders
- Added `NewtonMassAPI`, which extends `PhysicsMassAPI`.
  - Author the double precision `newton:inertia` tensor to override `physics:diagonalInertia` / `physics:principalAxes`.
  - Author the `newton:massModel` mode as "shell", along with `newton:shellThickness`, when computing implicit mass & inertia of thin shells (hollow geometry). The default "solid" matches current UsdPhysics implicit mass expectations.
  - Applying `NewtonMassAPI` implicitly applies `PhysicsMassAPI` as well.
- Added `NewtonSDFCollisionAPI`, which extends `NewtonCollisionAPI` with attributes that configure SDF-based collision and optional hydroelastic contact.
  - Hydroelastic contact is opt-in via `newton:hydroelasticEnabled` (default `false`) on the same API; no separate hydroelastic API is required.
  - Applying `NewtonSDFCollisionAPI` implicitly applies `NewtonCollisionAPI` and `PhysicsCollisionAPI` as well.

## Fixes

- Removed unused dev dependencies

## Documentation

- Add Experimental Status notice to README.md
  - This project is currently in a v0.x development phase. The schemas are considered experimental & could change in future releases

# 0.2.0

## Features

- Added experimental `NewtonActuator` typed schema for actuating a `PhysicsRevoluteJoint` or `PhysicsPrismaticJoint`
  - Only single-DOF joint actuation is supported at this time.
    - Multi-DOF PhysicsJoints are not supported, even when locked via LimitAPIs to a single axis.
  - Actuators require a single control law via applied API
    - Chose one of `NewtonPDControlAPI`, `NewtonPIDControlAPI`, or `NewtonNeuralControlAPI` when authoring an actuator
    - Custom control laws can be implemented by inheriting `NewtonActuatorControlBaseAPI`
  - Actuators may optionally have any number of clamping operations via applied APIs
    - Apply any of `NewtonMaxEffortClampingAPI`, `NewtonDCMotorClampingAPI`, or `NewtonPositionBasedClampingAPI`
    - Custom clamping can be implemented by inheriting `NewtonActuatorClampingBaseAPI`
  - Control input delay can be added by applying `NewtonActuatorDelayAPI`
  - All actuator attributes use pure SI units (meters, radians, seconds, kg)
    - Rotational attributes use radians, diverging from `UsdPhysicsDriveAPI` which uses degrees

## Fixes

- Realigned torsional and rolling friction fallback values with Newton's ShapeConfig (matching MuJoCo's native defaults).

# 0.1.0

## Features

- Added a USD plugin which registers on module import
  - Important: Schemas must be registered _before_ the `Usd.SchemaRegistry` is initialized. Make sure to import the module very early in the process.
- Added `NewtonSceneAPI`, which applies on top of a `PhysicsScene` Prim, providing general attributes to control a Newton Solver
- Added `NewtonXpbdSceneAPI`, which further extends a `PhysicsScene` with Newton's XPBD (eXtended Position-Based Dynamics) solver configuration
  - Applying `NewtonXpbdSceneAPI` implicitly applies the `NewtonSceneAPI` as well
- Added `NewtonKaminoSceneAPI`, which further extends a `PhysicsScene` with Newton's Kamino solver configuration
  - Applying `NewtonKaminoSceneAPI` implicitly applies the `NewtonSceneAPI` as well
- Added `NewtonArticulationRootAPI`, which extends `PhysicsArticulationRootAPI` by allowing self collisions to be disabled
  - Applying `NewtonArticulationRootAPI` implicitly applies `PhysicsArticulationRootAPI` as well
- Added `NewtonCollisionAPI`, which extends `PhysicsCollisionAPI` with contact margin and gap (used during collision detection)
  - Applying `NewtonCollisionAPI` implicitly applies `PhysicsCollisionAPI` as well
- Added `NewtonMeshCollisionAPI`, which extends `PhysicsMeshCollisionAPI` with attributes to control mesh approximation algorithms
  - Only `convexHull` attributes exist for now
  - Applying `NewtonMeshCollisionAPI` implicitly applies all 3 of the other collision APIs as well
- Added `NewtonMaterialAPI`, which extends `PhysicsMaterialAPI` with additional torsional and rolling friction attributes
  - These are currently used by both the mujoco and xpbd solvers, though may be ignored by other solvers.
  - Applying `NewtonMaterialAPI` implicitly applies `PhysicsMaterialAPI` as well
- Added `NewtonMimicAPI` for authoring mimic/equality constraints between the DOFs of two `PhysicsJoint` prims
  - The mimic constraint enforces that `joint0 = coef0 + coef1 * joint1` for the joint DOFs, where `joint0` (the follower) is
    the joint to which this API is applied, and `joint1` (the leader) is specified via a `UsdRelationship`
