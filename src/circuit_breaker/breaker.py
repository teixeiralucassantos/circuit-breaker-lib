"""Circuit breaker: protege uma chamada instavel (ex.: um servico externo
caindo) parando de tentar por um tempo apos falhas consecutivas, e
testando com cautela (half-open) antes de voltar a fechar o circuito --
o padrao classico de resiliencia (Netflix Hystrix, Polly).
"""
from __future__ import annotations

import time
from enum import Enum
from typing import Callable, TypeVar

T = TypeVar("T")


class CircuitState(str, Enum):
    CLOSED = "closed"        # operando normalmente
    OPEN = "open"             # parou de tentar, falhando rapido
    HALF_OPEN = "half_open"  # testando com cautela se o servico voltou


class CircuitOpenError(RuntimeError):
    pass


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 5,
        open_duration_seconds: float = 30.0,
        success_threshold: int = 2,
        clock: Callable[[], float] = time.monotonic,
    ):
        if failure_threshold <= 0 or success_threshold <= 0:
            raise ValueError("failure_threshold e success_threshold devem ser positivos")
        self.failure_threshold = failure_threshold
        self.open_duration_seconds = open_duration_seconds
        self.success_threshold = success_threshold
        self._clock = clock

        self._state = CircuitState.CLOSED
        self._consecutive_failures = 0
        self._consecutive_successes = 0
        self._opened_at: float | None = None

    @property
    def state(self) -> CircuitState:
        if self._state == CircuitState.OPEN and self._clock() - self._opened_at >= self.open_duration_seconds:
            self._state = CircuitState.HALF_OPEN
            self._consecutive_successes = 0
        return self._state

    def call(self, fn: Callable[[], T]) -> T:
        current_state = self.state
        if current_state == CircuitState.OPEN:
            raise CircuitOpenError("circuito aberto: chamada bloqueada sem tentar o servico")

        try:
            result = fn()
        except Exception:
            self._record_failure()
            raise
        else:
            self._record_success()
            return result

    def _record_failure(self) -> None:
        self._consecutive_successes = 0
        if self._state == CircuitState.HALF_OPEN:
            self._open()
            return
        self._consecutive_failures += 1
        if self._consecutive_failures >= self.failure_threshold:
            self._open()

    def _record_success(self) -> None:
        self._consecutive_failures = 0
        if self._state == CircuitState.HALF_OPEN:
            self._consecutive_successes += 1
            if self._consecutive_successes >= self.success_threshold:
                self._close()

    def _open(self) -> None:
        self._state = CircuitState.OPEN
        self._opened_at = self._clock()

    def _close(self) -> None:
        self._state = CircuitState.CLOSED
        self._consecutive_failures = 0
        self._consecutive_successes = 0
        self._opened_at = None
