import math

import pytest

from backend.core.storage import Storage
from backend.providers.speech import synthesize
from backend.services.fixtures import create_fixture
from backend.services.media import (
    aligned_duration, analyze_audio, binary, caption_cues, frame_count, probe, run_media,
)
from backend.services.renderer import compose, render_scene


@pytest.mark.render
def test_real_movie_and_scene_cache(tmp_path):
    storage = Storage(tmp_path)
    fixture = create_fixture(storage)
    project, character = fixture["project"], fixture["character"]
    project.update(width=180, height=320, fps=30)
    paths, scenes = [], []
    for scene in project["scenes"]:
        scene["duration"] = 1.02
        audio = synthesize(storage, project, scene)
        seconds, envelope = analyze_audio(audio)
        scene.update(audioDuration=seconds, envelope=envelope,
                     duration=aligned_duration(scene["duration"], seconds, project["fps"]),
                     captions=caption_cues(scene["dialogue"], seconds))
        scene["frameCount"] = frame_count(scene["duration"], project["fps"])
        path = render_scene(storage, project, scene, character, audio, lambda *_: None, lambda: False)
        before = path.stat().st_mtime_ns
        assert render_scene(storage, project, scene, character, audio, lambda *_: None, lambda: False) == path
        assert path.stat().st_mtime_ns == before
        assert int(next(s for s in probe(path)["streams"] if s["codec_type"] == "video")["nb_frames"]) == 31
        paths.append(path)
        scenes.append(scene)
    output = compose(storage, paths, scenes, storage.path("renders/test"))
    metadata = output["metadata"]
    video = next(s for s in metadata["streams"] if s["codec_type"] == "video")
    audio = next(s for s in metadata["streams"] if s["codec_type"] == "audio")
    assert (video["width"], video["height"], video["codec_name"]) == (180, 320, "h264")
    assert video["avg_frame_rate"] == "30/1" and int(video["nb_frames"]) == 93
    assert audio["codec_name"] == "aac"
    assert abs(float(video["duration"]) - sum(s["duration"] for s in scenes)) < 0.04
    assert abs(float(audio["duration"]) - float(video["duration"])) < 0.05
    assert abs(float(video["start_time"]) - float(audio["start_time"])) < 0.034
    assert storage.path(output["srt"]).read_text(encoding="utf-8").startswith("1\n")
    assert storage.path(output["vtt"]).read_text(encoding="utf-8").startswith("WEBVTT")
    run_media([binary("ffmpeg"), "-v", "error", "-i", str(storage.path(output["video"])),
               "-f", "null", "-"])
