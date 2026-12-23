"""Юнит-тесты API бекенда: pytest + Allure.

Запуск с отчётом: run_api_tests.cmd (см. README).
"""

import os

import allure

pytestmark = [
    allure.epic("TODO API"),
    allure.feature("Бекенд на FastAPI"),
]


def attach(response):
    """Прикрепить ответ сервера к отчёту Allure."""
    content_type = response.headers.get("content-type", "")
    kind = (
        allure.attachment_type.JSON
        if "json" in content_type
        else allure.attachment_type.TEXT
    )
    allure.attach(
        response.text,
        name=f"{response.request.method} {response.request.url.path} -> {response.status_code}",
        attachment_type=kind,
    )


def create_task(client, title="Купить хлеб"):
    """Хелпер: создать задачу и вернуть её JSON."""
    response = client.post("/tasks", json={"title": title})
    assert response.status_code == 201
    return response.json()


@allure.story("Служебные ручки")
class TestService:
    @allure.title("GET / — сервер отвечает")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_root(self, client):
        with allure.step("Отправить GET /"):
            response = client.get("/")
            attach(response)

        with allure.step("Проверить код 200 и сообщение"):
            assert response.status_code == 200
            assert response.json()["message"] == "TODO API ра"


@allure.story("Создание задачи")
class TestCreateTask:
    @allure.title("POST /tasks — задача создаётся с кодом 201")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_create_task(self, client):
        with allure.step("Создать задачу с названием в пробелах"):
            response = client.post("/tasks", json={"title": "  Купить хлеб  "})
            attach(response)

        with allure.step("Проверить поля ответа"):
            body = response.json()
            assert response.status_code == 201
            assert body["id"] == 1
            assert body["title"] == "Купить хлеб"  # пробелы обрезаны
            assert body["done"] is False
            assert body["created_at"]

    @allure.title("POST /tasks — пустое название отклоняется (422)")
    @allure.severity(allure.severity_level.NORMAL)
    def test_create_task_empty_title(self, client):
        with allure.step("Отправить название из одних пробелов"):
            response = client.post("/tasks", json={"title": "   "})
            attach(response)

        assert response.status_code == 422

    @allure.title("POST /tasks — слишком длинное название отклоняется (422)")
    @allure.severity(allure.severity_level.NORMAL)
    def test_create_task_too_long_title(self, client):
        with allure.step("Отправить название из 201 символа"):
            response = client.post("/tasks", json={"title": "а" * 201})
            attach(response)

        assert response.status_code == 422

    @allure.title("POST /tasks — без поля title возвращает 422")
    @allure.severity(allure.severity_level.NORMAL)
    def test_create_task_without_title(self, client):
        with allure.step("Отправить пустой JSON"):
            response = client.post("/tasks", json={})
            attach(response)

        assert response.status_code == 422


@allure.story("Чтение задач")
class TestReadTasks:
    @allure.title("GET /tasks — пустой список в начале")
    def test_list_is_empty(self, client):
        with allure.step("Запросить список задач"):
            response = client.get("/tasks")
            attach(response)

        assert response.status_code == 200
        assert response.json() == []

    @allure.title("GET /tasks — фильтр по done=true/false")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_list_and_filter_by_done(self, client):
        with allure.step("Создать три задачи и одну отметить выполненной"):
            first = create_task(client, "Первая")
            create_task(client, "Вторая")
            create_task(client, "Третья")
            client.patch(f"/tasks/{first['id']}", json={"done": True})

        with allure.step("Получить все задачи"):
            all_tasks = client.get("/tasks")
            attach(all_tasks)
            assert len(all_tasks.json()) == 3

        with allure.step("Получить только выполненные"):
            done = client.get("/tasks", params={"done": "true"})
            attach(done)
            assert [task["id"] for task in done.json()] == [first["id"]]

        with allure.step("Получить только невыполненные"):
            pending = client.get("/tasks", params={"done": "false"})
            attach(pending)
            assert len(pending.json()) == 2

    @allure.title("GET /tasks/{id} — задача находится по id")
    def test_get_task_by_id(self, client):
        with allure.step("Создать задачу"):
            task = create_task(client, "Найти меня")

        with allure.step("Запросить её по id"):
            response = client.get(f"/tasks/{task['id']}")
            attach(response)

        assert response.status_code == 200
        assert response.json()["title"] == "Найти меня"

    @allure.title("GET /tasks/{id} — несуществующая задача даёт 404")
    @allure.severity(allure.severity_level.NORMAL)
    def test_get_unknown_task(self, client):
        with allure.step("Запросить задачу с id 999"):
            response = client.get("/tasks/999")
            attach(response)

        assert response.status_code == 404
        assert "не найдена" in response.json()["detail"]


