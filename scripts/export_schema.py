import json

from backend.core.models import Character, Project
from backend.core.storage import ROOT

if __name__ == "__main__":
    folder = ROOT / "packages/project-schema"
    folder.mkdir(parents=True, exist_ok=True)
    for model in (Project, Character):
        path = folder / f"{model.__name__.lower()}.schema.json"
        path.write_text(json.dumps(model.model_json_schema(), indent=2, ensure_ascii=False), encoding="utf-8")
        print(path.relative_to(ROOT))
