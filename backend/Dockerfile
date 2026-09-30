# EPBot backend — runs on Render, Cloud Run, Koyeb, or anywhere with Docker.
FROM python:3.13-slim

RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    ANONYMIZED_TELEMETRY=False \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --user -r requirements.txt

COPY --chown=user app ./app
COPY --chown=user knowledge_base/curated ./knowledge_base/curated

# Download the ONNX embedding model (~80 MB) and build the vector index at
# build time, so the server starts ready. No API keys needed here.
RUN python -m app.ai.indexer

# Hosts set PORT (Render uses 10000); defaults to 7860 when run locally
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860} --proxy-headers --forwarded-allow-ips='*'"]
