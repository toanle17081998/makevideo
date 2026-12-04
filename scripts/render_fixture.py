"""Render a visibly labelled offline fixture, without a paid API or model."""
import argparse
import json

from backend.core.storage import Storage
from backend.providers.speech import synthesize
from backend.services.fixtures import create_fixture
from backend.services.media import aligned_duration, analyze_audio, caption_cues, frame_count
from backend.services.renderer import compose, render_scene


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--full-hd", action="store_true")
    parser.add_argument("--seconds", type=float, default=9)
    arguments = parser.parse_args()
    storage = Storage()
    fixture = create_fixture(storage)
    project, character = fixture["project"], fixture["character"]
    if not project:
        raise RuntimeError("Fixture character exists but project missing; create a new demo project")
    if arguments.full_hd:
        project.update(width=1080, height=1920)
    project["targetDuration"] = arguments.seconds
    paths, aligned = [], []
    for scene in project["scenes"]:
        scene["duration"] = arguments.seconds / 3
        audio = synthesize(storage, project, scene)
        audio_duration, envelope = analyze_audio(audio)
        scene.update(audioDuration=audio_duration, envelope=envelope,
                     duration=aligned_duration(scene["duration"], audio_duration, project["fps"]),
                     captions=caption_cues(scene["dialogue"], audio_duration))
        scene["frameCount"] = frame_count(scene["duration"], project["fps"])
        path = render_scene(storage, project, scene, character, audio,
                            lambda value, stage: None, lambda: False)
        paths.append(path)
        aligned.append(scene)
        print(f"Rendered {scene['title']}: {path.name}", flush=True)
    result = compose(storage, paths, aligned, storage.path("renders/offline-fixture"))
    print(json.dumps(dict(video=result["video"], metadata=result["metadata"]), indent=2))


if __name__ == "__main__":
    main()
