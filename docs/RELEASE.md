# Release and installation guide

## Install and migrate

Use Python 3.10 or newer in a fresh virtual environment. From the repository root, install the SDK and CLI with `python -m pip install .`. For the API and Discord extension together use `python -m pip install ".[all]"`. Existing `api` and `discord` extras remain available. The `test` extra is separate. No command or import changes are required for 0.6.0 users.

For a locally built release, install the wheel from the repository root.

```shell
python -m pip install --upgrade "dist/warmane_wrapper-0.10.0-py3-none-any.whl[all]"
python -m pip check
python -m warmane --version
warmane --help
```

The 0.10.0 public guild commands require a source install or matching wheel until publication. For characters named online, realms, cache or serve, use `warmane lookup NAME`. The portable ZIP includes the API and CLI dependencies. It requires the matching CPython version, OS and architecture. After extraction run `python -I -S . --version` in its top-level folder. Use the wheel for Discord bots.

## Try the examples

Run one example at a time after installation. Replace the example arguments with public character names. Character queries use normal provider pacing. Stop on denial, throttling or challenges.

```shell
python examples/basic_lookup.py Example
python examples/character_equipment.py Example --realm Icecrown
python examples/character_talents.py Example
python examples/raid_progression.py Example
python examples/bulk_lookup.py Example Second
python examples/error_handling.py Example
python examples/guild_dashboard.py "Example Guild"
```

The guild example reads only locally tracked snapshots. An empty result gives no information about current membership. See the [Discord example](../examples/discord_bot.py) for the extension and [SDK guide](PYTHON_SDK.md) for bot lifecycle and errors. Keep bot tokens out of version control.

## Local release checks

Follow [contributing](CONTRIBUTING.md) for the offline suites. Update the single version in warmane_tools/__init__.py, the latest changelog section, and wheel filenames in examples together. Use final SemVer tags such as v0.10.0. The release validator intentionally rejects prerelease and build metadata tags. Run from a clean checkout in an isolated environment.

```shell
python -m pip install ".[all,test]" build twine ruff mypy
python scripts/release_notes.py v0.10.0
ruff check --select E9,F63,F7,F82,F401 warmane warmane_tools examples tests scripts
mypy --ignore-missing-imports --explicit-package-bases warmane warmane_tools
python scripts/build_release.py
python -m twine check --strict dist/warmane_wrapper-0.10.0-py3-none-any.whl dist/warmane_wrapper-0.10.0.tar.gz
```

The builder stages package sources, README, packaging config and license files if present. It creates a source distribution, builds a wheel from that archive and tests a dependency bundle after extraction. Check each matching .sha256 file before distribution. On Linux run `sha256sum --check *.sha256` inside dist. In PowerShell compare `Get-FileHash -Algorithm SHA256` with its matching checksum file.

## Hosted checks and approval