@allure.story("Поиск")
class TestSearch:
    @allure.title("GET /tasks/search — поиск без учёта регистра")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_search_case_insensitive(self, client):
        with allure.step("Создать задачи с общим словом"):
            create_task(client, "Купить хлеб")
            create_task(client, "Купить молоко")
            create_task(client, "Сделать уроки")

        with allure.step("Искать «КУПИТЬ»"):
            response = client.get("/tasks/search", params={"q": "КУПИТЬ"})
            attach(response)

        assert response.status_code == 200
        assert len(response.json()) == 2

    @allure.title("GET /tasks/search — пустой результат")
    def test_search_without_matches(self, client):
        with allure.step("Создать задачу"):
            create_task(client, "Купить хлеб")

        with allure.step("Искать слово, которого нет"):
            response = client.get("/tasks/search", params={"q": "батон"})
            attach(response)

        assert response.status_code == 200
        assert response.json() == []

    @allure.title("GET /tasks/search — без параметра q возвращает 422")
    def test_search_requires_query(self, client):
        with allure.step("Запросить поиск без q"):
            response = client.get("/tasks/search")
            attach(response)

        assert response.status_code == 422


@allure.story("Статистика")
class TestStats:
    @allure.title("GET /tasks/stats — считает всего/выполнено/осталось")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_stats_counts(self, client):
        with allure.step("Создать три задачи, одну выполнить"):
            first = create_task(client, "Раз")
            create_task(client, "Два")
            create_task(client, "Три")
            client.patch(f"/tasks/{first['id']}", json={"done": True})

        with allure.step("Запросить статистику"):
            response = client.get("/tasks/stats")
            attach(response)

        assert response.status_code == 200
        assert response.json() == {"total": 3, "done": 1, "pending": 2}


@allure.story("Обновление задачи")
class TestUpdateTasks:
    @allure.title("PUT /tasks/{id} — задача заменяется целиком")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_put_replaces_task(self, client):
        with allure.step("Создать задачу"):
            task = create_task(client, "Старое название")

        with allure.step("Заменить название и отметить выполненной"):
            response = client.put(
                f"/tasks/{task['id']}",
                json={"title": "Новое название", "done": True},
            )
            attach(response)

        body = response.json()
        assert response.status_code == 200
        assert body["id"] == task["id"]
        assert body["title"] == "Новое название"
        assert body["done"] is True

    @allure.title("PUT /tasks/{id} — дата создания не меняется")
    def test_put_keeps_created_at(self, client):
        with allure.step("Создать задачу"):
            task = create_task(client, "Дата")

        with allure.step("Заменить задачу"):
            response = client.put(
                f"/tasks/{task['id']}",
                json={"title": "Дата", "done": False},
            )
            attach(response)

        assert response.json()["created_at"] == task["created_at"]

    @allure.title("PUT /tasks/{id} — несуществующая задача даёт 404")
    def test_put_unknown_task(self, client):
        with allure.step("Заменить задачу с id 999"):
            response = client.put("/tasks/999", json={"title": "Нет такой", "done": False})
            attach(response)

        assert response.status_code == 404

    @allure.title("PUT /tasks/{id} — без title возвращает 422")
    def test_put_without_title(self, client):
        with allure.step("Создать задачу"):
            task = create_task(client)

        with allure.step("Отправить PUT только с done"):
            response = client.put(f"/tasks/{task['id']}", json={"done": True})
            attach(response)

        assert response.status_code == 422

    @allure.title("PATCH /tasks/{id} — меняет только переданное поле")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_patch_title_only(self, client):
        with allure.step("Создать задачу"):
            task = create_task(client, "Старое название")

        with allure.step("Изменить только название"):
            response = client.patch(
                f"/tasks/{task['id']}",
                json={"title": "Только название"},
            )
            attach(response)

        body = response.json()
        assert response.status_code == 200
        assert body["title"] == "Только название"
        assert body["done"] is False  # done не тронут

    @allure.title("PATCH /tasks/{id} — отметить выполненной")
    def test_patch_done_only(self, client):
        with allure.step("Создать задачу"):
            task = create_task(client, "Выполнить меня")

        with allure.step("Изменить только done"):
            response = client.patch(f"/tasks/{task['id']}", json={"done": True})
            attach(response)

        body = response.json()
        assert response.status_code == 200
        assert body["done"] is True
        assert body["title"] == "Выполнить меня"  # title не тронут

    @allure.title("PATCH /tasks/{id} — несуществующая задача даёт 404")
    def test_patch_unknown_task(self, client):
        with allure.step("Изменить задачу с id 999"):
            response = client.patch("/tasks/999", json={"done": True})
            attach(response)

        assert response.status_code == 404


