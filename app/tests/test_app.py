import pytest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app as flask_app


@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as client:
        yield client


def test_index_returns_200(client):
    response = client.get("/")
    assert response.status_code == 200


def test_index_returns_json(client):
    response = client.get("/")
    data = response.get_json()
    assert data["service"] == "aws-devops-app"
    assert data["status"] == "running"


def test_health_returns_200(client):
    response = client.get("/health")
    assert response.status_code == 200


def test_health_returns_healthy(client):
    response = client.get("/health")
    data = response.get_json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_metadata_returns_200(client):
    response = client.get("/metadata")
    assert response.status_code == 200


def test_metadata_has_version(client):
    response = client.get("/metadata")
    data = response.get_json()
    assert "version" in data
    assert "environment" in data
