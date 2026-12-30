# Contributing

From the repository root, create an isolated Python 3.10+ environment. These PowerShell commands work without activating it.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[api,test,discord]"
.\.venv\Scripts\python.exe -B -m unittest -v
.\.venv\Scripts\python.exe -B -m unittest tests.sdk_integration tests.discord_integration tests.api_integration -v
.\.venv\Scripts\python.exe -B warmane.py --help
```

On macOS and Linux use `.venv/bin/python` in place of the Windows interpreter path. The pinned dependencies are shared with the collector. The wrapper needs no .env. Run commands from the root so Python can import both modules.

The API integration suite uses mocked upstream responses and an in-process ASGI test client. Windows asyncio needs a functioning local socket pair. Run this suite in a normal Python environment if sandbox socket creation stalls.

## Before submitting a change

- Keep the Python and CLI interfaces consistent. Check command help and exit codes. Preserve existing methods and field names or document a migration.
- For a changed parser, test a valid example and a missing or malformed field. For transport changes, exercise caching, pacing and denial behavior with mocked responses. Use synthetic identifiers.
- Review `git status --short` and `git diff --check`. Review staged changes with `git diff --cached --check`. Exclude private data and machine-specific files.
- Update the [user guide](../README.md) for visible changes and [checkpoint](CHECKPOINT.md) for completed tasks. Record any skipped checks.

## Reporting issues

Include the Python version, operation, sanitized status and a minimal synthetic example. Omit credentials and raw response captures. For an upstream refusal, report the status and stop. The [verification plan](VERIFICATION_PLAN.md) describes the limits of current evidence.

## Build a Python release

Install `python -m pip install build twine`, then run `python -B scripts/build_release.py` with the target interpreter and platform. Building needs pip, network access and compatible dependency wheels. The builder installs the wrapper with the api extra into a temporary directory, excludes console launchers and local origin metadata, and tests an extracted copy with system packages disabled. Use the universal wheel in dist/ for Python developers. Distribute the platform-specific ZIP and corresponding SHA-256 file from dist/. Do not include the addon, local database or test environment. Verify the hash with `Get-FileHash -Algorithm SHA256` on Windows.

## Versioning

Use [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html). Set the release number once in `warmane_tools.__version__`. Setuptools, `warmane.__version__`, the CLI and FastAPI use this value. Release builds use MAJOR.MINOR.PATCH with no leading zeros. Never change an already published version.

The public contract covers documented imports, method signatures, returned models, CLI flags, JSON records, exit codes and service endpoints. During initial 0.x development, increment MINOR for features or breaking changes and PATCH for compatible fixes. Document any breaking changes. Starting with 1.0.0, increment MAJOR for incompatible changes, MINOR for compatible features and deprecations, and PATCH for compatible fixes. Reset lower fields to zero when incrementing a higher field.

## Gear catalog

The wheel includes `warmane_tools/gear.json.gz`. It contains English equipment and gem names from [WoWSims WotLK](https://github.com/wowsims/wotlk/tree/563e4a08cb15729f1fdcbcf68e6d68224553bfef) (see [MIT notice](../LICENSE-WOWSIMS)), plus public Raiding [enchant labels](https://armory.raiding.site/api/enchants) and [gem effect mappings](https://armory.raiding.site/api/gems). The builder accepts only WoWSims gem items, discards ambiguous gem mappings and uses effect labels for shared enchant codes. Never assume that every entry in the gem reference is a gem.

To refresh manually, use that WoWSims checkout and UTF-8 exports of `warmane reference gems` and `warmane reference enchants`. Stop on upstream refusal or throttling. From the wrapper root run:

```shell
python scripts/build_gear_catalog.py PATH_TO_WOWSIMS gems.json enchants.json
```

Check gem stat indices against WoWSims `proto/common.proto` and special enchant descriptions against the spell tooltips when refreshing inputs.

Run the offline suites and inspect catalog counts before committing. Release builds use the checked-in catalog and need no provider requests.
