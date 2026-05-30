import random
import string
from locust import HttpUser, task, between
from locust.clients import HttpSession

AUTH_URL = "http://localhost:8001"
TODO_URL = "http://localhost:8002"

def random_string(length: int = 8) -> str:
    return "".join(random.choices(string.ascii_lowercase, k=length))

class TodoUser(HttpUser):

    host = AUTH_URL
    wait_time = between(1, 3)
    token: str = None
    category_id: int = None

    def on_start(self):
        
        username = random_string()
        password = random_string(12)

        self.client.post(
            AUTH_URL + "/auth/register",
            json={"username": username, "password": password},
            name="/auth/register",
        )

        res = self.client.post(
            AUTH_URL + "/auth/login",
            json={"username": username, "password": password},
            name="/auth/login",
        )
        if res.status_code == 200:
            self.token = res.json().get("access_token")

        if self.token:
            res = self.client.post(
                TODO_URL + "/categories/",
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
        
        if not self.token:
            return
        self.client.get(
            TODO_URL + "/tasks/",
            headers=self._auth_headers(),
            name="/tasks/ [GET]",
        )

    @task(2)
    def create_task(self):
        
        if not self.token:
            return
        self.client.post(
            TODO_URL + "/tasks/",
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
        
        if not self.token:
            return
        self.client.get(
            TODO_URL + "/categories/",
            headers=self._auth_headers(),
            name="/categories/ [GET]",
        )
