from backend.core.models import Project
from backend.core.storage import Storage
from backend.services.fixtures import create_fixture


def test_fixture_reuse_never_selects_an_unrelated_user_project(tmp_path):
    storage = Storage(tmp_path)
    first = create_fixture(storage)
    user_project = Project.model_validate(dict(first["project"], id="other_project", title="My own draft", revision=0))
    storage.save_project(user_project, create=True)
    again = create_fixture(storage)
    assert again["project"]["id"] == "offline_fixture"
    assert again["project"]["title"] != "My own draft"
