# Dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential ca-certificates && rm -rf /var/lib/apt/lists/*

COPY claude /app/claude
COPY claude/requirements.txt /app/claude/requirements.txt

RUN pip install --no-cache-dir -r /app/claude/requirements.txt

ENV PYTHONUNBUFFERED=1

EXPOSE 8000

ENTRYPOINT ["uvicorn", "claude.server:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
