import io

import pytest
from PIL import Image

from backend.core.models import Action, PlanRequest
from backend.core.storage import Storage
from backend.providers.director import create_plan
from backend.services.assets import import_image


def test_manual_script_preserves_user_text_without_ai_or_demo(tmp_path):
    storage = Storage(tmp_path)
    buffer = io.BytesIO()
    Image.new("RGBA", (64, 64), "cyan").save(buffer, "PNG")
    character = import_image(storage, buffer.getvalue(), "my-art.png", "My own mascot")
    text = "Xin chào các bạn!\nCùng khám phá môi trường học tập.\nHẹn gặp lại!"
    project = create_plan(storage, PlanRequest(provider="manual", prompt=text,
                                               characterId=character.id, targetDuration=30))
    assert not project.isDemo and not project.allowExternal
    assert project.voice.provider == "import"
    assert [scene.dialogue for scene in project.scenes] == text.splitlines()
    assert len(project.scenes) == 3
    # Flat artwork has no arm; the planner must not promise a wave it cannot render.
    assert project.scenes[0].action == Action.nod
    with pytest.raises(ValueError, match="non-empty"):
        create_plan(storage, PlanRequest(provider="manual", prompt=" \n ",
                                        characterId=character.id, targetDuration=30))
