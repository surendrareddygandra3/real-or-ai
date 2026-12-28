"""Parts that several test files use."""

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app

# Invented values, only for the tests
PERSON = {"name": "Asha Rao", "email": "asha@example.com", "password": "green-Lamp-42"}


@pytest.fixture
def start_server(tmp_path):
    """Return a function that starts a server with an empty database of its own."""
    clients = []

    def start(models=None, log_in=False):
        app = create_app(models or {"cnn": None}, tmp_path / "test.db", tmp_path / "website")
        client = TestClient(app)
        client.__enter__()
        clients.append(client)
        if log_in:
            client.post("/api/accounts", json=PERSON).raise_for_status()
        return client

    yield start
    for client in clients:
        client.__exit__(None, None, None)
