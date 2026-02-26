FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir -e ".[dev]" 2>/dev/null || pip install --no-cache-dir .

COPY agent-os/ ./agent-os/

ENV PYTHONPATH=/app
EXPOSE 8000

CMD ["fastapi", "run", "agent-os/app.py", "--host", "0.0.0.0", "--port", "8000"]
