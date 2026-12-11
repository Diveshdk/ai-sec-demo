#!/bin/sh
# Container start-up for Cloud Run. The web app starts at once so Cloud Run's health check passes; the
# Retriever service starts beside it and the demo documents are loaded into it in the background.
# Cloud Run has no persistent disk on this setup, so the documents are loaded again on every cold start
# and files uploaded on the demo page are lost when the container stops.
set -e
cd /app
mkdir -p logs

if [ -n "$NVIDIA_API_KEY" ]; then
  (
    /opt/retriever/bin/python scripts/retriever_service.py >> logs/retriever-start.log 2>&1 &
    for i in $(seq 1 90); do
      if curl -fs http://127.0.0.1:7670/v1/health > /dev/null; then
        echo "retriever: up after ${i}x2s, loading demo documents"
        /opt/app/bin/python scripts/ingest_retriever.py && echo "retriever: demo documents loaded" \
          || echo "retriever: loading documents failed (see the lines above)"
        exit 0
      fi
      sleep 2
    done
    echo "retriever: did not start within 3 minutes; see logs/retriever-start.log"
    tail -n 30 logs/retriever-start.log || true
  ) &
else
  echo "retriever: NVIDIA_API_KEY is not set, so the Retriever service was not started"
fi

exec /opt/app/bin/python -m uvicorn app.server:app --host 0.0.0.0 --port "${PORT:-8080}"