1. CI runs the offline suites on Windows, Linux and macOS for Python 3.10 through 3.14. Windows and Linux use separate jobs per version. One ARM64 Mac runs all five versions in sequence and builds the macOS ZIP on Python 3.14 during release preparation. A retry of the Mac job repeats all five versions. The quality job validates the changelog, runs lint and type checks, audits the resolved Python 3.14 Linux runtime dependencies with pip-audit and builds distributions. The audit contacts the package index. No CI job requires player or bot credentials.
2. In Phase 7B, confirm licensing and redistribution rights, verify package name availability, protect release tags and review the exact commit. Push the reviewed tag only after authorization. The prepare workflow validates the tag, reruns CI and uploads internal artifacts. It builds CPython 3.14 bundles on each runner OS and selects one universal wheel and source archive from Linux.
3. Before enabling publication, verify that both environments allow only tags matching `v*`. TestPyPI uploads automatically after a confirmed dispatch and successful checks. Production PyPI requires approval by scarliere. The solo maintainer can approve their own production runs. Administrator bypass is disabled. The tag filter controls deployments only. Protect tag creation and changes separately. Configure a [trusted publisher](https://docs.pypi.org/trusted-publishers/) on each index for the actual owner, repository, publish.yml and corresponding environment. Twine uses short-lived OIDC credentials. Never commit upload tokens.
4. Only after those controls are verified, set the repository Actions variable ENABLE_PUBLISHING to true. Manually dispatch Publish approved release on the matching tag, entering that tag as confirmation. The run rebuilds and checks artifacts from the tag. Dispatch authorizes a public upload to TestPyPI. Inspect this run's artifacts before approving production. TestPyPI and PyPI consume the same files from this run.
5. After automatic TestPyPI publication, verify the uploaded wheel in a disposable environment, compare SHA-256 values, and test installation and CLI output. Approve production only after verification. GitHub release creation follows successful PyPI upload, combining the changelog section with generated release notes and attaching distributions, bundles and checksums. Turn off ENABLE_PUBLISHING as soon as the prepare job starts. The switch gates dispatch and does not cancel a run already admitted.

## Publisher configuration for scarliere/WarmaneWrapper

Use separate accounts on each index and configure each pending publisher while signed in to the intended owner account. The repository is public. Keep tokens and recovery codes off GitHub and out of this checkout.

| Setting | TestPyPI | PyPI |
| --- | --- | --- |
| Pending publisher form | [TestPyPI publishing](https://test.pypi.org/manage/account/publishing/) | [PyPI publishing](https://pypi.org/manage/account/publishing/) |
| Project | warmane-wrapper | warmane-wrapper |
| Owner | scarliere | scarliere |
| Repository | WarmaneWrapper | WarmaneWrapper |
| Workflow filename | publish.yml | publish.yml |
| GitHub environment | testpypi | pypi |

Use [repository environments](https://github.com/scarliere/WarmaneWrapper/settings/environments) for deployment approvals and [Actions variables](https://github.com/scarliere/WarmaneWrapper/settings/variables/actions) for the final switch. If self-review is blocked, a second eligible reviewer must be available before starting the dispatch. Leave the switch unset until both protection rules have been checked. The publishing workflow must be on the default branch and on the reviewed tag.

See [GitHub environment controls](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) and [PyPI pending publishers](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

## Automatic retries

[Retry transient CI failures](../.github/workflows/retry.yml) watches completed CI and Prepare release runs. It uses the default branch [retry script](../scripts/retry_ci.py) and never checks out a triggering pull request. The publishing workflow is excluded in full, including its nested preparation jobs.

A failed run qualifies when GitHub reports runner acquisition or infrastructure errors, or a checkout, Python setup or pip install step reports a recognized network error. Ordinary test, quality and dependency audit failures, manual cancellations and unidentified errors do not qualify. The workflow waits five minutes, checks that the original attempt is still current, then requests a rerun. A queued job must finish before the retry policy applies.

The budget is three retries per run, ending at attempt 4. Manual reruns also consume attempt numbers. If all failures qualify, GitHub reruns failed jobs and their dependents. For mixed failures, the script targets one eligible job per attempt so unrelated failures are preserved. [GitHub rerun semantics](https://docs.github.com/en/rest/actions/workflow-runs#re-run-failed-jobs-from-a-workflow-run) apply. To stop a pending retry, cancel the retry workflow during the delay.

Check the original run's attempt number with `gh run view RUN_ID --json attempt,status,conclusion`. A retry may still wait for a hosted runner. After the cap, inspect annotations and resolve the issue before manually starting a new run.

## Troubleshooting

- If the console command is missing, use `python -m warmane` and check the interpreter with `python -m pip show warmane-wrapper`.
- If a dependency wheel is unavailable, use a supported interpreter and platform. Never swap native modules between bundle targets.
- If publication stops after an upload, check both indexes and GitHub before retrying. Rerun only failed jobs from the same run for transient errors. Never overwrite existing versions or bypass duplicate-file checks. If published contents need a correction, release a new version.
- For dependency findings, review the affected version and upgrade or constrain the dependency, then rerun the audit. Do not bypass the release gate.
