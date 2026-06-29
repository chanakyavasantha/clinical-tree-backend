# Clinical Tree Backend

FastAPI backend for Clinical Tree.

## Run

```bash
./start_server.sh
```

The API runs on `http://127.0.0.1:8000`.

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install ".[dev]"
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

