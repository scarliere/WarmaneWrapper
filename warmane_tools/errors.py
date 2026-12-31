"""Stable public codes for errors and partial results."""
from enum import Enum, unique


@unique
class ErrorCode(Enum):
    # Input and setup
    KHADGAR = "Invalid command or lookup input. Check the arguments, name and realm."
    MEDIVH = "Invalid client settings. Use a nonnegative queue size and a positive, finite timeout."
    TIRION = "The client has closed. Make requests inside the client context."
    BRANN = "The saved page or addon export could not be parsed. Check its format and completeness."
    MIMIRON = "Optional API dependencies are missing. Install warmane-wrapper[api] to run the service."
    GAZLOWE = "The export destination already exists. Choose a new filename to preserve the original."
    HEMET = "A local file could not be read or written. Check its path and permissions."

    # Requests and access
    CHROMIE = "Another local lookup reserved this provider. Wait for it to finish or retry after the displayed delay."
    NOZDORMU = "The provider returned HTTP 429. Respect the minimum wait. This client stays suspended for that provider."
    GALLYWIX = "The local request queue is full. Wait for a pending lookup to finish."
    GARROSH = "The provider denied access or required a browser challenge. Stop requests to this provider."
    JAINA = "The provider request timed out. Check connectivity and try later."
    THRALL = "The network request failed. Check connectivity and DNS before retrying."
    MAIEV = "Raiding has no cached profile and Armory could not supply one. Check the name and realm. No refresh time is known."
    VALEERA = "The requested resource returned HTTP 404. Check the resource and realm."
    WRATHION = "The provider redirected the request. The wrapper does not follow redirects. Check the endpoint."
    DEATHWING = "The provider returned a server error. Try again later."
    SYLVANAS = "The provider returned another unexpected HTTP status. Check the reported status before retrying."

    # Responses and coverage
    KALECGOS = "The provider returned an unexpected content type. Check for a changed endpoint or outage."
    YSERA = "The response could not be parsed or validated. Check for an updated wrapper if this persists."
    ONYXIA = "The returned identity differs from the request. Check spelling and realm. The mismatched data was discarded."
    ANDUIN = "Some page data is missing or inconsistent. Treat the visible results as partial."
    VARIAN = "The visible roster differs from the listed count. Use get_guild to inspect visible members."
    UTHER = "Equipment or talent data is incomplete. Treat missing fields as unknown."
    MAGNI = "Equipment is missing from the snapshot. Use the remaining character fields."
    MALFURION = "Talents are missing from the snapshot. Use the remaining character fields."
    CHO = "Achievement coverage is unavailable or incomplete. Missing achievements are unknown."
    REXXAR = "No public PvP summary is visible. Do not assume zero kills."
    VOLJIN = "The performance summary is invalid. Use the remaining profile fields."
    VASHJ = "No log specialization was reported. Supply a specialization index of 1, 2 or 3."

    # Local state
    RHONIN = "The bundled gear catalog is missing or damaged. Reinstall warmane-wrapper to restore gear labels."
    BOLVAR = "Local storage is unavailable. Check database permissions, disk space and locks. Preserve tracked history."
    MURADIN = "The history write failed. Check the database before relying on tracking."
    ALEXSTRASZA = "The provider prohibits retention. Use the current result without saving it."

    def message(self, detail: str | None = None) -> str:
        return f"[{self.name}] {detail or self.value}"


class CodedError(Exception):
    default_code = ErrorCode.KHADGAR

    def __init__(self, *args, code: ErrorCode | None = None):
        super().__init__(*args)
        self.code: str = (code or self.default_code).name

    def __str__(self):
        return ErrorCode[self.code].message(super().__str__())


class WarmaneError(CodedError):
    """A provider or local storage failure."""
    default_code = ErrorCode.BOLVAR


class InvalidInput(CodedError, ValueError):
    """Invalid arguments or saved input."""


class ClientClosed(CodedError, RuntimeError):
    default_code = ErrorCode.TIRION


class IdentityMismatch(ValueError):
    """A provider returned a different profile."""
