# Circuit Breaker Lib

Implementação do padrão **circuit breaker** (Netflix Hystrix, Polly):
protege uma chamada instável (serviço externo caindo) parando de
tentar por um tempo após falhas consecutivas, e volta a testar com
cautela (half-open) antes de fechar o circuito de novo.

## Problema resolvido

Sem circuit breaker, um serviço dependente fora do ar faz toda
requisição esperar o timeout completo antes de falhar, multiplicando a
lentidão por toda a cadeia de chamadas. O circuit breaker falha rápido
(sem nem tentar) enquanto o circuito está aberto, e testa a
recuperação do serviço de forma controlada em vez de voltar a mandar
tráfego completo de uma vez.

## Funcionalidades

- **Três estados** (`breaker.py`): `CLOSED` (operando normalmente),
  `OPEN` (falha rápido, sem chamar a função), `HALF_OPEN` (testa um
  número limitado de chamadas para decidir se fecha ou reabre).
- **Transições corretas**: abre após N falhas consecutivas; depois de
  `open_duration_seconds`, passa a `HALF_OPEN` na próxima consulta de
  estado; uma falha em `HALF_OPEN` reabre imediatamente; sucessos
  suficientes em `HALF_OPEN` fecham o circuito.
- **Relógio injetável**: toda a lógica de tempo é testável
  instantaneamente, sem `time.sleep` real.

## Arquitetura

```
src/circuit_breaker/
└── breaker.py   # a maquina de estados completa
```

Zero dependências.

## Instalação

```bash
pip install -r requirements.txt
```

## Uso

```python
from circuit_breaker import CircuitBreaker, CircuitOpenError

breaker = CircuitBreaker(failure_threshold=5, open_duration_seconds=30, success_threshold=2)

try:
    resultado = breaker.call(lambda: chamar_servico_externo())
except CircuitOpenError:
    resultado = valor_de_fallback()
```

## Testes

```bash
pytest
```

Os testes cobrem cada transição de estado com um relógio falso
controlando o tempo exato: abertura após o número exato de falhas
consecutivas configurado, bloqueio de chamadas (a função protegida
nunca é sequer invocada) enquanto o circuito está aberto, reset do
contador de falhas após um sucesso, transição para half-open
exatamente após `open_duration_seconds`, fechamento após o número de
sucessos consecutivos configurado em half-open, e reabertura imediata
ao falhar durante o teste em half-open.

## Limitações conhecidas

- Em memória, por processo — um circuito compartilhado entre múltiplas
  instâncias de uma aplicação precisaria de estado centralizado (fora
  do escopo aqui).
- `HALF_OPEN` permite chamadas ilimitadas simultâneas em vez de
  limitar a 1 chamada de teste por vez (uma implementação mais estrita
  limitaria a concorrência durante o teste).

## Licença

MIT — ver [LICENSE](LICENSE).
