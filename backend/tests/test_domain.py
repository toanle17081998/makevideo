import io
from copy import deepcopy

import pytest
from PIL import Image
from pydantic import ValidationError

from backend.core.models import Character, Layer, Project, Scene
from backend.core.storage import Storage
from backend.providers.configuration import local_endpoint
from backend.providers.director import create_plan
from backend.core.models import PlanRequest
from backend.services.assets import import_image
from backend.services.fixtures import create_fixture
from backend.services.media import aligned_duration, analyze_audio, caption_cues
from backend.services.renderer import cache_key
from backend.providers.speech import synthesize
from backend.workers.queue import JobQueue


@pytest.fixture
def store(tmp_path):
    return Storage(tmp_path / "workspace")


def test_rig_rejects_cycles_and_duplicate_ids():
    with pytest.raises(ValidationError):
        Character(name="Test", layers=[Layer(id="a", assetId="x", parent="b"),
                                       Layer(id="b", assetId="x", parent="a")])
    with pytest.raises(ValidationError):
        Character(name="Test", layers=[Layer(id="a", assetId="x"), Layer(id="a", assetId="y")])


@pytest.mark.parametrize("changes", [{"fps": 29}, {"width": 1079}, {"fps": 0},
                                     {"scenes": []}, {"height": float("nan")}])
def test_invalid_project(changes):
    with pytest.raises(ValidationError):
        Project.model_validate(dict(characterId="a", scenes=[Scene().model_dump()], **changes)
                               if "scenes" not in changes else dict(characterId="a", **changes))


def test_actions_are_allowlisted():
    with pytest.raises(ValidationError):
        Scene(action="run-shell")
    with pytest.raises(ValidationError):
        Scene.model_validate({"duration": 3, "shell": "anything"})


def test_roundtrip_revision_and_undo(store):
    project = Project(characterId="test", scenes=[Scene()])
    saved = store.save_project(project, create=True)
    saved.title = "Changed"
    changed = store.save_project(saved)
    assert changed.revision == 2
    with pytest.raises(ValueError, match="conflict"):
        store.save_project(saved)
    restored = store.undo(saved.id)
    assert restored["title"] == "Dự án mới"
    assert restored["revision"] == 3
    assert store.get("projects", saved.id) == restored


def test_path_escape_rejected(store):
    for path in ("../outside.txt", "assets/../../outside"):
        with pytest.raises(ValueError):
            store.path(path)


def test_upload_preserves_original(store):
    buffer = io.BytesIO()
    Image.new("RGB", (100, 150), "cyan").save(buffer, "JPEG")
    data = buffer.getvalue()
    character = import_image(store, data, "../../unsafe.jpg", "User mascot")
    asset = store.get("assets", character.layers[0].assetId)
    assert store.path(asset["originalPath"]).read_bytes() == data
    assert store.path(asset["path"]).suffix == ".png"
    assert not character.approved and not character.face.enabled


@pytest.mark.parametrize("data", [b"<svg><script>alert(1)</script></svg>", b"not an image", b""])
def test_upload_rejects_active_or_invalid_content(store, data):
    with pytest.raises(ValueError):
        import_image(store, data, "image.png", "test")


@pytest.mark.parametrize("url", ["https://example.com", "http://127.0.0.1.evil.test",
                                 "http://127.0.0.1:8080/path", "http://user@localhost"])
def test_local_provider_rejects_remote_endpoints(url):
    with pytest.raises(ValueError):
        local_endpoint(url)


def test_audio_alignment_cues_and_end_boundary(store):
    fixture = create_fixture(store)
    project = fixture["project"]
    scene = project["scenes"][0]
    audio = synthesize(store, project, scene)
    seconds, envelope = analyze_audio(audio)
    assert len(envelope) == round(seconds * 50)
    assert max(envelope) > 0.1
    assert aligned_duration(1, seconds, 30) >= seconds + 0.2 - 0.001
    cues = caption_cues("Một hai ba bốn năm sáu bảy tám chín mười", seconds)
    assert cues[0]["start"] == 0
    assert abs(cues[-1]["end"] - seconds) < 0.002
    assert synthesize(store, project, scene) == audio


def test_scene_cache_changes_only_for_changed_scene(store):
    fixture = create_fixture(store)
    project, character = fixture["project"], fixture["character"]
    keys = [cache_key(store, project, s, character) for s in project["scenes"]]
    project["scenes"][0]["dialogue"] = "New scene text"
    after = [cache_key(store, project, s, character) for s in project["scenes"]]
    assert keys[0] != after[0]
    assert keys[1:] == after[1:]


def test_job_is_immutable_snapshot_and_cancel_retry(store):
    fixture = create_fixture(store)
    queue = JobQueue(store)
    project = fixture["project"]
    job = queue.create(project, fixture["character"])
    project["title"] = "Changed after enqueue"
    assert queue.get(job["id"])["projectTitle"] != project["title"]
    assert queue.cancel(job["id"])["status"] == "cancelled"
    retry = queue.retry(job["id"])
    assert retry["id"] != job["id"] and retry["status"] == "queued"


def test_external_ai_is_never_called_without_opt_in(store):
    fixture = create_fixture(store)
    with pytest.raises(ValueError, match="permission"):
        create_plan(store, PlanRequest(prompt="Test", provider="openai",
                                        characterId=fixture["character"]["id"]))


def test_demo_is_labelled_and_never_implicit(store):
    fixture = create_fixture(store)
    project = create_plan(store, PlanRequest(prompt="Test", characterId=fixture["character"]["id"]))
    assert project.isDemo and "FIXTURE" in project.title
    data = project.model_dump()
    data["isDemo"] = False
    with pytest.raises(ValueError, match="demo"):
        synthesize(store, data, data["scenes"][0])
