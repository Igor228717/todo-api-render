"""Общие фикстуры для тестов API."""

import sys
from itertools import count
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Чтобы `import main` находил main.py из корня проекта
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import main  # noqa: E402


@pytest.fixture(autouse=True)
def clean_storage():
    """Перед каждым тестом — пустое «хранилище» и счётчик id с 1."""
    main.TASKS.clear()
    main._ids = count(1)
    yield
    main.TASKS.clear()


@pytest.fixture
def client():
    """Клиент FastAPI без запуска реального сервера."""
    with TestClient(main.app) as test_client:
        yield test_client
