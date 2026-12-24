import pytest

from circuit_breaker.breaker import CircuitBreaker, CircuitOpenError, CircuitState


def _failing_call():
    raise RuntimeError("servico fora do ar")


def _ok_call():
    return "ok"


def test_starts_closed():
    breaker = CircuitBreaker()
    assert breaker.state == CircuitState.CLOSED


def test_successful_calls_keep_circuit_closed():
    breaker = CircuitBreaker(failure_threshold=3)
    for _ in range(10):
        assert breaker.call(_ok_call) == "ok"
    assert breaker.state == CircuitState.CLOSED


def test_opens_after_consecutive_failures_reach_threshold():
    breaker = CircuitBreaker(failure_threshold=3, clock=lambda: 0.0)
    for _ in range(3):
        with pytest.raises(RuntimeError):
            breaker.call(_failing_call)
    assert breaker.state == CircuitState.OPEN


def test_open_circuit_blocks_calls_without_invoking_function():
    breaker = CircuitBreaker(failure_threshold=1, clock=lambda: 0.0)
    with pytest.raises(RuntimeError):
        breaker.call(_failing_call)
    assert breaker.state == CircuitState.OPEN

    calls = {"count": 0}

    def tracked_call():
        calls["count"] += 1
        return "nao deveria chegar aqui"

    with pytest.raises(CircuitOpenError):
        breaker.call(tracked_call)
    assert calls["count"] == 0  # a funcao nunca foi chamada


def test_failure_count_resets_after_a_success():
    breaker = CircuitBreaker(failure_threshold=3, clock=lambda: 0.0)
    with pytest.raises(RuntimeError):
        breaker.call(_failing_call)
    with pytest.raises(RuntimeError):
        breaker.call(_failing_call)
    breaker.call(_ok_call)  # reseta o contador de falhas consecutivas
    with pytest.raises(RuntimeError):
        breaker.call(_failing_call)
    assert breaker.state == CircuitState.CLOSED  # ainda nao atingiu 3 seguidas


def test_transitions_to_half_open_after_timeout():
    # 1a leitura: abre o circuito em t=0. 2a leitura: checagem de estado em t=35 (timeout=30).
    times = iter([0.0, 35.0])
    breaker = CircuitBreaker(failure_threshold=1, open_duration_seconds=30.0, clock=lambda: next(times))
    with pytest.raises(RuntimeError):
        breaker.call(_failing_call)
    assert breaker.state == CircuitState.HALF_OPEN


def test_half_open_closes_after_success_threshold():
    # 1a leitura: abre em t=0. 2a leitura: checagem de estado na 1a chamada de teste, em t=35 (vira half-open).
    # a 2a chamada de teste nao le o relogio, pois o estado ja e half-open.
    times = iter([0.0, 35.0])
    breaker = CircuitBreaker(failure_threshold=1, open_duration_seconds=30.0, success_threshold=2, clock=lambda: next(times))
    with pytest.raises(RuntimeError):
        breaker.call(_failing_call)  # abre
    breaker.call(_ok_call)  # 1a chamada de teste (half-open)
    breaker.call(_ok_call)  # 2a chamada de teste: fecha o circuito
    assert breaker.state == CircuitState.CLOSED


def test_half_open_reopens_immediately_on_failure():
    # 1a leitura: abre em t=0. 2a leitura: checagem de estado na 2a chamada, em t=35 (vira half-open).
    # 3a leitura: reabre ao falhar em half-open, em t=35. 4a leitura: checagem final, em t=36 (ainda dentro do timeout).
    times = iter([0.0, 35.0, 35.0, 36.0])
    breaker = CircuitBreaker(failure_threshold=1, open_duration_seconds=30.0, clock=lambda: next(times))
    with pytest.raises(RuntimeError):
        breaker.call(_failing_call)  # abre
    with pytest.raises(RuntimeError):
        breaker.call(_failing_call)  # testa em half-open, falha de novo -> reabre
    assert breaker.state == CircuitState.OPEN


def test_invalid_thresholds_raise():
    with pytest.raises(ValueError):
        CircuitBreaker(failure_threshold=0)
    with pytest.raises(ValueError):
        CircuitBreaker(success_threshold=0)
