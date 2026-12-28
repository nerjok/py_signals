FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_URL=sqlite:////data/signals.db

WORKDIR /app
COPY pyproject.toml README.md ./
COPY signals_app ./signals_app
RUN pip install --no-cache-dir .

RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser
VOLUME ["/data"]
EXPOSE 8000

# Single worker: the background monitor runs inside the app process.
CMD ["uvicorn", "signals_app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
