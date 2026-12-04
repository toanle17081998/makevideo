"""Generate a deterministic HyperFrames composition from mascot image + timed scenes."""

from __future__ import annotations

import html
import json
import shutil
from pathlib import Path


def _build_scene_html(idx: int, scene: dict, start: float, duration: float) -> str:
    title = html.escape(scene.get("title", f"Szene {idx + 1}"))
    badge = html.escape(scene.get("badge", ""))
    de_text = html.escape(scene.get("deText", ""))
    vi_meaning = html.escape(scene.get("viMeaning", ""))
    note = html.escape(scene.get("note", ""))
    bg_from = html.escape(scene.get("bgFrom", "#0f172a"))
    bg_to = html.escape(scene.get("bgTo", "#1e293b"))
    accent = html.escape(scene.get("accent", "#38bdf8"))
    badge_html = f'<div class="scene-badge">{badge}</div>' if badge else ""
    flashcard_html = ""
    if de_text or vi_meaning:
        de_el = f'<div class="card-de" style="color: {accent};">{de_text}</div>' if de_text else ""
        vi_el = f'<div class="card-vi">{vi_meaning}</div>' if vi_meaning else ""
        note_el = f'<div class="card-note">{note}</div>' if note else ""
        flashcard_html = (
            f'          <div class="flashcard">\n'
            f"            {de_el}\n"
            f"            {vi_el}\n"
            f"            {note_el}\n"
            f"          </div>\n"
        )
    return (
        f'      <section id="scene-{idx}" class="clip scene-layer" '
        f'data-start="{start:.3f}" data-duration="{duration:.3f}" data-track-index="0">\n'
        f'        <div class="scene-bg" style="background: linear-gradient(155deg, {bg_from}, {bg_to});"></div>\n'
        f'        <div class="scene-header" id="scene-header-{idx}">\n'
        f"          {badge_html}\n"
        f'          <h2 class="scene-title" style="color: {accent};">{title}</h2>\n'
        f"{flashcard_html}"
        f"        </div>\n"
        f"      </section>"
    )


