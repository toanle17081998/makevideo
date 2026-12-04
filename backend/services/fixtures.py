import io
import math
import wave

import numpy as np
from PIL import Image, ImageDraw

from backend.core.models import Character, Face, Layer, Project, Scene, Voice
from backend.services.assets import store_bytes


def test_audio(seconds=2.5) -> bytes:
    """Clearly synthetic test tones, never presented as narrated speech."""
    rate = 48000
    t = np.arange(round(seconds * rate)) / rate
    gates = (np.sin(t * math.pi * 5) > -0.1) * np.minimum(1, t * 12) * np.minimum(1, (seconds - t) * 12)
    pcm = (np.sin(2 * math.pi * 190 * t) * 0.12 * gates * 32767).astype("<i2")
    stream = io.BytesIO()
    with wave.open(stream, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(rate)
        audio.writeframes(pcm.tobytes())
    return stream.getvalue()


def create_fixture(storage) -> dict:
    try:
        existing = storage.get("characters", "fixture_robot")
        try:
            project = storage.get("projects", "offline_fixture")
        except KeyError:
            project = fixture_project(storage).model_dump()
        return {"character": existing, "project": project}
    except KeyError:
        pass
    specs = [
        ("legs", (150, 90), 200, 425, "body", 0),
        ("body", (164, 150), 200, 330, "body", 2),
        ("head", (264, 210), 200, 165, "head", 4),
        ("arm", (65, 145), 104, 285, "arm", 3),
    ]
    layers = []
    for name, size, x, y, role, z in specs:
        image = Image.new("RGBA", size)
        draw = ImageDraw.Draw(image)
        cyan, navy, white = "#6cd7c8", "#173841", "#e3f8ef"
        if name == "legs":
            draw.rounded_rectangle((15, 0, 65, 88), 18, fill=navy)
            draw.rounded_rectangle((85, 0, 135, 88), 18, fill=navy)
            draw.rounded_rectangle((0, 60, 69, 89), 14, fill=white)
            draw.rounded_rectangle((81, 60, 149, 89), 14, fill=white)
        elif name == "body":
            draw.rounded_rectangle((0, 0, 163, 149), 35, fill=navy)
            draw.rounded_rectangle((13, 8, 150, 130), 28, fill=cyan)
            draw.ellipse((55, 38, 110, 93), fill=white)
            draw.rectangle((75, 49, 87, 81), fill=navy)
        elif name == "head":
            draw.rounded_rectangle((7, 24, 256, 204), 65, fill=navy)
            draw.rounded_rectangle((0, 10, 263, 190), 62, fill=cyan)
            draw.rounded_rectangle((25, 40, 238, 159), 45, fill=white)
            draw.line((132, 12, 132, 0), fill=navy, width=8)
            draw.ellipse((121, 0, 143, 20), fill="#f6d37a")
        else:
            draw.rounded_rectangle((5, 0, 59, 110), 24, fill=navy)
            draw.rounded_rectangle((10, 4, 54, 103), 20, fill=cyan)
            draw.ellipse((0, 90, 64, 144), fill=white)
        buffer = io.BytesIO()
        image.save(buffer, "PNG")
        asset = store_bytes(storage, buffer.getvalue(), "png", {
            "source": "original-test-artwork", "license": "Project test fixture; original artwork",
            "mime": "image/png", "width": size[0], "height": size[1],
        })
        layers.append(Layer(id=f"fixture_{name}", name=name, assetId=asset["id"],
                            x=x, y=y, role=role, z=z, pivotY=0.12 if role == "arm" else 0.5))
    character = Character(id="fixture_robot", name="Orbit — OFFLINE TEST (not EAUT)",
                          isDemo=True, approved=True, layers=layers,
                          face=Face(enabled=True, x=200, y=160, eyeY=-10, mouthY=30),
                          palette=["#6cd7c8", "#173841", "#e3f8ef"],
                          description="Original generic robot fixture. Not an EAUT reference.",
                          identityRules=["Keep original test artwork", "Never label this as EAUT"])
    storage.put("characters", character.id, character.model_dump())
    project = fixture_project(storage)
    return {"character": character.model_dump(), "project": project.model_dump()}


def fixture_project(storage):
    project = Project(id="offline_fixture", title="Offline pipeline test · synthetic tones", characterId="fixture_robot",
                      width=360, height=640, targetDuration=9, isDemo=True,
                      voice=Voice(provider="demo"),
                      scenes=[
                          Scene(title="Hello, local animation", dialogue="Offline fixture: synthetic audio, not speech.",
                                action="wave", duration=3, background="#173841"),
                          Scene(title="Deterministic by design", dialogue="Energy-driven mouth animation test.",
                                action="talk", duration=3, background="#213650", camera="slow_zoom_in"),
                          Scene(title="Your mascot. Your studio.", dialogue="Render, edit a scene, and render again.",
                                action="point", duration=3, background="#2c3e38"),
                      ])
    project = storage.save_project(project, create=True)
    return project
