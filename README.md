# TODO API — учебный бекенд на FastAPI

10 эндпоинтов для списка задач (данные в памяти), тесты pytest + Allure.

## Локальный запуск

```powershell
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8001
```

Swagger: http://127.0.0.1:8001/docs

## Тесты

```powershell
pip install -r requirements-dev.txt
python -m pytest tests
```

## Запуск на Render

- Build: `pip install -r requirements.txt`
- Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
