"""Start the NVIDIA NeMo Retriever service (standalone, hosted NIMs) for the demo.

    set -a; source .env; set +a
    .venv-retriever/bin/python scripts/retriever_service.py

Same as `retriever service start -c retriever/service.yaml --launch-vectordb`, with one fix:
the service's reranker reads its API key only from the config, not from $NVIDIA_API_KEY like the other
stages do. Passing --nim-api-key on the command line would show the key in `ps`, so this launcher
hands it to the CLI from inside the process instead. The key is never written to disk.

Listens on 127.0.0.1:7670 (API, dashboard at /v1/dashboard if enabled) and starts LanceDB's
vector DB process on 127.0.0.1:7671. Data lives in ./lancedb_service.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    key = os.getenv("NVIDIA_API_KEY")
    if not key:
        sys.exit("NVIDIA_API_KEY is not set. Run: set -a; source .env; set +a")
    os.chdir(ROOT)                      # service.yaml uses paths relative to the project
    (ROOT / "logs").mkdir(exist_ok=True)
    from nemo_retriever.__main__ import main as retriever_main

    sys.argv = ["retriever", "service", "start", "-c", str(ROOT / "retriever" / "service.yaml"),
                "--launch-vectordb", "--nim-api-key", key, *sys.argv[1:]]
    sys.exit(retriever_main())


if __name__ == "__main__":
    main()
