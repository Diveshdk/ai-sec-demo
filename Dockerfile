# One container for Google Cloud Run (or any Docker host): the demo app plus the NVIDIA NeMo Retriever service.
# Two Python environments, because the Retriever library and NeMo Guardrails pin different package versions.
# Secrets (NVIDIA_API_KEY, DEMO_PASSWORD) are set on the service, never baked into the image.
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Retriever environment (large: about 1.4 GB). The two variables make the library's build version stable.
COPY requirements-retriever.txt .
RUN python -m venv /opt/retriever \
    && SOURCE_DATE_EPOCH=1796774400 RETRIEVER_BUILD_NUMBER=0 \
       /opt/retriever/bin/pip install --no-cache-dir -r requirements-retriever.txt

# The Retriever chunks text with the embedding model's tokenizer and otherwise downloads it from Hugging Face
# on first use. Fetch it now so a cold start does not depend on that download. If this step cannot reach
# Hugging Face, the build still succeeds and the service downloads the file at start-up instead.
ENV HF_HOME=/opt/hf
RUN mkdir -p /opt/hf && /opt/retriever/bin/python -c "from huggingface_hub import hf_hub_download; \
hf_hub_download('nvidia/Nemotron-3-Embed-1B-BF16', 'tokenizer.json', revision='c0c9fea93ea424587517f2c59e20db9f1d6bf615')" \
    || echo "tokenizer not cached at build time; it will be downloaded at start-up"

# App environment (no garak: scans run from a laptop).
COPY requirements-deploy.txt .
RUN python -m venv /opt/app && /opt/app/bin/pip install --no-cache-dir -r requirements-deploy.txt

COPY . .
RUN chmod +x scripts/cloudrun_start.sh && useradd --create-home appuser && chown -R appuser /app /opt/hf
USER appuser

ENV PORT=8080 \
    RETRIEVER_SERVICE_URL=http://127.0.0.1:7670 \
    PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["scripts/cloudrun_start.sh"]
