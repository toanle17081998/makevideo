import json

import pytest

from backend.core.ownership import WorkspaceLock
from backend.core.storage import Storage
from backend.services.fixtures import create_fixture
from backend.workers.queue import JobQueue


def test_duplicate_worker_start_does_not_interrupt_owned_jobs(tmp_path):
    storage = Storage(tmp_path)
    fixture = create_fixture(storage)
    first = JobQueue(storage)
    job = first.create(fixture["project"], fixture["character"])
    first._update(job["id"], status="running")
    owner = WorkspaceLock(storage.path(".worker.lock"))
    owner.acquire()
    second = JobQueue(storage)
    try:
        with pytest.raises(RuntimeError, match="already has a worker"):
            second.start()
        assert first.get(job["id"])["status"] == "running"
    finally:
        owner.close()
    # A stale lock file without an OS owner must not block restart.
    recovered = WorkspaceLock(storage.path(".worker.lock"))
    recovered.acquire()
    recovered.close()


@pytest.mark.parametrize("narration_seconds,scene_count", [(181, 1), (150, 5)])
def test_measured_limits_fail_before_any_render(tmp_path, monkeypatch, narration_seconds, scene_count):
    storage = Storage(tmp_path)
    fixture = create_fixture(storage)
    project = fixture["project"]
    project["scenes"] = [dict(project["scenes"][0], id=f"s{i}", duration=100) for i in range(scene_count)]
    queue = JobQueue(storage)
    job = queue.create(project, fixture["character"])
    queue._update(job["id"], status="running")
    audio = storage.path("temp/placeholder.wav")
    audio.write_bytes(b"placeholder")
    monkeypatch.setattr("backend.workers.queue.synthesize", lambda *_: audio)
    monkeypatch.setattr("backend.workers.queue.analyze_audio", lambda *_: (narration_seconds, []))
    rendered = []
    monkeypatch.setattr("backend.workers.queue.render_scene", lambda *args: rendered.append(args))
    with storage.connect() as db:
        row = dict(db.execute("SELECT * FROM jobs WHERE id=?", (job["id"],)).fetchone())
    queue._execute(row)
    assert queue.get(job["id"])["status"] == "failed"
    assert "Lite limits" in queue.get(job["id"])["error"]
    assert not rendered
