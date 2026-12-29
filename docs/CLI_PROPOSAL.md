# Direct character lookup from the terminal

**Proposed for a future release.** Today the installed command is `warmane character Cylarin Icecrown`. See [current usage](OPERATIONS.md).

Make a name or Armory profile URL enough to look up a character after pip installation, with no server setup.

| Proposed command | Expected behavior |
| --- | --- |
| `warmane Cylarin` | Show a readable profile on Icecrown by default |
| `warmane Cylarin Lordaeron` | Override the default realm |
| `warmane https://armory.warmane.com/character/Cylarin/Icecrown/profile` | Extract name and realm and use the same lookup as above |
| `warmane Cylarin --gear` | Show equipment |
| `warmane Cylarin --talents` | Show available builds without guessing the active spec |
| `warmane Cylarin --achievements` | Show achievements and coverage |
| `warmane Cylarin --logs` | Show UwU encounter summaries |
| `warmane Cylarin --all` | Combine available character sections and flag missing data |
| `warmane Cylarin --json` | Emit machine-readable records without display formatting |
| `warmane population` | Alias for `warmane site population` |
| `warmane --help` and `warmane --version` | Show usage or installed version without network access |

The default profile should show name, realm, level, race, class, guild, GearScore, average item level, builds and snapshot time. Fetch extra sections only when requested. Decide how to combine flags and handle missing UwU spec IDs before implementation.

## Acceptance checks

- Share argument handling between `warmane` and `python -m warmane` in [the CLI](../warmane/core.py). Preserve existing subcommands, JSON output and exit codes. For a name matching a command, support the explicit `character` form.
- Validate the HTTPS Armory host and character profile path. Extract identifiers locally and never fetch an arbitrary input URL. Reuse existing client caching and pacing.
- Test both entry points offline with mocked responses, including realm overrides, malformed URLs, command-name collisions, partial coverage and JSON output.
