"""
Нагрузочное тестирование микросервисного приложения Todo
=========================================================
Тестирует основные эндпоинты через балансировщик нагрузки Nginx.

Запуск:
    locust -f locustfile.py --host http://localhost

Затем открыть http://localhost:8089 в браузере.
"""

import random
import string
from locust import HttpUser, task, between, events
from locust.runners import MasterRunner


def random_string(length: int = 8) -> str:
    return "".join(random.choices(string.ascii_lowercase, k=length))


class TodoUser(HttpUser):
    """
    Симулирует одного пользователя приложения.
    Между запросами ждёт от 1 до 3 секунд.
    """
    wait_time = between(1, 3)
    token: str = None
    category_id: int = None

    def on_start(self):
        """Регистрация и вход при старте каждого виртуального пользователя."""
        username = random_string()
        password = random_string(12)

        # Регистрация
        self.client.post(
            "/auth/register",
            json={"username": username, "password": password},
            name="/auth/register",
        )

        # Вход
        res = self.client.post(
            "/auth/login",
            json={"username": username, "password": password},
            name="/auth/login",
        )
        if res.status_code == 200:
            self.token = res.json().get("access_token")

        # Создать категорию для работы
        if self.token:
            res = self.client.post(
                "/categories/",
                json={"name": "Test category"},
                headers=self._auth_headers(),
                name="/categories/ [POST]",
            )
            if res.status_code == 201:
                self.category_id = res.json().get("id")

    def _auth_headers(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def get_tasks(self):
        """Получить список задач — самый частый запрос."""
        if not self.token:
            return
        self.client.get(
            "/tasks/",
            headers=self._auth_headers(),
            name="/tasks/ [GET]",
        )

    @task(2)
    def create_task(self):
        """Создать новую задачу."""
        if not self.token:
            return
        self.client.post(
            "/tasks/",
            json={
                "title": f"Task {random_string()}",
                "description": "Load test task",
                "priority": random.choice(["low", "medium", "high"]),
                "category_id": self.category_id,
            },
            headers=self._auth_headers(),
            name="/tasks/ [POST]",
        )

    @task(1)
    def get_categories(self):
        """Получить список категорий."""
        if not self.token:
            return
        self.client.get(
            "/categories/",
            headers=self._auth_headers(),
            name="/categories/ [GET]",
        )
