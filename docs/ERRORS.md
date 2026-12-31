# Warmane error codes

Run `warmane errors` for the full list or `warmane errors chromie` for one explanation. Both work offline. Names are case-insensitive in the CLI. Starting with 0.11.0, the same codes appear in SDK exceptions, CLI messages, record issues and Discord replies.

`[CHROMIE] ... Retry in 47 seconds.` means a local reservation blocked this request. `[NOZDORMU]` means the provider actually rate-limited requests. Only use a countdown when the error supplies one. `[MAIEV]` has no known refresh time.


## Input and setup

| Code | Meaning and next step |
| --- | --- |
| `KHADGAR` | Invalid command or lookup input. Check the arguments, name and realm. |
| `MEDIVH` | Invalid client settings. Use a nonnegative queue size and a positive, finite timeout. |
| `TIRION` | The client has closed. Make requests inside the client context. |
| `BRANN` | The saved page or addon export could not be parsed. Check its format and completeness. |
| `MIMIRON` | Optional API dependencies are missing. Install warmane-wrapper[api] to run the service. |
| `GAZLOWE` | The export destination already exists. Choose a new filename to preserve the original. |
| `HEMET` | A local file could not be read or written. Check its path and permissions. |

## Requests and access

| Code | Meaning and next step |
| --- | --- |
| `CHROMIE` | Another local lookup reserved this provider. Wait for it to finish or retry after the displayed delay. |
| `NOZDORMU` | The provider returned HTTP 429. Respect the minimum wait. This client stays suspended for that provider. |
| `GALLYWIX` | The local request queue is full. Wait for a pending lookup to finish. |
| `GARROSH` | The provider denied access or required a browser challenge. Stop requests to this provider. |
| `JAINA` | The provider request timed out. Check connectivity and try later. |
| `THRALL` | The network request failed. Check connectivity and DNS before retrying. |
| `MAIEV` | Raiding has no cached profile and Armory could not supply one. Check the name and realm. No refresh time is known. |
| `VALEERA` | The requested resource returned HTTP 404. Check the resource and realm. |
| `WRATHION` | The provider redirected the request. The wrapper does not follow redirects. Check the endpoint. |
| `DEATHWING` | The provider returned a server error. Try again later. |
| `SYLVANAS` | The provider returned another unexpected HTTP status. Check the reported status before retrying. |

## Responses and coverage

| Code | Meaning and next step |
| --- | --- |
| `KALECGOS` | The provider returned an unexpected content type. Check for a changed endpoint or outage. |
| `YSERA` | The response could not be parsed or validated. Check for an updated wrapper if this persists. |
| `ONYXIA` | The returned identity differs from the request. Check spelling and realm. The mismatched data was discarded. |
| `ANDUIN` | Some page data is missing or inconsistent. Treat the visible results as partial. |
| `VARIAN` | The visible roster differs from the listed count. Use get_guild to inspect visible members. |
| `UTHER` | Equipment or talent data is incomplete. Treat missing fields as unknown. |
| `MAGNI` | Equipment is missing from the snapshot. Use the remaining character fields. |
| `MALFURION` | Talents are missing from the snapshot. Use the remaining character fields. |
| `CHO` | Achievement coverage is unavailable or incomplete. Missing achievements are unknown. |
| `REXXAR` | No public PvP summary is visible. Do not assume zero kills. |
| `VOLJIN` | The performance summary is invalid. Use the remaining profile fields. |
| `VASHJ` | No log specialization was reported. Supply a specialization index of 1, 2 or 3. |

## Local state

| Code | Meaning and next step |
| --- | --- |
| `RHONIN` | The bundled gear catalog is missing or damaged. Reinstall warmane-wrapper to restore gear labels. |
| `BOLVAR` | Local storage is unavailable. Check database permissions, disk space and locks. Preserve tracked history. |
| `MURADIN` | The history write failed. Check the database before relying on tracking. |
| `ALEXSTRASZA` | The provider prohibits retention. Use the current result without saving it. |

## Using codes in Python

```python
import asyncio
from warmane import ErrorCode, InvalidInput, RateLimited, WarmaneError, get_character

try:
    player = asyncio.run(get_character("Example"))
except RateLimited as error:
    print(error)  # Includes the wait when known
    delay = error.retry_after  # Whole seconds or None
except (InvalidInput, WarmaneError) as error:
    print(error.code, ErrorCode[error.code].value)
else:
    print(player.name)
```

Use `error.code` for decisions and `str(error)` for the full message. Use `ErrorCode[error.code].value` for a general explanation without the player name. Existing exception handlers still work. `InvalidInput` inherits `ValueError` and `ClientClosed` inherits `RuntimeError`. See [SDK pacing](PYTHON_SDK.md#error-handling-and-pacing).

## Partial results and HTTP

Check each record's `status` and `issues`. A partial record may include usable fields. Each issue starts with a bracketed code. Preserve successful sibling records. The local API keeps its HTTP status codes. Invalid lookup and local storage responses include a `code` alongside `detail`. FastAPI request validation keeps its field errors and adds the `X-Warmane-Error` header.

The catalog covers errors and warnings handled by the wrapper. Python import errors, process interruptions, unexpected bugs and failures inside external tools keep their original diagnostics.
