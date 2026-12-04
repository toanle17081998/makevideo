"""Multi-character interactive 2.5D animated show composer for HyperFrames."""

from __future__ import annotations

import html
import json
import math
import shutil
from pathlib import Path


def _script_json(value) -> str:
    return json.dumps(value).replace("<", "\\u003c")


def _scenery_svg(setting: str, width: int, height: int) -> str:
    """Return a rich multi-layered illustrated SVG environment (no flat boring gradients)."""
    is_portrait = width <= height
    floor_y = int(height * (0.76 if is_portrait else 0.78))

    if setting == "cafe":
        return f"""
        <svg class="scenery-svg" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid slice">
          <defs>
            <linearGradient id="cafeWall" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#2b1810"/>
              <stop offset="100%" stop-color="#432518"/>
            </linearGradient>
            <radialGradient id="lampGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stop-color="#fde68a" stop-opacity="0.55"/>
              <stop offset="100%" stop-color="#fde68a" stop-opacity="0"/>
            </radialGradient>
          </defs>
          <rect width="{width}" height="{height}" fill="url(#cafeWall)"/>
          <!-- Cafe street window -->
          <rect x="{int(width*0.08)}" y="{int(height*0.18)}" width="{int(width*0.84)}" height="{int(height*0.44)}" rx="22" fill="#1e293b" stroke="#78350f" stroke-width="14"/>
          <circle cx="{int(width*0.25)}" cy="{int(height*0.32)}" r="90" fill="#38bdf8" opacity="0.14"/>
          <rect x="{int(width*0.08)}" y="{int(height*0.50)}" width="{int(width*0.84)}" height="{int(height*0.12)}" fill="#0f172a" opacity="0.55"/>
          <!-- German awning stripes -->
          <rect x="{int(width*0.04)}" y="{int(height*0.13)}" width="{int(width*0.92)}" height="36" rx="10" fill="#18181b"/>
          <rect x="{int(width*0.04)}" y="{int(height*0.13)+36}" width="{int(width*0.92)}" height="32" fill="#dc2626"/>
          <rect x="{int(width*0.04)}" y="{int(height*0.13)+68}" width="{int(width*0.92)}" height="28" rx="8" fill="#facc15"/>
          <!-- Warm hanging Edison lamps -->
          <circle cx="{int(width*0.24)}" cy="{int(height*0.27)}" r="170" fill="url(#lampGlow)"/>
          <circle cx="{int(width*0.76)}" cy="{int(height*0.27)}" r="170" fill="url(#lampGlow)"/>
          <line x1="{int(width*0.24)}" y1="0" x2="{int(width*0.24)}" y2="{int(height*0.24)}" stroke="#fbbf24" stroke-width="4"/>
          <circle cx="{int(width*0.24)}" cy="{int(height*0.25)}" r="18" fill="#fef08a"/>
          <line x1="{int(width*0.76)}" y1="0" x2="{int(width*0.76)}" y2="{int(height*0.24)}" stroke="#fbbf24" stroke-width="4"/>
          <circle cx="{int(width*0.76)}" cy="{int(height*0.25)}" r="18" fill="#fef08a"/>
          <!-- Wooden cafe floor -->
          <rect x="0" y="{floor_y}" width="{width}" height="{height - floor_y}" fill="#5c341f"/>
          <rect x="0" y="{floor_y}" width="{width}" height="14" fill="#7c472b"/>
          <!-- Bistro coffee counter hint & steaming cup -->
          <ellipse cx="{int(width*0.5)}" cy="{int(floor_y + (height-floor_y)*0.68)}" rx="{int(width*0.22)}" ry="26" fill="#3b1f12"/>
          <rect x="{int(width*0.47)}" y="{int(floor_y + (height-floor_y)*0.52)}" width="64" height="44" rx="10" fill="#f8fafc"/>
          <path id="env-steam-1" d="M {int(width*0.49)} {int(floor_y + (height-floor_y)*0.50)} Q {int(width*0.47)} {int(floor_y + (height-floor_y)*0.40)} {int(width*0.50)} {int(floor_y + (height-floor_y)*0.31)}" stroke="#f8fafc" stroke-width="5" fill="none" stroke-linecap="round" opacity="0.55"/>
          <path id="env-steam-2" d="M {int(width*0.52)} {int(floor_y + (height-floor_y)*0.49)} Q {int(width*0.54)} {int(floor_y + (height-floor_y)*0.39)} {int(width*0.51)} {int(floor_y + (height-floor_y)*0.29)}" stroke="#f8fafc" stroke-width="4" fill="none" stroke-linecap="round" opacity="0.4"/>
        </svg>"""

    if setting == "berlin_street":
        return f"""
        <svg class="scenery-svg" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid slice">
          <defs>
            <linearGradient id="berlinSky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#0284c7"/>
              <stop offset="68%" stop-color="#bae6fd"/>
              <stop offset="100%" stop-color="#e0f2fe"/>
            </linearGradient>
          </defs>
          <rect width="{width}" height="{height}" fill="url(#berlinSky)"/>
          <!-- Drifting clouds -->
          <g id="env-cloud-1" opacity="0.88">
            <ellipse cx="{int(width*0.22)}" cy="{int(height*0.16)}" rx="95" ry="34" fill="#ffffff"/>
            <ellipse cx="{int(width*0.27)}" cy="{int(height*0.14)}" rx="65" ry="30" fill="#ffffff"/>
          </g>
          <g id="env-cloud-2" opacity="0.8">
            <ellipse cx="{int(width*0.76)}" cy="{int(height*0.21)}" rx="85" ry="28" fill="#ffffff"/>
            <ellipse cx="{int(width*0.81)}" cy="{int(height*0.19)}" rx="55" ry="24" fill="#ffffff"/>
          </g>
          <!-- Berlin TV Tower & European townhouses -->
          <rect x="{int(width*0.49)}" y="{int(height*0.26)}" width="12" height="{int(height*0.5)}" fill="#64748b"/>
          <circle cx="{int(width*0.496)}" cy="{int(height*0.36)}" r="28" fill="#94a3b8"/>
          <line x1="{int(width*0.496)}" y1="{int(height*0.19)}" x2="{int(width*0.496)}" y2="{int(height*0.33)}" stroke="#64748b" stroke-width="5"/>
          <rect x="{int(width*0.05)}" y="{int(height*0.44)}" width="{int(width*0.26)}" height="{floor_y - int(height*0.44)}" fill="#fde68a"/>
          <polygon points="{int(width*0.04)},{int(height*0.44)} {int(width*0.18)},{int(height*0.36)} {int(width*0.32)},{int(height*0.44)}" fill="#b45309"/>
          <rect x="{int(width*0.69)}" y="{int(height*0.42)}" width="{int(width*0.27)}" height="{floor_y - int(height*0.42)}" fill="#fecdd3"/>
          <polygon points="{int(width*0.68)},{int(height*0.42)} {int(width*0.82)},{int(height*0.34)} {int(width*0.97)},{int(height*0.42)}" fill="#9f1239"/>
          <!-- Linden trees -->
          <circle cx="{int(width*0.10)}" cy="{int(floor_y - 90)}" r="85" fill="#15803d"/>
          <circle cx="{int(width*0.91)}" cy="{int(floor_y - 95)}" r="90" fill="#166534"/>
          <!-- Cobblestone sidewalk -->
          <rect x="0" y="{floor_y}" width="{width}" height="{height - floor_y}" fill="#334155"/>
          <rect x="0" y="{floor_y}" width="{width}" height="18" fill="#64748b"/>
        </svg>"""

    if setting == "park":
        return f"""
        <svg class="scenery-svg" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid slice">
          <defs>
            <linearGradient id="parkSky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#1d4ed8"/>
              <stop offset="60%" stop-color="#93c5fd"/>
              <stop offset="100%" stop-color="#fef3c7"/>
            </linearGradient>
          </defs>
          <rect width="{width}" height="{height}" fill="url(#parkSky)"/>
          <circle cx="{int(width*0.82)}" cy="{int(height*0.16)}" r="72" fill="#fde047" opacity="0.85"/>
          <!-- Rolling hills -->
          <ellipse cx="{int(width*0.3)}" cy="{floor_y}" rx="{int(width*0.65)}" ry="180" fill="#15803d"/>
          <ellipse cx="{int(width*0.8)}" cy="{floor_y + 20}" rx="{int(width*0.6)}" ry="165" fill="#166534"/>
          <!-- Autumn trees -->
          <rect x="{int(width*0.09)}" y="{floor_y - 170}" width="26" height="175" fill="#78350f"/>
          <circle cx="{int(width*0.10)}" cy="{floor_y - 190}" r="105" fill="#ea580c"/>
          <circle cx="{int(width*0.15)}" cy="{floor_y - 160}" r="80" fill="#f59e0b"/>
          <rect x="{int(width*0.88)}" y="{floor_y - 180}" width="28" height="185" fill="#78350f"/>
          <circle cx="{int(width*0.89)}" cy="{floor_y - 200}" r="110" fill="#d97706"/>
          <!-- Park path -->
          <rect x="0" y="{floor_y}" width="{width}" height="{height - floor_y}" fill="#14532d"/>
          <ellipse cx="{int(width*0.5)}" cy="{int(floor_y + (height-floor_y)*0.55)}" rx="{int(width*0.55)}" ry="120" fill="#d6d3d1" opacity="0.28"/>
        </svg>"""

    # Default: "classroom" (Warm German Classroom)
    return f"""
    <svg class="scenery-svg" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid slice">
      <defs>
        <linearGradient id="classWall" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#1e293b"/>
          <stop offset="100%" stop-color="#334155"/>
        </linearGradient>
        <linearGradient id="sunBeam" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#fef08a" stop-opacity="0.24"/>
          <stop offset="100%" stop-color="#fef08a" stop-opacity="0"/>
        </linearGradient>
      </defs>
      <rect width="{width}" height="{height}" fill="url(#classWall)"/>
      <!-- Classroom sunlit window -->
      <rect x="44" y="{int(height*0.18)}" width="160" height="310" rx="14" fill="#38bdf8" opacity="0.35" stroke="#94a3b8" stroke-width="10"/>
      <polygon id="env-sunbeam" points="44,{int(height*0.18)} 204,{int(height*0.18)} {int(width*0.58)},{floor_y} 90,{floor_y}" fill="url(#sunBeam)"/>
      <!-- Classroom green chalkboard in upper-middle -->
      <rect x="{int(width*0.11)}" y="{int(height*0.13)}" width="{int(width*0.78)}" height="{int(height*0.26)}" rx="18" fill="#14532d" stroke="#b45309" stroke-width="16"/>
      <rect x="{int(width*0.20)}" y="{int(height*0.39)}" width="{int(width*0.60)}" height="12" rx="5" fill="#92400e"/>
      <!-- German mini flag badge on chalkboard corner -->
      <g>
        <rect x="{int(width*0.81)}" y="{int(height*0.15)}" width="52" height="11" fill="#18181b"/>
        <rect x="{int(width*0.81)}" y="{int(height*0.15)+11}" width="52" height="11" fill="#dc2626"/>
        <rect x="{int(width*0.81)}" y="{int(height*0.15)+22}" width="52" height="11" fill="#facc15"/>
      </g>
      <!-- Warm wooden classroom floor -->
      <rect x="0" y="{floor_y}" width="{width}" height="{height - floor_y}" fill="#78350f"/>
      <rect x="0" y="{floor_y}" width="{width}" height="16" fill="#b45309"/>
    </svg>"""


