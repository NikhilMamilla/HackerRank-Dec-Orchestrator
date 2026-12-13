"""Exception categories. Every error carries a stable `kind` for traces and recovery decisions."""


class AgentError(Exception):
    kind = "agent_error"
    retryable = False

    def __init__(self, message: str, **details):
        super().__init__(message)
        self.details = details

    def to_dict(self) -> dict:
        return {"kind": self.kind, "message": str(self), "retryable": self.retryable, "details": self.details}


class ConfigError(AgentError):
    kind = "config"


class DataError(AgentError):
    """Malformed or missing input data."""
    kind = "data"


class SchemaViolationError(DataError):
    kind = "schema_violation"


class LeakageError(AgentError):
    """An evidence record dated after the cutoff reached a consumer. Always a bug."""
    kind = "leakage"


class SpecError(AgentError):
    """A semantic interpretation failed validation."""
    kind = "spec_invalid"


class InferenceError(AgentError):
    kind = "inference"


class InferenceUnavailable(InferenceError):
    kind = "inference_unavailable"
    retryable = True


class InferenceTimeout(InferenceError):
    kind = "inference_timeout"
    retryable = True


class InferenceRateLimited(InferenceError):
    kind = "inference_rate_limited"
    retryable = True


class InferenceSchemaError(InferenceError):
    kind = "inference_schema"


class BudgetExceeded(AgentError):
    kind = "budget_exceeded"


class UnsupportedConstraintStructure(AgentError):
    kind = "unsupported_constraints"


class CacheIntegrityError(AgentError):
    kind = "cache_integrity"
