FROM python:3.12-slim

WORKDIR /app
COPY src ./src
COPY pyproject.toml .

ENV PYTHONPATH=/app/src
CMD ["python", "-c", "print('Biblioteca de circuit breaker -- importe circuit_breaker no seu script.')"]