def _seeded_particles(count: int, seed: int = 42) -> list[dict]:
    """Generate deterministic confetti particle trajectories (no render-time Math.random)."""
    s = seed
    out = []
    colors = ["#38bdf8", "#facc15", "#fb7185", "#4ade80", "#c084fc", "#fb923c"]
    for i in range(count):
        s = (1103515245 * s + 12345) & 0x7FFFFFFF
        rx = (s % 1000) / 1000.0
        s = (1103515245 * s + 12345) & 0x7FFFFFFF
        ry = (s % 1000) / 1000.0
        s = (1103515245 * s + 12345) & 0x7FFFFFFF
        rrot = (s % 720) - 360
        out.append(
            {
                "id": i,
                "x0": round(0.15 + rx * 0.70, 3),
                "vx": round((rx - 0.5) * 520, 1),
                "vy": round(-620 - ry * 420, 1),
                "rot": rrot,
                "color": colors[i % len(colors)],
            }
        )
    return out


def build_interactive_show(
    *,
    project_dir: Path,
    cast: list[dict],
    turns: list[dict],
    sfx_events: list[dict],
    setting: str = "classroom",
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    title: str = "EUNO German Show",
    backgrounds: list[dict] | None = None,
) -> Path:
    """Create a multi-character interactive 2.5D HyperFrames composition."""
    project_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = project_dir / "assets"
    audio_dir = project_dir / "audio"
    assets_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)
    engine = Path(__file__).resolve().parents[1] / "packages/animation-engine/renderer.js"
    (project_dir / "renderer.js").write_text(engine.read_text(encoding="utf-8").replace("export ", ""), encoding="utf-8")
    gsap_root = engine.parents[2] / "node_modules/gsap"
    gsap_script = gsap_root / "dist/gsap.min.js"
    if not gsap_script.is_file():
        raise FileNotFoundError("Thiếu GSAP local; chạy npm ci ở thư mục ứng dụng trước khi dựng")
    shutil.copy2(gsap_script, project_dir / "gsap.min.js")
    if (gsap_root / "LICENSE").is_file():
        shutil.copy2(gsap_root / "LICENSE", project_dir / "GSAP-LICENSE.txt")
    background_images, background_tags = {}, []
    for index, background in enumerate(backgrounds or []):
        if not background.get("imagePath"):
            continue
        filename = f"background_{index:02d}.png"
        shutil.copy2(background["imagePath"], assets_dir / filename)
        image_id = f"background-image-{index}"
        background_images[background["id"]] = image_id
        background_tags.append(f'<img id="{image_id}" class="backdrop-source" src="assets/{filename}" alt="" hidden />')

    # Copy all unique character pose images into assets/
    copied_images: dict[str, str] = {}
    cast_meta: list[dict] = []
    for actor in cast:
        poses_map: dict[str, str] = {}
        for pose_key, src_path_str in actor["poses"].items():
            src_p = Path(src_path_str)
            if src_path_str not in copied_images:
                safe_name = f"actor_{len(copied_images):02d}_{src_p.name.replace(' ', '_')}"
                shutil.copy2(src_p, assets_dir / safe_name)
                copied_images[src_path_str] = safe_name
            poses_map[pose_key] = copied_images[src_path_str]
        cast_meta.append(
            {
                "id": actor["id"],
                "name": actor["name"],
                "slot": actor["slot"],  # "left" | "center" | "right"
                "flipX": bool(actor.get("flipX", False)),
                "mouthX": float(actor.get("mouthX", 0.5)),
                "mouthY": float(actor.get("mouthY", 0.36)),
                "showMouth": bool(actor.get("showMouth", True)),
                "poses": poses_map,
            }
        )

    total_duration = max(1.0, sum(float(t["duration"]) for t in turns))
    audio_tags: list[str] = []
    bubble_tags: list[str] = []
    board_tags: list[str] = []
    turns_js: list[dict] = []

    for idx, turn in enumerate(turns):
        t_start = float(turn["start"])
        t_dur = float(turn["duration"])
        wav_src = Path(turn["wavPath"])
        wav_name = f"turn_{idx:03d}.wav"
        shutil.copy2(wav_src, audio_dir / wav_name)
        audio_tags.append(
            f'      <audio id="turn-audio-{idx}" src="audio/{wav_name}" '
            f'data-start="{t_start:.3f}" data-duration="{t_dur:.3f}" '
            f'data-track-index="1" data-volume="1"></audio>'
        )

        # Comic speech bubble for this turn
        speaker_id = turn["speakerId"]
        speaker_obj = next((a for a in cast_meta if a["id"] == speaker_id), cast_meta[0])
        slot = speaker_obj["slot"]
        lang_badge = "🇩🇪 TIẾNG ĐỨC" if turn["lang"] == "de" else "🇻🇳 TIẾNG VIỆT"
        bubble_cls = f"bubble-slot-{slot}"
        if turn["lang"] == "de":
            bubble_cls += " bubble-german"

        bubble_tags.append(
            f'      <div id="bubble-clip-{idx}" class="clip bubble-layer" '
            f'data-start="{t_start:.3f}" data-duration="{t_dur:.3f}" data-track-index="3">\n'
            f'        <div id="bubble-card-{idx}" class="speech-bubble {bubble_cls}">\n'
            f'          <div class="bubble-meta">'
            f'<span class="bubble-speaker">{html.escape(speaker_obj["name"])}</span>'
            f'<span class="bubble-lang">{lang_badge}</span>'
            f"</div>\n"
            f'          <div class="bubble-text">{html.escape(turn["text"])}</div>\n'
            f'          <div class="bubble-tail tail-{slot}"></div>\n'
            f"        </div>\n"
            f"      </div>"
        )

        # Vocabulary board card when present
        if turn.get("boardDe"):
            note_html = (
                f'<div class="board-note">💡 {html.escape(turn["boardNote"])}</div>'
                if turn.get("boardNote")
                else ""
            )
            board_tags.append(
                f'        <div id="board-clip-{idx}" class="clip board-clip" '
                f'data-start="{t_start:.3f}" data-duration="{t_dur:.3f}" data-track-index="2">\n'
                f'          <div id="board-inner-{idx}" class="board-card">\n'
                f'            <div class="board-de">{html.escape(turn["boardDe"])}</div>\n'
                f'            <div class="board-vi">{html.escape(turn.get("boardVi", ""))}</div>\n'
                f"            {note_html}\n"
                f"          </div>\n"
                f"        </div>"
            )

        turns_js.append(
            {
                "index": idx,
                "start": round(t_start, 3),
                "duration": round(t_dur, 3),
                "speakerId": speaker_id,
                "speakerSlot": slot,
                "lang": turn["lang"],
                "emotion": turn.get("emotion", "normal"),
                "fx": turn.get("fx", "none"),
                "hasBoard": bool(turn.get("boardDe")),
                "actorPoses": turn.get("actorPoses", {}),
                "energy": turn.get("energy", [0.0]),
                "backgroundId": turn.get("backgroundId"),
            }
        )

    # Copy & wire SFX audio clips
    copied_sfx: dict[str, str] = {}
    for s_idx, ev in enumerate(sfx_events):
        sfx_p = Path(ev["path"])
        if str(sfx_p) not in copied_sfx:
            sname = f"sfx_{sfx_p.name}"
            shutil.copy2(sfx_p, audio_dir / sname)
            copied_sfx[str(sfx_p)] = sname
        sname = copied_sfx[str(sfx_p)]
        s_start = max(0.0, min(total_duration - 0.05, float(ev["start"])))
        audio_tags.append(
            f'      <audio id="sfx-audio-{s_idx}" src="audio/{sname}" '
            f'data-start="{s_start:.3f}" data-track-index="4" '
            f'data-volume="{float(ev.get("volume", 0.5)):.2f}"></audio>'
        )

    # Build actor stage HTML
    actor_html_blocks: list[str] = []
    for actor in cast_meta:
        aid = actor["id"]
        slot = actor["slot"]
        pose_imgs = []
        for p_key, asset_file in actor["poses"].items():
            flip_cls = " pose-flip" if actor["flipX"] else ""
            pose_imgs.append(
                f'              <img id="pose-{aid}-{p_key}" class="actor-pose{flip_cls}" '
                f'src="assets/{asset_file}" alt="{html.escape(actor["name"])}" />'
            )
        mouth_el = (
            f'              <div id="mouth-{aid}" class="actor-mouth" '
            f'style="left: {actor["mouthX"]*100:.1f}%; top: {actor["mouthY"]*100:.1f}%;">'
            f'<div class="mouth-tongue"></div></div>\n'
            if actor["showMouth"]
            else ""
        )
        actor_html_blocks.append(
            f'          <div id="actor-wrap-{aid}" class="actor-slot slot-{slot}" data-layout-allow-overlap>\n'
            f'            <div id="shadow-{aid}" class="actor-shadow"></div>\n'
            f'            <div id="emote-{aid}" class="actor-emote" aria-hidden="true"></div>\n'
            f'            <div id="rig-{aid}" class="actor-rig">\n'
            f"{chr(10).join(pose_imgs)}\n"
            f"{mouth_el}"
            f"            </div>\n"
            f'            <div class="actor-nametag">{html.escape(actor["name"])}</div>\n'
            f"          </div>"
        )

    confetti_data = _seeded_particles(34)
    confetti_els = "\n".join(
        f'        <div id="conf-{p["id"]}" class="confetti-piece" style="background:{p["color"]};"></div>'
        for p in confetti_data
    )
    sparkle_els = "\n".join(
        f'        <div id="spark-{i}" class="sparkle-star"></div>' for i in range(8)
    )

    is_portrait = width <= height
    actor_w = "35%" if is_portrait else "22%"
    center_w = "26%" if is_portrait else "17%"
    stage_bottom = "13%" if is_portrait else "9.5%"
    board_top = "8.5%" if is_portrait else "9.5%"
    bubble_top = "33%" if is_portrait else "34%"

    comp_id = "euno-show"
    scenery_markup = _scenery_svg(setting, width, height)

    html_doc = f"""<!doctype html>
<html lang="vi">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={width}, height={height}" />
    <title>{html.escape(title)}</title>
    <script src="gsap.min.js"></script>
    <script src="renderer.js"></script>
    <style>
      * {{
        box-sizing: border-box;
      }}
      html, body {{
        width: 100%;
        height: 100%;
        margin: 0;
        background: #0f172a;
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
        pointer-events: none;
      }}
      #world-camera {{
        position: absolute;
        inset: 0;
        transform-origin: 50% 62%;
      }}
      .scenery-svg {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
      }}
      #background-canvas {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
      }}
      /* Vocabulary Chalkboard / Showcase Card */
      .board-clip {{
        display: flex;
        justify-content: center;
        align-items: flex-start;
        padding-top: {board_top};
        z-index: 4;
      }}
      .board-card {{
        width: {("76%" if is_portrait else "56%")};
        padding: 22px 28px;
        border-radius: 22px;
        background: rgba(15, 23, 42, 0.82);
        border: 3px solid rgba(250, 204, 21, 0.78);
        box-shadow: 0 18px 44px rgba(0, 0, 0, 0.42), 0 0 32px rgba(250, 204, 21, 0.25);
        text-align: center;
      }}
      .board-de {{
        font-size: {("46px" if is_portrait else "50px")};
        font-weight: 850;
        color: #fef08a;
        line-height: 1.18;
        letter-spacing: -0.01em;
      }}
      .board-vi {{
        margin-top: 8px;
        font-size: {("30px" if is_portrait else "32px")};
        font-weight: 650;
        color: #f8fafc;
        line-height: 1.28;
      }}
      .board-note {{
        margin-top: 8px;
        font-size: 22px;
        font-weight: 500;
        color: #bae6fd;
      }}
      /* Characters Stage */
      .actors-stage {{
        position: absolute;
        left: 2%;
        right: 2%;
        bottom: {stage_bottom};
        height: 46%;
        z-index: 6;
      }}
      .actor-slot {{
        position: absolute;
        bottom: 0;
        width: {actor_w};
        display: flex;
        flex-direction: column;
        align-items: center;
      }}
      .slot-left {{
        left: {("1%" if is_portrait else "11%")};
      }}
      .slot-right {{
        right: {("1%" if is_portrait else "11%")};
      }}
      .slot-center {{
        left: {("37%" if is_portrait else "41.5%")};
        width: {center_w};
        bottom: -1%;
        z-index: 7;
      }}
      .actor-rig {{
        position: relative;
        width: 100%;
        aspect-ratio: 4 / 5;
        transform-origin: 50% 92%;
      }}
      .slot-center .actor-rig {{
        aspect-ratio: 1 / 1;
      }}
      .actor-pose {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        object-fit: contain;
        filter: drop-shadow(0 16px 24px rgba(0, 0, 0, 0.42));
      }}
      .pose-flip {{
        scale: -1 1;
      }}
      .actor-mouth {{
        position: absolute;
        width: 26px;
        height: 18px;
        margin-left: -13px;
        margin-top: -9px;
        border-radius: 4px 4px 16px 16px;
        background: #7f1d1d;
        border: 2px solid #450a0a;
        overflow: hidden;
        opacity: 0;
        transform-origin: 50% 20%;
      }}
      .mouth-tongue {{
        position: absolute;
        bottom: -3px;
        left: 4px;
        right: 4px;
        height: 9px;
        border-radius: 50%;
        background: #fb7185;
      }}
      .actor-shadow {{
        position: absolute;
        bottom: 24px;
        width: 66%;
        height: 22px;
        border-radius: 50%;
        background: rgba(0, 0, 0, 0.38);
      }}
      .actor-emote {{
        position: absolute;
        top: -18px;
        width: 26px;
        height: 26px;
        border-radius: 50%;
        background: radial-gradient(circle, #fef08a 20%, #f59e0b 100%);
        box-shadow: 0 0 18px rgba(250, 204, 21, 0.85);
        opacity: 0;
        z-index: 9;
      }}
      .actor-nametag {{
        margin-top: 4px;
        padding: 5px 14px;
        border-radius: 999px;
        background: #0f172a;
        border: 2px solid rgba(255, 255, 255, 0.32);
        font-size: 20px;
        font-weight: 700;
        color: #f8fafc;
        white-space: nowrap;
      }}
      /* Comic Speech Bubbles */
      .bubble-layer {{
        z-index: 10;
      }}
      .speech-bubble {{
        position: absolute;
        top: {bubble_top};
        max-width: {("68%" if is_portrait else "44%")};
        padding: 18px 24px;
        border-radius: 26px;
        background: #ffffff;
        color: #0f172a;
        border: 4px solid #0f172a;
        box-shadow: 0 14px 30px rgba(0, 0, 0, 0.32);
        transform-origin: 50% 100%;
      }}
      .speech-bubble.bubble-german {{
        background: #fef9c3;
        border-color: #ca8a04;
      }}
      .bubble-slot-left {{
        left: {("6%" if is_portrait else "12%")};
      }}
      .bubble-slot-right {{
        right: {("6%" if is_portrait else "12%")};
      }}
      .bubble-slot-center {{
        left: 16%;
        right: 16%;
        margin: 0 auto;
      }}
      .bubble-meta {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 14px;
        margin-bottom: 6px;
      }}
      .bubble-speaker {{
        font-size: 21px;
        font-weight: 800;
        color: #1e3a8a;
      }}
      .bubble-lang {{
        font-size: 17px;
        font-weight: 750;
        padding: 3px 10px;
        border-radius: 999px;
        background: #cbd5e1;
        color: #0f172a;
      }}
      .bubble-text {{
        font-size: {("31px" if is_portrait else "28px")};
        font-weight: 700;
        line-height: 1.32;
      }}
      .bubble-tail {{
        position: absolute;
        bottom: -18px;
        width: 28px;
        height: 28px;
        background: inherit;
        border-right: 4px solid #0f172a;
        border-bottom: 4px solid #0f172a;
      }}
      .speech-bubble.bubble-german .bubble-tail {{
        border-color: #ca8a04;
      }}
      .tail-left {{
        left: 48px;
        rotate: 45deg;
      }}
      .tail-right {{
        right: 48px;
        rotate: 45deg;
      }}
      .tail-center {{
        left: 50%;
        margin-left: -14px;
        rotate: 45deg;
      }}
      /* FX Overlay: Sparkles & Confetti */
      .fx-layer {{
        position: absolute;
        inset: 0;
        pointer-events: none;
        z-index: 14;
      }}
      .confetti-piece {{
        position: absolute;
        top: 0;
        left: 0;
        width: 18px;
        height: 11px;
        border-radius: 3px;
        opacity: 0;
      }}
      .sparkle-star {{
        position: absolute;
        top: 20%;
        left: 50%;
        width: 22px;
        height: 22px;
        background: #fde047;
        clip-path: polygon(50% 0%, 64% 36%, 100% 50%, 64% 64%, 50% 100%, 36% 64%, 0% 50%, 36% 36%);
        opacity: 0;
      }}
      /* Episode Top Pill */
      .show-header {{
        position: absolute;
        inset: 0;
        padding: 22px 36px 0;
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        z-index: 12;
      }}
      .show-pill {{
        padding: 8px 18px;
        border-radius: 999px;
        background: #0f172a;
        border: 2px solid rgba(255, 255, 255, 0.28);
        font-size: 21px;
        font-weight: 750;
        color: #f8fafc;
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
      <div id="world-camera">
        {scenery_markup}
        <canvas id="background-canvas" width="{width}" height="{height}" aria-hidden="true"></canvas>

{chr(10).join(board_tags)}

        <div class="actors-stage">
{chr(10).join(actor_html_blocks)}
        </div>
      </div>

{chr(10).join(bubble_tags)}

      <div class="fx-layer">
{sparkle_els}
{confetti_els}
      </div>

      <div id="show-header-bar" class="clip show-header" data-start="0" data-duration="{total_duration:.3f}" data-track-index="0">
        <div class="show-pill">🇩🇪 {html.escape(title)}</div>
      </div>

{chr(10).join(audio_tags)}
    </div>
    {chr(10).join(background_tags)}

    <script>
      (async () => {{
      await Promise.all(Array.from(document.querySelectorAll(".backdrop-source")).map(image => image.decode()));
      const FPS = {fps};
      const WIDTH = {width};
      const HEIGHT = {height};
      const TOTAL_DURATION = {total_duration:.3f};
      const CAST = {_script_json(cast_meta)};
      const TURNS = {_script_json(turns_js)};
      const CONFETTI = {_script_json(confetti_data)};
      const BACKGROUND_IMAGES = {_script_json(background_images)};
      const IS_STANDALONE_PREVIEW = !window.__hyperframes;
      const TIMED_CLIPS = IS_STANDALONE_PREVIEW
        ? Array.from(document.querySelectorAll(".clip[data-start]")).map((el) => ({{
            el,
            start: parseFloat(el.getAttribute("data-start") || "0"),
            end: parseFloat(el.getAttribute("data-start") || "0") + parseFloat(el.getAttribute("data-duration") || "9999")
          }}))
        : [];

      const tl = gsap.timeline({{ paused: true }});

      // 1. Stage Walk-In Hop Entrance for all cast members
      CAST.forEach((actor, idx) => {{
        const offX = actor.slot === "left" ? -180 : actor.slot === "right" ? 180 : 0;
        const offY = actor.slot === "center" ? 140 : 0;
        tl.fromTo(
          "#actor-wrap-" + actor.id,
          {{ x: offX, y: offY }},
          {{ x: 0, y: 0, duration: 0.52, ease: "back.out(1.4)" }},
          idx * 0.06
        );
      }});

      // 2. Per-turn Camera Focus, Speech Bubble Pop, Board Glow & Sparkles
      TURNS.forEach((turn) => {{
        const camX = turn.speakerSlot === "left" ? 26 : turn.speakerSlot === "right" ? -26 : 0;
        const camScale = turn.fx === "confetti" ? 1.015 : (turn.lang === "de" ? 1.05 : 1.03);
        tl.to(
          "#world-camera",
          {{ x: camX, scale: camScale, duration: 0.5, ease: "power2.out" }},
          turn.start
        );

        tl.fromTo(
          "#bubble-card-" + turn.index,
          {{ scale: 0.72, y: 18 }},
          {{ scale: 1, y: 0, duration: 0.28, ease: "back.out(1.8)" }},
          turn.start
        );

        if (turn.hasBoard) {{
          tl.fromTo(
            "#board-inner-" + turn.index,
            {{ scale: 0.9, y: -12 }},
            {{ scale: 1, y: 0, duration: 0.34, ease: "back.out(1.5)" }},
            turn.start
          );
        }}

        // Sparkle burst on German phrase or sparkle FX
        if (turn.lang === "de" || turn.fx === "sparkles") {{
          for (let s = 0; s < 8; s++) {{
            const angle = (s / 8) * Math.PI * 2;
            const dist = 190 + (s % 2) * 70;
            tl.fromTo(
              "#spark-" + s,
              {{ x: 0, y: 0, scale: 0.2, opacity: 1, rotation: 0 }},
              {{
                x: Math.cos(angle) * dist,
                y: Math.sin(angle) * (dist * 0.55),
                scale: 1.25,
                opacity: 0,
                rotation: 140,
                duration: 0.85,
                ease: "power2.out"
              }},
              turn.start + 0.08
            );
          }}
        }}
      }});

      // 3. Frame-accurate Acting, Pose Switching, Lip-Sync, Listener Nod & Deterministic Confetti
      const driver = {{ t: 0 }};
      tl.to(
        driver,
        {{
          t: TOTAL_DURATION,
          duration: TOTAL_DURATION,
          ease: "none",
          onUpdate: () => {{
            const now = driver.t;
            if (IS_STANDALONE_PREVIEW) {{
              for (let c = 0; c < TIMED_CLIPS.length; c++) {{
                const item = TIMED_CLIPS[c];
                item.el.style.visibility = now >= item.start && now < item.end ? "visible" : "hidden";
              }}
            }}

            // Ambient scenery motion (guarded so only active scenery nodes are updated)
            const c1 = document.getElementById("env-cloud-1");
            const c2 = document.getElementById("env-cloud-2");
            const s1 = document.getElementById("env-steam-1");
            const s2 = document.getElementById("env-steam-2");
            if (c1) gsap.set(c1, {{ x: Math.sin(now * 0.25) * 45 }});
            if (c2) gsap.set(c2, {{ x: -Math.cos(now * 0.2) * 38 }});
            if (s1) gsap.set(s1, {{ y: -((now * 18) % 24), opacity: 0.25 + 0.3 * Math.sin(now * 2.5) }});
            if (s2) gsap.set(s2, {{ y: -(((now + 0.6) * 18) % 24), opacity: 0.2 + 0.25 * Math.cos(now * 2.2) }});

            // Find active dialogue turn
            let active = TURNS[0];
            for (let i = 0; i < TURNS.length; i++) {{
              if (now >= TURNS[i].start) active = TURNS[i];
            }}
            drawBackdrop(
              document.getElementById("background-canvas"),
              document.getElementById(BACKGROUND_IMAGES[active.backgroundId]) || null
            );
            const localT = Math.max(0, now - active.start);
            const fIdx = Math.min(active.energy.length - 1, Math.max(0, Math.floor(localT * FPS)));
            const energy = active.energy[fIdx] || 0;

            CAST.forEach((actor, aIdx) => {{
              const isSpeaker = actor.id === active.speakerId;
              const desiredPose = active.actorPoses[actor.id] || (isSpeaker && active.emotion === "joy" ? "joy" : "normal");
              const poseKeys = Object.keys(actor.poses);
              const resolvedPose = actor.poses[desiredPose] ? desiredPose : poseKeys[0];

              poseKeys.forEach((pk) => {{
                gsap.set("#pose-" + actor.id + "-" + pk, {{ opacity: pk === resolvedPose ? 1 : 0 }});
              }});

              // Soulful Squash & Stretch for Speaker vs Reactive Breathing/Nod for Listener
              if (isSpeaker) {{
                const hop = -Math.abs(Math.sin(localT * 6.5)) * 10 * energy - energy * 12;
                const sqY = 1 + energy * 0.055;
                const sqX = 1 - energy * 0.024;
                const leanDir = actor.slot === "left" ? 1 : actor.slot === "right" ? -1 : 0;
                const tilt = leanDir * (2.2 + energy * 2.8) + Math.sin(localT * 5.0) * 1.8;

                gsap.set("#rig-" + actor.id, {{
                  y: hop,
                  scaleY: sqY,
                  scaleX: sqX,
                  rotation: tilt,
                  opacity: 1
                }});
                gsap.set("#shadow-" + actor.id, {{
                  scaleX: 1 - energy * 0.16,
                  opacity: 0.38 - energy * 0.1
                }});

                if (actor.showMouth) {{
                  const showM = resolvedPose === "normal" && energy > 0.09;
                  gsap.set("#mouth-" + actor.id, {{
                    opacity: showM ? 0.95 : 0,
                    scaleY: 0.35 + energy * 1.15,
                    scaleX: 0.85 + energy * 0.3
                  }});
                }}

                // Glowing speaking indicator orb above speaker
                gsap.set("#emote-" + actor.id, {{
                  opacity: 0.45 + energy * 0.55,
                  y: -6 - Math.sin(now * 6) * 5,
                  scale: 0.8 + energy * 0.5
                }});
              }} else {{
                // Reactive listener: gentle breathing + periodic supportive nod toward speaker
                const breath = Math.sin(now * 2.4 + aIdx * 1.7) * 4;
                const nodWave = Math.max(0, Math.sin(now * 3.2 + aIdx)) ** 6;
                const listenLean = actor.slot === "left" ? 1.5 : actor.slot === "right" ? -1.5 : 0;
                gsap.set("#rig-" + actor.id, {{
                  y: breath + nodWave * 6,
                  scaleY: 1 + Math.sin(now * 2.4 + aIdx) * 0.012,
                  scaleX: 1,
                  rotation: listenLean + nodWave * 2.2,
                  opacity: 0.94
                }});
                gsap.set("#shadow-" + actor.id, {{ scaleX: 1, opacity: 0.36 }});
                if (actor.showMouth) {{
                  gsap.set("#mouth-" + actor.id, {{ opacity: 0 }});
                }}
                gsap.set("#emote-" + actor.id, {{ opacity: 0 }});
              }}
            }});

            // Deterministic Celebration Confetti when active.fx === "confetti"
            const showConfetti = active.fx === "confetti" && localT <= 2.4;
            CONFETTI.forEach((p) => {{
              if (!showConfetti) {{
                gsap.set("#conf-" + p.id, {{ opacity: 0 }});
                return;
              }}
              const dt = localT;
              const px = p.x0 * WIDTH + p.vx * dt;
              const py = HEIGHT * 0.48 + p.vy * dt + 0.5 * 980 * dt * dt;
              const fade = Math.max(0, 1 - dt / 2.3);
              gsap.set("#conf-" + p.id, {{
                x: px,
                y: py,
                rotation: p.rot + dt * 260,
                opacity: fade
              }});
            }});
          }}
        }},
        0
      );

      if (!window.__timelines) window.__timelines = {{}};
      window.__timelines["{comp_id}"] = tl;
      if (IS_STANDALONE_PREVIEW) tl.time(0.05);
      }})();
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
