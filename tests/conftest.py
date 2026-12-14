import os
import socket
import threading
import time

import pytest
import uvicorn

from customer.api import create_app

# `docker compose up -d db` provides this database locally; CI provides it as a service.
os.environ.setdefault(
    "DATABASE_URL", "postgresql://agent_reader:agent_reader@127.0.0.1:55432/northwind"
)
os.environ.setdefault("CRM_API_KEY", "test-key")


@pytest.fixture(autouse=True)
def crm(monkeypatch):
    """A fresh copy of the customer's API for every test."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(), port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started:
        assert time.time() < deadline, "the API did not start"
        time.sleep(0.02)
    monkeypatch.setenv("CRM_URL", f"http://127.0.0.1:{port}")
    yield
    server.should_exit = True
    thread.join(timeout=5)
