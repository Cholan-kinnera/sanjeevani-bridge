FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY app ./app
RUN useradd -r app
USER app
ENV PORT=8080
CMD ["sh", "-c", "/srv/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers"]
