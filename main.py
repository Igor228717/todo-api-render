"""Простой однофайловый бекенд на FastAPI: список задач (TODO) в памяти.

Сервис: «Мой бекенд».

Запуск (порт 8001, чтобы не пересекаться с бекендом друга):
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8001

Документация и ручное тестирование: http://127.0.0.1:8001/docs
"""

from datetime import datetime, timezone
from itertools import count
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StringConstraints

app = FastAPI(
    title="TODO API — мой бекенд",
    version="1.0",
    description="10 простых эндпоинтов для работы со списком задач. Данные хранятся в памяти.",
)

# ---------- Модели ----------

# Строка-название: обрезаем пробелы, длина от 1 до 200 символов
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class TaskCreate(BaseModel):
    title: Title = Field(examples=["Купить хлеб"])


class TaskReplace(BaseModel):
    title: Title
    done: bool = False


class TaskUpdate(BaseModel):
    """Для PATCH: оба поля необязательны."""
    title: Title | None = None
    done: bool | None = None


class Task(BaseModel):
    id: int
    title: str
    done: bool = False
    created_at: datetime


# ---------- «База данных» в памяти ----------

TASKS: dict[int, Task] = {}   # id задачи -> задача
_ids = count(1)               # счётчик id: 1, 2, 3, ...


def get_task_or_404(task_id: int) -> Task:
    task = TASKS.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Задача {task_id} не найдена")
    return task


# ---------- 10 эндпоинтов ----------

# 1. Проверка, что сервер жив
@app.get("/", tags=["служебные"])
def root():
    return {"message": "TODO API работает", "docs": "/docs"}


# 2. Все задачи; можно фильтровать: /tasks?done=false
@app.get("/tasks", response_model=list[Task], tags=["задачи"])
def list_tasks(done: bool | None = None):
    tasks = list(TASKS.values())
    if done is not None:
        tasks = [task for task in tasks if task.done == done]
    return tasks


# 3. Поиск по названию: /tasks/search?q=хлеб
@app.get("/tasks/search", response_model=list[Task], tags=["задачи"])
def search_tasks(q: str):
    query = q.lower()
    return [task for task in TASKS.values() if query in task.title.lower()]


# 4. Статистика: сколько всего / выполнено / осталось
@app.get("/tasks/stats", tags=["задачи"])
def task_stats():
    total = len(TASKS)
    done = sum(task.done for task in TASKS.values())
    return {"total": total, "done": done, "pending": total - done}


# 5. Одна задача по id
@app.get("/tasks/{task_id}", response_model=Task, tags=["задачи"])
def get_task(task_id: int):
    return get_task_or_404(task_id)


# 6. Создать задачу
@app.post("/tasks", response_model=Task, status_code=201, tags=["задачи"])
def create_task(data: TaskCreate):
    task = Task(
        id=next(_ids),
        title=data.title,
        done=False,
        created_at=datetime.now(timezone.utc),
    )
    TASKS[task.id] = task
    return task


# 7. Заменить задачу целиком (title и done)
@app.put("/tasks/{task_id}", response_model=Task, tags=["задачи"])
def replace_task(task_id: int, data: TaskReplace):
    old = get_task_or_404(task_id)
    new = Task(
        id=old.id,
        title=data.title,
        done=data.done,
        created_at=old.created_at,
    )
    TASKS[task_id] = new
    return new


# 8. Обновить частично: только переданные поля
@app.patch("/tasks/{task_id}", response_model=Task, tags=["задачи"])
def update_task(task_id: int, data: TaskUpdate):
    task = get_task_or_404(task_id)
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    TASKS[task_id] = task.model_copy(update=changes)
    return TASKS[task_id]


# 9. Удалить все выполненные задачи (объявлен раньше /tasks/{task_id})
@app.delete("/tasks/completed", tags=["задачи"])
def delete_completed():
    completed_ids = [task_id for task_id, task in TASKS.items() if task.done]
    for task_id in completed_ids:
        del TASKS[task_id]
    return {"deleted": len(completed_ids)}


# 10. Удалить задачу по id
@app.delete("/tasks/{task_id}", tags=["задачи"])
def delete_task(task_id: int):
    get_task_or_404(task_id)
    del TASKS[task_id]
    return {"deleted": task_id}
