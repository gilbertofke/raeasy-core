FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RAEASY_OLLAMA_HOST=http://docker.internal

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src

RUN pip install --no-cache-dir ".[api]"

EXPOSE 8000
CMD ["python", "-c", "import uvicorn; from raeasy.api import create_app; uvicorn.run(create_app(), host='0.0.0.0', port=8000)"]
