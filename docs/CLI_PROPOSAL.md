# Direct character lookup from the terminal

Available from 0.6.0. Install the wheel or run `python -m pip install .` in a checkout. Both `warmane` and `python -m warmane` accept the same arguments.

| Command | Expected behavior |
| --- | --- |
| `warmane Cylarin` | Show a readable profile on Icecrown by default |
| `warmane Cylarin Lordaeron` | Override the default realm |
| `warmane https://armory.warmane.com/character/Cylarin/Icecrown/profile` | Extract name and realm and use the same lookup as above |
| `warmane Cylarin --gear` | Show equipment |
| `warmane Cylarin --talents` | Show available builds without guessing the active spec |
| `warmane Cylarin --json` | Emit machine-readable records without display formatting |
| `warmane population` | Alias for `warmane site population` |
| `warmane --help` and `warmane --version` | Show usage or installed version without network access |

The readable view uses one snapshot. Combine `--gear` and `--talents` for item IDs, enhancements and talent strings. Slot indices follow the provider. The active build is unknown. With `--json`, the full record array takes precedence over formatting options and includes any separate performance summary.

Use `warmane lookup site` for a name that matches a command. The explicit `warmane character site Icecrown` form retains JSON output. Profile URLs must match the HTTPS host and path shown above, with no query, fragment or additional realm argument. Only the extracted identifiers go to the normal fixed provider.

Exit codes are 0 for success, 1 for partial or failed data, and 2 for argument errors. Readable mode sends issues to stderr. JSON mode retains issues in each record.

## Future options

The proposed `--achievements`, `--logs` and `--all` shortcuts remain outside this release. Use `warmane character NAME REALM --sections progression` or `warmane uwu NAME REALM SPEC` for those separate sources.