@allure.story("Удаление")
class TestDeleteTasks:
    @allure.title("DELETE /tasks/{id} — удаляет задачу")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_delete_task(self, client):
        with allure.step("Создать задачу"):
            task = create_task(client, "Удалить меня")

        with allure.step("Удалить её"):
            response = client.delete(f"/tasks/{task['id']}")
            attach(response)

        assert response.status_code == 200
        assert response.json() == {"deleted": task["id"]}

        with allure.step("Убедиться, что задачи больше нет"):
            assert client.get(f"/tasks/{task['id']}").status_code == 404
            assert client.get("/tasks").json() == []

    @allure.title("DELETE /tasks/{id} — повторное удаление даёт 404")
    def test_delete_unknown_task(self, client):
        with allure.step("Удалить задачу с id 999"):
            response = client.delete("/tasks/999")
            attach(response)

        assert response.status_code == 404

    @allure.title("DELETE /tasks/completed — удаляет только выполненные")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_delete_completed_only(self, client):
        with allure.step("Создать три задачи, две выполнить"):
            first = create_task(client, "Раз")
            second = create_task(client, "Два")
            third = create_task(client, "Три")
            client.patch(f"/tasks/{first['id']}", json={"done": True})
            client.patch(f"/tasks/{second['id']}", json={"done": True})

        with allure.step("Удалить выполненные"):
            response = client.delete("/tasks/completed")
            attach(response)

        assert response.status_code == 200
        assert response.json() == {"deleted": 2}

        with allure.step("Осталась только невыполненная задача"):
            remaining = client.get("/tasks").json()
            assert [task["id"] for task in remaining] == [third["id"]]

    @allure.title("DELETE /tasks/completed — когда выполненных нет")
    def test_delete_completed_when_none(self, client):
        with allure.step("Создать невыполненную задачу"):
            create_task(client, "Остаюсь")

        with allure.step("Удалить выполненные"):
            response = client.delete("/tasks/completed")
            attach(response)

        assert response.json() == {"deleted": 0}
        assert len(client.get("/tasks").json()) == 1

    @allure.title("Новые id не повторяются после удаления")
    @allure.severity(allure.severity_level.NORMAL)
    def test_ids_are_unique(self, client):
        with allure.step("Создать и удалить задачу"):
            first = create_task(client, "Первая")
            client.delete(f"/tasks/{first['id']}")

        with allure.step("Создать новую задачу"):
            second = create_task(client, "Вторая")
            attach(client.get("/tasks"))

        assert second["id"] == first["id"] + 1


@allure.story("Демо: намеренно упавший тест")
class TestDemoFailure:
    @allure.title("Демо: сервер отвечает «ОК» (с --demo-fail падает намеренно)")
    @allure.severity(allure.severity_level.TRIVIAL)
    def test_demo_message(self, client):
        with allure.step("Отправить GET /"):
            response = client.get("/")
            attach(response)

        with allure.step("Проверить сообщение сервера"):
            # При запуске с --demo-fail ждём неверный ответ, чтобы тест упал.
            expected = "ОК" if os.getenv("ALLURE_DEMO_FAIL") == "1" else "TODO API работает"
            assert response.json()["message"] == expected
