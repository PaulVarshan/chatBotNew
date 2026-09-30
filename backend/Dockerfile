# EPBot backend — built for Hugging Face Spaces (Docker SDK), works anywhere.
FROM python:3.13-slim

# Hugging Face Spaces runs containers as user 1000
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    HF_HOME=/home/user/.cache/huggingface \
    ANONYMIZED_TELEMETRY=False \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /home/user/app

# CPU-only PyTorch first: the default Linux wheel bundles CUDA (several GB)
RUN pip install --user torch==2.14.0 --index-url https://download.pytorch.org/whl/cpu
COPY --chown=user requirements.txt .
RUN pip install --user -r requirements.txt

# Bake the embedding model into the image so startup needs no download
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

COPY --chown=user app ./app
COPY --chown=user knowledge_base/curated ./knowledge_base/curated

# Build the vector index from the markdown files (no API keys needed)
RUN python -m app.ai.indexer

# Hugging Face routes traffic to 7860; other hosts can set PORT
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860} --proxy-headers --forwarded-allow-ips='*'"]
