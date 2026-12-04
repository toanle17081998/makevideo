import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend.api import create_app
from backend.core.storage import Storage
from backend.providers.speech import synthesize
from backend.services.fixtures import create_fixture
from backend.services.media import aligned_duration, analyze_audio, frame_count, silent_audio
from backend.services.renderer import cache_key
from backend.workers.queue import JobQueue


@pytest.fixture
def fixture(tmp_path):
    storage = Storage(tmp_path)
    return storage, create_fixture(storage)


@pytest.mark.parametrize("fps", [24, 25, 30, 60])
@pytest.mark.parametrize("seconds", [1.02, 1.07, 3.01, 5.11])
def test_frame_roundtrip_has_no_double_rounding(fps, seconds):
    aligned = aligned_duration(seconds, 0, fps)
    assert frame_count(aligned, fps) == frame_count(seconds, fps)


def test_audio_bytes_and_voice_invalidate_scene_cache(fixture):
    storage, data = fixture
    project, char = data["project"], data["character"]
    scene = project["scenes"][0]
    a, b = storage.path("temp/a.wav"), storage.path("temp/b.wav")
    a.write_bytes(silent_audio(0.2))
    b.write_bytes(silent_audio(0.3))
    first = cache_key(storage, project, scene, char, a)
    assert first != cache_key(storage, project, scene, char, b)
    project["voice"]["voice"] = "different voice"
    assert first != cache_key(storage, project, scene, char, a)


def test_empty_production_speech_is_silent_without_network(fixture):
    storage, data = fixture
    project = data["project"]
    project.update(isDemo=False, allowExternal=True)
    project["voice"]["provider"] = "openai"
    scene = dict(project["scenes"][0], dialogue="")
    path = synthesize(storage, project, scene)
    _, energy = analyze_audio(path)
    assert max(energy, default=0) == 0


def test_secret_never_echoed_on_validation_error(fixture):
    storage, _ = fixture
    sentinel = "SENTINEL_PRIVATE_" * 60
    client = TestClient(create_app(storage, start_worker=False))
    response = client.put("/api/v1/settings", json={"openaiKey": sentinel})
    assert response.status_code == 422 and sentinel not in response.text


def test_fixture_cannot_remove_provenance(fixture):
    storage, data = fixture
    client = TestClient(create_app(storage, start_worker=False))
    character = dict(data["character"], isDemo=False)
    assert client.put(f"/api/v1/characters/{character['id']}", json=character).json()["isDemo"]
    project = dict(data["project"], isDemo=False)
    assert client.put(f"/api/v1/projects/{project['id']}", json=project).json()["isDemo"]


def test_cancelled_is_a_terminal_state(fixture):
    storage, data = fixture
    queue = JobQueue(storage)
    job = queue.create(data["project"], data["character"])
    queue._update(job["id"], status="running")
    queue.cancel(job["id"])
    assert queue._update(job["id"], expected=("running",), status="completed") == 0
    assert queue._update(job["id"], expected=("running",), status="failed") == 0
    assert queue.get(job["id"])["status"] == "cancelled"


def test_queue_admission_is_atomic(fixture):
    storage, data = fixture
    queue = JobQueue(storage)
    def submit(_):
        try:
            return queue.create(data["project"], data["character"])
        except ValueError:
            return None
    with ThreadPoolExecutor(max_workers=12) as pool:
        jobs = list(pool.map(submit, range(12)))
    assert sum(job is not None for job in jobs) == 10


def test_job_input_snapshot_survives_success(fixture, monkeypatch):
    storage, data = fixture
    queue = JobQueue(storage)
    job = queue.create(data["project"], data["character"])
    queue._update(job["id"], status="running")
    audio = storage.path("temp/audio.wav")
    audio.write_bytes(silent_audio(4))
    monkeypatch.setattr("backend.workers.queue.synthesize", lambda *_: audio)
    monkeypatch.setattr("backend.workers.queue.render_scene", lambda *_: audio)
    monkeypatch.setattr("backend.workers.queue.compose", lambda *args: {"scenes": args[2]})
    with storage.connect() as db:
        before = dict(db.execute("SELECT * FROM jobs WHERE id=?", (job["id"],)).fetchone())
    queue._execute(before)
    with storage.connect() as db:
        after = json.loads(db.execute("SELECT data FROM jobs WHERE id=?", (job["id"],)).fetchone()[0])
    assert after["project"] == json.loads(before["data"])["project"]
    assert queue.get(job["id"])["status"] == "completed"
