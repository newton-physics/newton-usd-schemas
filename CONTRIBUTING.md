# Contributing to newton-usd-schemas

If you are interested in contributing to newton-usd-schemas, your contributions will fall
into three categories:
1. You want to report a bug, feature request, or documentation issue
2. You want to implement a feature or bug-fix for an outstanding issue
3. You want to propose a new Feature and implement it

In all cases, first search the existing [GitHub Issues](https://github.com/newton-physics/newton-usd-schemas/issues) to see if anyone has reported something similar.

If not, create a new [GitHub Issue](https://github.com/newton-physics/newton-usd-schemas/issues/new/choose) describing what you encountered or what you want to see changed. If you have feedback that is best explained in code, feel free to fork the repository on GitHub, create a branch demonstrating your intent, and either link it to the GitHub Issue or open a Pull Request back upstream. See [Code Contributions](#code-contributions) for more details.

Whether adding details to an existing issue or creating a new one, please let us know what companies are impacted.

## Code contributions

If you want to implement a feature, or change the logic of existing features, you are welcome to modify the code on a personal clone/mirror/fork. See [Building](#building) for more details.

If you want to contribute your changes back upstream, please first start a GitHub Issue as described above.

If you intend to submit a Pull Request:
- First, ensure alignment with the Code Owners on the associated Issue, to avoid redundant work or wasted iterations.
- Develop your changes on a well named [development branch](#development-branches) within your personal clone/mirror/fork.
- Run all test suites locally and ensure passing results in your dev environment.
- Add or update tests that are as thorough as the existing test suites, as described in [Test Requirements](#test-requirements).
- Add changelog entries as described in [Changelog](#changelog).
- Fill in the [PR template](.github/PULL_REQUEST_TEMPLATE.md), including its checklist. When opening the PR with `gh pr create --body` or `--fill`, the template is not applied automatically, so copy it into the body.
- Be prepared to sign the Newton Contributor License Agreement, see below.

Please note that in some cases, we may not merge GitHub Pull Requests directly. We will take suggestions under advisement and discuss internally. We may rebase your commits to provide alignment with internal development branches.

### Contributor License Agreement

All contributions to this project require a signed Contributor License Agreement (CLA) on file, see [Legal Requirements](https://github.com/newton-physics/newton-governance/blob/main/CONTRIBUTING.md#legal-requirements) in the Newton contribution guidelines.

Newton repositories use [EasyCLA](https://lfcla.com/) for managing CLAs. You may sign the appropriate CLA in a pull-request workflow; see [the EasyCLA documentation](https://docs.linuxfoundation.org/lfx/easycla/v2-current/contributors) for instructions.

### Branches and Versions

The default branch is named `main` and it is a protected branch. Our CI Pipeline automatically builds and tests all changes from this branch on both Windows and Linux. However, all new features target the `main` branch, and we may merge code changes to this branch at any time; it is not guaranteed to be stable/usable and may break API/ABI regularly.

We advise to use an official published wheel of the newton-usd-schemas, or source from the GitHub tag associated with it, to ensure stability.

### Development Branches

For all development, changes are pushed into a branch in personal development forks, and code is submitted upstream for code review and CI verification before being merged into `main` or the target release branch.

We do not enforce any particular naming convention for development branches, other than avoiding the reserved branch patterns `main` and `production/*`. We recommend using legible branch names that imply the feature or fix being developed.

All code changes must contain either new unittests, or updates to existing tests, and we won't merge any code changes that have failing CI pipelines or sub-standard code coverage.

## Changelog

Each PR adds its changelog entries to `CHANGELOG.md` under an `# Unreleased` heading at the top of the file. Create the heading if it does not exist. Do not add a version heading or bump the version; that happens during [release preparation](#release-preparation).

Entries must match the voice of the existing changelog. Read the most recent releases before writing yours:

- File entries under `## Features`, `## Fixes`, `## Documentation`, or `## Breaking Changes`.
- Wrap schema, attribute, token, and prim type names in backticks.
- Use nested bullets for consequences, caveats, and migration notes that users need. Leave implementation details to the PR description.

Skip the entry only for changes that fit none of those sections, such as test-only changes or internal refactors, and say so in the PR description.

### Release Preparation

The release preparation PR renames `# Unreleased` to the new version. Before it does, it reviews every commit merged since the previous release tag and backfills entries for changes that were missed during review. It may also reword entries in that release for a consistent voice, or merge related entries so the release reads as one coherent story. Unreleased entries are not final until the release ships.

## Developing

This project uses [uv](https://docs.astral.sh/uv/) as the primary dev tool and [poethepoet](https://github.com/nat-n/poethepoet) for command automation.

If you do not have `uv` installed, see the [development requirements](#development-requirements).

### Quick Start

Once `uv` is installed, you can use the following commands:

```bash
# Build the project
uv build

# Run linting
uv run --group dev poe lint

# Run tests
uv run --group dev poe test
```

The `dev` group includes an OpenUSD runtime and `usd-validate`, through the extras defined in `pyproject.toml`.

### Development Requirements

To use the build scripts locally, you need uv installed:

**Linux/macOS:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows:**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### Common Commands

- Update dependencies: Edit `pyproject.toml` and then run `uv lock`
- Build the sdist and wheel: `uv build`
- Build just the wheel: `uv build --wheel`
- Run linting: `uv run --group dev poe lint`
- Run tests: `uv run --group dev poe test`
- Run auto-formatters: `uv run --group dev poe format`

## Changing Schemas

The schemas are defined in `newton_usd_schemas/resources/newton/schema.usda`. The plugin, `newton_usd_schemas/resources/generatedSchema.usda` and `newton_usd_schemas/resources/plugInfo.json`, and the schemas' public API, the Python classes in `newton_usd_schemas/_impl` and the C++ headers in `include/newton_usd_schemas`, are generated from it by `usdexGenSchema`, which runs OpenUSD's `usdGenSchema` as bundled with the [OpenUSD Exchange SDK](https://docs.omniverse.nvidia.com/usd/code-docs/usd-exchange-sdk/latest/docs/schema-development.html). Change `schema.usda`, never the generated files.

The build regenerates them, so `uv sync`, `uv run` and `uv build` regenerate them after `schema.usda` changes. They can also be regenerated explicitly:

```bash
uv run --group dev poe generate-schema
```

The generated files are committed, so that the plugin and its API can be read on GitHub as OpenUSD and applications load them, and CI checks that they match `schema.usda`. The build generates them with the `usd-exchange` that the build hook in `pyproject.toml` pins, which is the version in `uv.lock`, so update both together. `usd-exchange` publishes no wheels for macOS, so a build on macOS does not regenerate them, and uses the generated files in the repository instead.

`schema.usda` is in a `newton` directory, as OpenUSD's own schemas are, so that other schemas can sublayer it as `@newton/schema.usda@`, as `schema.usda` sublayers `@usdPhysics/schema.usda@`. `usdGenSchema` resolves those paths in the resource directories of the registered schema plugins, which for Newton is `newton_usd_schemas/resources`, as OpenUSD's own plugins keep theirs in a `resources` directory, so register the Newton plugin, e.g. with `PXR_PLUGINPATH_NAME`, when generating a schema that sublayers it.

When adding a schema, set its `className` customData to its name without the `Newton` prefix, e.g. `string className = "SceneAPI"` for `NewtonSceneAPI`, so that its TfType and C++ class, which `usdGenSchema` names `libraryPrefix` + `className`, are named after the schema, and its Python class `<Name>`, as the others are. `tests/test_plugin.py` checks the TfTypes. If its name starts with an acronym, also set its `fileName` customData in camel case, e.g. `string fileName = "mpmSceneAPI"` for `NewtonMPMSceneAPI`, as `usdGenSchema` would otherwise name its header and module `mPMSceneAPI`. When adding a property, set its `apiName` customData to its name without the `newton:` namespace, in camel case, e.g. `string apiName = "timeStepsPerSecond"` for `newton:timeStepsPerSecond`, which names its methods, e.g. `GetTimeStepsPerSecondAttr()`. `tests/test_schema_classes.py` checks the classes and methods of every schema and property, so a new schema or property needs no new tests of its API.

`usdGenSchema` does not keep the full `doc` of a schema or property in `generatedSchema.usda`, as for any OpenUSD schema. It keeps the first sentence as `userDocBrief` customData instead, which applications may show to users, so write the first sentence of each `doc` to stand on its own. To brief it differently, author `userDocBrief` in its customData.

## Testing

The unittests can be run in several ways:

```bash
# via uv
uv run --group dev poe test

# in an activated venv
poe test

# individual test discovery
poe test -k test_plugin.TestNewtonPlugin.test_newton_plugin_registered
```

### Test Requirements

New and changed schemas must be tested as thoroughly as the existing suites in `tests/`. This is a merge requirement, not a guideline. The schemas are codeless, so the coverage report does not measure them, and a passing coverage check does not show that a schema change is tested.

Before writing tests, read the existing suites for similar schemas and match their structure and depth. For each schema, the tests must verify:

- Registration, including both the plugin type name and the schema type name.
- Application, including any built-in or auto-applied APIs and the properties they bring.
- Applicability, including prim types the schema must not apply to.
- Every property, each in its own test: absent before the schema is applied, unauthored with the expected fallback value after it is applied, and authorable with a new value. Also check allowed tokens, hard and soft limits, and relationship targets where the schema defines them.

Changes to existing schemas update the matching tests so they still cover every property. Removed or renamed properties need tests that confirm the old name is gone.

Write the tests with the schemas' generated API: apply and define schemas with their classes, e.g. `SceneAPI.Apply(prim)`, get and create properties with their accessors, e.g. `SceneAPI(prim).GetTimeStepsPerSecondAttr()`, and use `Tokens` for schema names and token values, e.g. `prim.HasAPI(Tokens.NewtonSceneAPI)`. Use OpenUSD's schema classes the same way for its schemas, e.g. `UsdGeom.Xform.Define(stage, path)` and `UsdPhysics.MassAPI(prim).GetMassAttr()`. Use strings only for what no API can express, such as registered type names, removed properties, and deliberately invalid content. The exception is `tests/test_schema_names.py`, which lists every schema's property names and allowed tokens as strings, as they are the file format: update it when adding, renaming, or removing a property or allowed token.

Reviewers must confirm that the tests in a PR meet this bar by comparing them against the existing suites. A passing CI run is not enough.

## Validators

The validators in `newton_usd_schemas/validators` check content against requirements of the Newton USD schemas that OpenUSD cannot express in the schema itself, such as an attribute value that must be divisible by 8, or a relationship that must target a particular kind of prim. Add a validator when the schema documents a requirement, and Newton rejects or misinterprets content that breaks it. Requirements that are not specific to Newton, such as hard limits, should also be proposed to OpenUSD.

Passing the validators means content meets these requirements, not that it simulates accurately. A validator's `doc`, messages, and changelog entry state the requirement it checks, and do not describe content as physically valid, accurate, or simulation ready.

### Adding a Validator

1. Write a check function in the module for its topic, such as `_collision.py` or `_joints.py`, or in a new module for a new topic. It takes a `Usd.Prim` and a `TimeRange`, and returns a list of `Finding`s: one per problem, each with a stable error name, the property at fault as its site, and a message that names the property, the prim and the problem. It returns no findings for prims the requirement does not apply to. It reads properties with the schemas' generated accessors, e.g. `MimicAPI(prim).GetMimicJointRel()`, and names schemas and properties with `Tokens`, keeping strings only for the old names of renamed schemas and properties, whether deprecated or removed, as they must keep working once their tokens are removed. A finding is an error unless its severity is `UsdValidation.ValidationErrorType.Warn`, which is for deprecated content that still works, and for content that some engines cannot honor as authored. A blocked attribute resolves to `None`, so handle that as Newton does, usually by treating the value as unauthored. If the requirement applies to time-sampled values, check the default value when `time_range.include_default` is true, and every time sample in `time_range.interval`.
2. At the end of the module, register it with `register_prim_validator("<Name>Validator", native_prim_task(check_<name>))`, and define its full name as `<NAME>_VALIDATOR = validator_name("<Name>Validator")`. Import a new module, and export the name, from `validators/__init__.py`, since importing that package is what registers the validators.
3. Declare the validator in `validators/plugInfo.json`, under the same `<Name>Validator` key:
   - `doc`: the requirement, in one or two sentences.
   - `keywords`: a topic keyword such as `NewtonJoints`, and, for a validator of a single schema, the schema name, such as `NewtonMimicAPI`. Every validator also gets the `NewtonValidators` keyword, which is declared once for the whole plugin. A generic validator of schema metadata, such as the hard limits validator, also gets the `SchemaMetadata` keyword.
   - `schemaTypes`: for a validator of a single API schema, its TfType name, such as `NewtonMimicAPI`, so that it only runs on prims with that schema. The Newton schemas' TfTypes are named after the schemas, but OpenUSD's are not, e.g. `UsdPhysicsMassAPI` for `PhysicsMassAPI`.
   - `isTimeDependent`: `true` if the check validates values at the times in its `time_range`, such as time-sampled attribute values. When `UsdValidation` validates a list of time codes, it runs time dependent validators once for each, and other validators once with the whole time range. A check that is not time dependent can still read time samples to decide whether a requirement applies, as the mimic validator does with `newton:mimicEnabled`.
4. To add a fixer, declare it as a list of `Fixer`s from `validators/_registration.py`, each with a name, a description, its fix and can-apply functions, and the `errorName` of the findings it fixes, and pass `native_fixers(<list>)` as the third argument of `register_prim_validator`. Both functions are called with the error, the edit target and the time code; the fix must author in the edit target it is given, and return whether it succeeded. `native_fixers` only builds `UsdValidation.ValidationFixer`s when `SUPPORTS_PYTHON_FIXERS` is true, since Python fixers require OpenUSD 26.11 or newer. See `_collision.py` for an example.
5. Wrap the validator as a usd-validate rule in `validators/_usd_validate.py`: subclass `UsdValidatorAdapter`, set `task = staticmethod(native_prim_task(check_<name>))`, return `<NAME>_VALIDATOR` from `validator_name`, and add the rule to `Plugin.rules` with its category. The category is the topic keyword, or `Basic` for a requirement that is not specific to Newton. usd-validate runs the task when the `UsdValidation` validator is not registered. For a validator with fixers, also set `fixers = <list>`, as `SdfMaxResolutionChecker` does, so that the rule suggests the same fixes on OpenUSD versions without Python fixers. Where a rule belongs in the long term is a judgement call. A validator that stands in for a generic OpenUSD validator, such as the hard limits validator, belongs in OpenUSD and usd-validate, not here. Once usd-validate has its own rule for the OpenUSD validator, the validator gets no Newton rule, since both would report the same issues: add it to `GENERIC_VALIDATOR_RULES` in `tests/test_usd_validate_plugin.py`, with the name of usd-validate's rule, instead. Until then, give it a Newton rule in `Basic`, and deprecate that rule once the minimum supported usd-validate release includes its own.
6. Add a changelog entry under `## Features` that states the requirement.

`docs/validation.md` describes how to run the validators, not what each one checks, so a new validator does not usually change it: its `doc` in `plugInfo.json` and its changelog entry describe its requirement. Update `docs/validation.md` only when a change affects how all of the validators are run or selected, such as a new OpenUSD version requirement or a new kind of keyword.

### Renames and Deprecations

Rename a property or schema by deprecating the old name first, keeping it defined until a later release removes it, and add a validator so existing content can be migrated. While the old name is still defined, the validator reports content that uses it as a warning. Once the old name is removed, the validator reports it as an error, since the content's values are then ignored.

Mark the deprecated schema or property with `usdexDeprecated` in its customData, set to what replaces it, e.g. ``string usdexDeprecated = "Use `newton:bias` instead."``. Its C++ class or accessors are then `[[deprecated]]`, its Python class or accessors issue a `DeprecationWarning` with that note, and its documentation ends with it. The schema registry doesn't keep it, so also set its `userDocBrief` to e.g. ``"Deprecated: use `newton:bias` instead."``, which applications show their users. A provisional schema or property is marked with `usdexExperimental` the same way, which only notes it in its documentation.

To rename an attribute, add the rename to `RENAMED_ATTRIBUTES` in `validators/_migration.py`. If the schema is new to it, also add the schema's TfType name to the `schemaTypes`, and its name to the `keywords`, of `RenamedAttributesValidator` in `validators/plugInfo.json`. The validator then reports content that still uses the old name, and its fixer renames it. The tests check every rename in `RENAMED_ATTRIBUTES`, and that `plugInfo.json` lists the same schemas, so a rename needs no new tests. Note in the changelog entry, under `## Features` while the old name is deprecated and under `## Breaking Changes` once it is removed, that the validators report and fix the old name.

To rename an API schema, add the rename to `RENAMED_API_SCHEMAS` in `validators/_migration.py`. If the schema also renames attributes, add them to `RENAMED_ATTRIBUTES` under the new schema name: once the schema is migrated, the attribute validator migrates them. The tests check every rename in `RENAMED_API_SCHEMAS` too, so this needs no new tests either.

Breaking changes that are not plain renames, such as moving settings to another prim, get their own validator with the `NewtonMigration` keyword. Build it on a plain migration function that its fixer calls, as `rename_attribute` and `rename_api_schema` are, so that the migration does not depend on how it is run.

### Validator Tests

Test each validator in its own `tests/test_validator_<name>.py`, using `ValidatorTestCase` from `tests/validator_test_case.py`, which skips the tests when Python validators are not supported. The tests must cover:

- Valid and invalid content, each in its own test, checking the error name and site of every finding.
- Prims the validator must ignore, such as prims without its schema.
- The default value and time samples, for a time dependent validator.
- Selection by each of its keywords.
- The fixer, if any, on a file backed stage, since applying a fixer saves the edit target layer. Skip these tests when `SUPPORTS_PYTHON_FIXERS` is false.

Also add the validator to the metadata and keyword tests in `tests/test_validators_plugin.py`, and its rule to `tests/test_usd_validate_plugin.py` and to the rule tests in `tests/test_usd_validate_rules.py`. The plugin tests check that every validator in `validators/plugInfo.json` is run by exactly one rule. The rule tests run each rule both with the `UsdValidation` validator and with its task, and cover its issue, its category and its fix.
