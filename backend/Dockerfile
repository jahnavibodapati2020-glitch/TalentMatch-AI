FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/model-cache \
    UPLOAD_FOLDER=/app/uploads

WORKDIR /app
COPY backend/requirements-api.txt .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements-api.txt \
    && useradd --create-home appuser \
    && mkdir -p /app/uploads /app/model-cache \
    && chown -R appuser:appuser /app

COPY --chown=appuser:appuser backend/app.py backend/config.py backend/db.py backend/isrgrootx1.pem ./
COPY --chown=appuser:appuser ml_engine ./ml_engine
USER appuser

EXPOSE 5000
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 2 --timeout 120 app:app"]
