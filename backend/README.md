# Companion Backend

Minimal FastAPI backend foundation for the Companion project.

## Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/)

## Development

Install dependencies and start the API:

```shell
uv sync
uv run uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Check it with:

```shell
curl http://127.0.0.1:8000/health
```

## Tests

```shell
uv run pytest
```

## Docker

```shell
docker build -t companion-backend .
docker run --rm -p 8000:8000 companion-backend
```
