FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY soundforge ./soundforge
RUN pip install --no-cache-dir --no-deps .
ENTRYPOINT ["python", "-m", "soundforge", "mcp"]
