"""Circuit breaker: protege chamadas instaveis com os estados closed/open/half-open."""

from .breaker import CircuitBreaker, CircuitOpenError, CircuitState

__all__ = ["CircuitBreaker", "CircuitOpenError", "CircuitState"]
