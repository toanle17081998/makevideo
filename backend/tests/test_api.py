import pytest
from fastapi.testclient import TestClient

from backend.api import create_app
from backend.core.storage import Storage


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(Storage(tmp_path), start_worker=False)) as api:
        yield api


def test_settings_do_not_return_secrets(client):
    data = client.get("/api/v1/settings").json()
    assert "openaiKey" not in data and "geminiKey" not in data
    assert isinstance(data["hasOpenaiKey"], bool)


def test_hostile_origin_and_host_are_rejected(client):
    assert client.post("/api/v1/fixtures", headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.get("/api/v1/settings", headers={"Host": "evil.example"}).status_code == 403


def test_project_save_and_render_queue(client):
    fixture = client.post("/api/v1/fixtures").json()
    project = fixture["project"]
    assert project["isDemo"]
    project["title"] = "Edited via API"
    response = client.put(f"/api/v1/projects/{project['id']}", json=project)
    assert response.status_code == 200
    assert client.put(f"/api/v1/projects/{project['id']}", json=project).status_code == 409
    job = client.post(f"/api/v1/projects/{project['id']}/jobs", json={})
    assert job.status_code == 201, job.text
    identifier = job.json()["id"]
    assert client.post(f"/api/v1/jobs/{identifier}/cancel").json()["status"] == "cancelled"
    assert client.post(f"/api/v1/jobs/{identifier}/retry").status_code == 201
    assert client.post(f"/api/v1/projects/{project['id']}/undo").status_code == 200


def test_missing_and_private_files(client):
    assert client.get("/api/v1/projects/nonexistent").status_code == 404
    assert client.get("/api/v1/files/studio.sqlite").status_code == 404
    assert client.get("/api/v1/files/%2E%2E%2Fsecret.png").status_code == 422


def test_external_call_is_blocked_before_network(client):
    fixture = client.post("/api/v1/fixtures").json()
    response = client.post("/api/v1/plans", json={
        "prompt": "Test", "characterId": fixture["character"]["id"], "provider": "gemini",
    })
    assert response.status_code == 422
