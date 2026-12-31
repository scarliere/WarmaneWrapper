# Documentation index

Start with [the async SDK](PYTHON_SDK.md), the [Discord example](../examples/discord_bot.py) or the [quick start](../README.md). For maintenance use [contributing](CONTRIBUTING.md), [agent instructions](../AGENTS.md) and the [LLM context map](LLM_CONTEXT.md).

## Quick start

[Roadmap](ROADMAP.md) | [Release and migration guide](RELEASE.md) | [Examples](../examples/) | [Changelog](../CHANGELOG.md) | [Security](../SECURITY.md)

[All commands](../commands.md) | [Error codes](ERRORS.md) | [CLI quick lookup](CLI_PROPOSAL.md)

## Running code and design

See [operations](OPERATIONS.md) for package installation, APIs, tracking, Python releases and addon instructions.

| Question | Read |
| --- | --- |
| How does a request move through the wrapper? | [Architecture](ARCHITECTURE.md) |
| How should records from different providers fit together? | [Unified data specification](UNIFIED_DATA_SPEC.md) |
| Which JSON routes were sampled? | [Upstream OpenAPI](OPENAPI.yaml) and [sample extracts](SAMPLE_RESPONSES.md) |
| How do I interpret talents, gear and progression? | [Data schema](DATA_SCHEMA.md) |
| What does the separate collector add? | [Data comparison](DATA_COMPARISON.md) and [collector instructions](../scripts/all_possible_data/README.md) |

## Research and verification

| Question | Read |
| --- | --- |
| What was investigated? | [Discovery report](API_DISCOVERY.md) and [endpoint inventory](ENDPOINTS.md) |
| How do providers and other projects compare? | [Capability matrix](CAPABILITY_MATRIX.md) and [existing projects](EXISTING_PROJECTS.md) |
| Which conclusions remain uncertain? | [Data gaps](DATA_GAPS.md) and [discovery limitations](LIMITATIONS.md) |
| What are the access and caching constraints? | [Authentication](AUTHENTICATION.md) and [rate limits](RATE_LIMITS.md) |
| What was checked and what should be checked next? | [Checkpoint](CHECKPOINT.md) and [verification plan](VERIFICATION_PLAN.md) |

Discovery documents record observations at the time of research. The CLI and tests define current behavior. A documented provider route may be absent from the wrapper.
