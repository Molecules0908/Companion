import os
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4

import pytest


_original_memory_database_path = os.environ.get(
    "MEMORY_DATABASE_PATH"
)
_memory_database_path = Path(gettempdir()) / (
    f"companion-tests-{uuid4()}.db"
)

os.environ[
    "MEMORY_DATABASE_PATH"
] = str(_memory_database_path)


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_memory_database():
    yield

    _memory_database_path.unlink(
        missing_ok=True
    )

    if _original_memory_database_path is None:
        os.environ.pop(
            "MEMORY_DATABASE_PATH",
            None,
        )
    else:
        os.environ[
            "MEMORY_DATABASE_PATH"
        ] = _original_memory_database_path
