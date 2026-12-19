# TeachBack backend: FastAPI on uvicorn. Migrations run on start (see docker-entrypoint.sh).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY alembic.ini docker-entrypoint.sh ./
COPY migrations ./migrations
COPY app ./app
COPY seed_data ./seed_data

# Run as a normal user. Uploaded files live in /app/uploads, which compose mounts as a volume.
RUN useradd --system --create-home --uid 10001 teachback \
    && mkdir -p /app/uploads \
    && sed -i 's/\r$//' docker-entrypoint.sh && chmod +x docker-entrypoint.sh \
    && chown -R teachback:teachback /app
USER teachback

ENV UPLOAD_DIR=/app/uploads
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"
ENTRYPOINT ["./docker-entrypoint.sh"]