def build_hyperframes_project(
    *,
    project_dir: Path,
    mascot_image: Path,
    scenes: list[dict],
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    title: str = "Mascot Talk DE",
) -> Path:
    """Create a complete HyperFrames composition directory ready for check & render."""
    project_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = project_dir / "assets"
    audio_dir = project_dir / "audio"
    assets_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)

    mascot_dest = assets_dir / f"mascot_default{mascot_image.suffix.lower()}"
    shutil.copy2(mascot_image, mascot_dest)

    total_duration = sum(float(s["duration"]) for s in scenes)
    scene_blocks: list[str] = []
    mascot_blocks: list[str] = []
    audio_blocks: list[str] = []
    timeline_meta: list[dict] = []

    cursor = 0.0
    for idx, scene in enumerate(scenes):
        dur = float(scene["duration"])
        scene_blocks.append(_build_scene_html(idx, scene, cursor, dur))

        sc_mascot = Path(scene["mascotPath"]) if scene.get("mascotPath") else mascot_image
        sc_asset_name = f"mascot_{idx:02d}{sc_mascot.suffix.lower()}"
        shutil.copy2(sc_mascot, assets_dir / sc_asset_name)
        mascot_blocks.append(
            f'          <div id="mascot-slot-{idx}" class="clip mascot-slot" '
            f'data-start="{cursor:.3f}" data-duration="{dur:.3f}" data-track-index="2">\n'
            f'            <img id="mascot-img-{idx}" class="mascot-img" src="assets/{sc_asset_name}" alt="Mascot" />\n'
            f"          </div>"
        )

        wav_src = Path(scene["wavPath"])
        wav_dest = audio_dir / f"scene_{idx:02d}.wav"
        shutil.copy2(wav_src, wav_dest)
        audio_blocks.append(
            f'      <audio id="voice-{idx}" src="audio/scene_{idx:02d}.wav" '
            f'data-start="{cursor:.3f}" data-duration="{dur:.3f}" '
            f'data-track-index="1" data-volume="1"></audio>'
        )

        timeline_meta.append(
            {
                "index": idx,
                "start": round(cursor, 3),
                "duration": round(dur, 3),
                "action": scene.get("action", "talk"),
                "energy": scene.get("energy", [0.0]),
            }
        )
        cursor += dur

    comp_id = "mascot-talk"
    is_portrait = width <= height
    mascot_max_w = "74%" if is_portrait else "40%"
    mascot_bottom = "23%" if is_portrait else "14%"
    title_size = "46px" if is_portrait else "52px"

    html_doc = f"""<!doctype html>
<html lang="de">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={width}, height={height}" />
    <title>{html.escape(title)}</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      * {{
        box-sizing: border-box;
      }}
      body {{
        margin: 0;
        background: #0b0f14;
        color: #f8fafc;
        font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      }}
      #root {{
        position: relative;
        width: 100%;
        height: 100%;
        overflow: hidden;
      }}
      .clip {{
        position: absolute;
        inset: 0;
      }}
      .scene-bg {{
        position: absolute;
        inset: 0;
      }}
      .scene-header {{
        position: absolute;
        top: 64px;
        left: 56px;
        right: 56px;
        display: flex;
        flex-direction: column;
        gap: 14px;
        align-items: flex-start;
        z-index: 2;
      }}
      .scene-badge {{
        display: inline-block;
        padding: 8px 18px;
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.14);
        border: 1px solid rgba(255, 255, 255, 0.25);
        font-size: 24px;
        font-weight: 700;
        letter-spacing: 0.04em;
        color: #f8fafc;
      }}
      .scene-title {{
        margin: 0;
        font-size: {title_size};
        line-height: 1.15;
        font-weight: 800;
        text-shadow: 0 4px 18px rgba(0, 0, 0, 0.35);
      }}
      .flashcard {{
        margin-top: 8px;
        width: 100%;
        padding: 26px 28px;
        border-radius: 24px;
        background: rgba(15, 23, 42, 0.72);
        border: 1px solid rgba(255, 255, 255, 0.2);
        box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35);
        display: flex;
        flex-direction: column;
        gap: 10px;
      }}
      .card-de {{
        font-size: 40px;
        font-weight: 800;
        line-height: 1.22;
      }}
      .card-vi {{
        font-size: 30px;
        font-weight: 600;
        color: #e2e8f0;
        line-height: 1.3;
      }}
      .card-note {{
        font-size: 24px;
        font-weight: 500;
        color: #94a3b8;
        line-height: 1.3;
      }}
      .mascot-stage {{
        position: absolute;
        left: 0;
        right: 0;
        bottom: {mascot_bottom};
        display: flex;
        justify-content: center;
        align-items: flex-end;
        pointer-events: none;
        z-index: 3;
      }}
      .mascot-rig {{
        width: {mascot_max_w};
        max-height: 58vh;
        display: flex;
        flex-direction: column;
        align-items: center;
        transform-origin: 50% 85%;
      }}
      .mascot-slot {{
        position: relative;
        inset: auto;
        width: 100%;
        display: flex;
        justify-content: center;
      }}
      .mascot-img {{
        width: 100%;
        height: auto;
        max-height: 54vh;
        object-fit: contain;
        filter: drop-shadow(0 24px 36px rgba(0, 0, 0, 0.45));
      }}
      .voice-ring {{
        margin-top: 14px;
        height: 10px;
        width: 180px;
        border-radius: 999px;
        background: rgba(56, 189, 248, 0.25);
        overflow: hidden;
      }}
      .voice-bar {{
        height: 100%;
        width: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #38bdf8, #818cf8);
        transform-origin: 0% 50%;
      }}
    </style>
  </head>
  <body>
    <div
      id="root"
      data-composition-id="{comp_id}"
      data-start="0"
      data-width="{width}"
      data-height="{height}"
      data-duration="{total_duration:.3f}"
    >
{chr(10).join(scene_blocks)}

      <div id="mascot-stage" class="mascot-stage">
        <div id="mascot-rig" class="mascot-rig">
{chr(10).join(mascot_blocks)}
          <div id="voice-ring-clip" class="clip voice-ring" style="position: relative; inset: auto;" data-start="0" data-duration="{total_duration:.3f}" data-track-index="3">
            <div id="voice-bar" class="voice-bar"></div>
          </div>
        </div>
      </div>

{chr(10).join(audio_blocks)}
    </div>

    <script>
      const FPS = {fps};
      const TOTAL_DURATION = {total_duration:.3f};
      const SCENES = {json.dumps(timeline_meta)};

      const tl = gsap.timeline({{ paused: true }});

      // Scene header entrances
      SCENES.forEach((sc) => {{
        tl.fromTo(
          "#scene-header-" + sc.index,
          {{ y: 26, opacity: 0 }},
          {{ y: 0, opacity: 1, duration: 0.45, ease: "power2.out" }},
          sc.start
        );

        // Action gesture per scene
        if (sc.action === "wave") {{
          tl.to("#mascot-rig", {{ rotation: -5, duration: 0.25, ease: "sine.inOut" }}, sc.start + 0.1)
            .to("#mascot-rig", {{ rotation: 5, duration: 0.28, ease: "sine.inOut" }}, sc.start + 0.35)
            .to("#mascot-rig", {{ rotation: 0, duration: 0.25, ease: "sine.out" }}, sc.start + 0.65);
        }} else if (sc.action === "nod") {{
          tl.to("#mascot-rig", {{ y: 14, rotation: 2, duration: 0.22, ease: "power1.inOut" }}, sc.start + 0.15)
            .to("#mascot-rig", {{ y: 0, rotation: 0, duration: 0.25, ease: "power1.out" }}, sc.start + 0.37);
        }} else if (sc.action === "point") {{
          tl.to("#mascot-rig", {{ x: 18, rotation: 3, duration: 0.3, ease: "power2.out" }}, sc.start + 0.1)
            .to("#mascot-rig", {{ x: 0, rotation: 0, duration: 0.4, ease: "power2.inOut" }}, sc.start + Math.max(0.5, sc.duration - 0.5));
        }}
      }});

      // Deterministic audio-driven mouth/body pulse across entire duration
      const driver = {{ t: 0 }};
      tl.to(
        driver,
        {{
          t: TOTAL_DURATION,
          duration: TOTAL_DURATION,
          ease: "none",
          onUpdate: () => {{
            const now = driver.t;
            let active = SCENES[0];
            for (let i = 0; i < SCENES.length; i++) {{
              if (now >= SCENES[i].start) active = SCENES[i];
            }}
            const localTime = Math.max(0, now - active.start);
            const frameIdx = Math.min(
              active.energy.length - 1,
              Math.max(0, Math.floor(localTime * FPS))
            );
            const e = active.energy[frameIdx] || 0;
            const idleBob = Math.sin(now * Math.PI * 1.2) * 5;
            const talkScaleY = 1 + e * 0.032;
            const talkScaleX = 1 - e * 0.014;
            gsap.set("#mascot-img-" + active.index, {{
              y: idleBob - e * 8,
              scaleY: talkScaleY,
              scaleX: talkScaleX
            }});
            gsap.set("#voice-bar", {{
              scaleX: Math.max(0.08, e)
            }});
          }}
        }},
        0
      );

      window.__timelines["{comp_id}"] = tl;
    </script>
  </body>
</html>
"""
    (project_dir / "index.html").write_text(html_doc, encoding="utf-8")

    hf_config = {
        "name": title,
        "composition": "index.html",
        "width": width,
        "height": height,
        "fps": fps,
    }
    (project_dir / "hyperframes.json").write_text(json.dumps(hf_config, indent=2), encoding="utf-8")
    return project_dir
