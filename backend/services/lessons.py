"""Bilingual Vietnamese-German lesson builder powered by HyperFrames + FFmpeg + VieNeu + Piper."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from backend.core.storage import ROOT, Storage, digest
from backend.providers.configuration import secret
from backend.services.backgrounds import resolve_backgrounds
from backend.services.renderer import Cancelled
from pipeline.composer import build_hyperframes_project
from pipeline.ffmpeg_post import post_process
from pipeline.sfx import (
    make_cheerful_bgm,
    make_chime_sfx,
    make_pop_sfx,
    make_tada_sfx,
    make_whoosh_sfx,
    mix_sfx_into_wav,
)
from pipeline.show_composer import build_interactive_show
from pipeline.subtitles import TimedLine, split_caption_chunks, write_ass, write_srt
from pipeline.tts import (
    DEFAULT_GERMAN_VOICE,
    DEFAULT_PIPER_GERMAN_VOICE,
    PIPER_MODELS_DIR,
    VIENEU_ROOT,
    concat_wavs,
    extract_energy_envelope,
    generate_silent_wav,
    measure_audio_duration,
    normalize_to_wav,
    synthesize_scene,
)
from pipeline.voices import DEFAULT_DE_PAUSE, DEFAULT_DE_RATE, GERMAN_ROLE_MODELS, resolve_actor_voice, spoken_text

THEMES: dict[str, tuple[str, str, str]] = {
    "ocean": ("#0f172a", "#1e3a8a", "#38bdf8"),
    "indigo": ("#1e1b4b", "#312e81", "#a5b4fc"),
    "emerald": ("#064e3b", "#0f766e", "#6ee7b7"),
    "amber": ("#451a03", "#7c2d12", "#fcd34d"),
}

MASCOT_PACK_DIR = ROOT / "mascot"


def resolve_mascot_pack_file(filename: str) -> Path:
    clean = Path(filename).name
    if not clean or clean != filename or ".." in filename:
        raise ValueError("Tên file mascot không hợp lệ")
    if not MASCOT_PACK_DIR.exists():
        raise FileNotFoundError("Thư mục mascot chưa tồn tại")
    target = (MASCOT_PACK_DIR / clean).resolve()
    if not target.is_relative_to(MASCOT_PACK_DIR.resolve()) or not target.is_file():
        raise FileNotFoundError(f"Không tìm thấy nhân vật '{clean}' trong thư mục mascot")
    if target.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        raise ValueError("Chỉ hỗ trợ file ảnh PNG, JPG, WebP")
    return target


def _classify_mascot(stem: str) -> tuple[str, str, int]:
    low = stem.lower()
    if low.startswith("euno_ger"):
        return ("Tiếng Đức", stem.replace("EUNO_Ger_", "EUNO Tiếng Đức #"), 0)
    if low.startswith("euno_female_teacher"):
        suffix = stem.replace("EUNO_Female_teacher", "").strip("_ ")
        return ("Cô giáo", f"Cô giáo EUNO {suffix}".strip(), 1)
    if low.startswith("euno_male_teacher"):
        suffix = stem.replace("EUNO_Male_teacher", "").strip("_ ")
        return ("Thầy giáo", f"Thầy giáo EUNO {suffix}".strip(), 2)
    if low.startswith("euno_study"):
        return ("Học bài", stem.replace("EUNO_Study_", "EUNO Học bài #"), 3)
    if low.startswith("euno_happy"):
        return ("Vui vẻ", stem.replace("EUNO_Happy_", "EUNO Vui vẻ #"), 4)
    if low.startswith("euno_ok"):
        return ("Khen / OK", stem.replace("EUNO_OK_", "EUNO Đồng ý #"), 5)
    if low.startswith("euno_neutral"):
        return ("Tự nhiên", stem.replace("EUNO_Neutral_", "EUNO Tự nhiên #"), 6)
    if low.startswith("euno_sad"):
        return ("Lưu ý / Buồn", stem.replace("EUNO_Sad_", "EUNO Nhắc lỗi #"), 7)
    if low.startswith(("euno_tet", "euno_xmas", "euno_all3")):
        return ("Lễ hội & Nhóm", stem.replace("EUNO_", "EUNO ").replace("_", " "), 8)
    return ("Khác", stem, 9)


def list_mascot_pack() -> list[dict]:
    if not MASCOT_PACK_DIR.exists():
        return []
    items = []
    for p in MASCOT_PACK_DIR.iterdir():
        if not p.is_file() or p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
            continue
        if " copy" in p.stem.lower() or not p.stem.upper().startswith("EUNO_"):
            continue
        category, label, rank = _classify_mascot(p.stem)
        items.append({"filename": p.name, "label": label, "category": category, "_rank": rank})
    items.sort(key=lambda x: (x["_rank"], x["filename"].lower()))
    for item in items:
        item.pop("_rank", None)
    return items


VIENEU_CURATED_VOICES = [
    {"id": "Trúc Ly", "label": "Trúc Ly — Nữ · Bắc · Tự nhiên dịu dàng"},
    {"id": "Ngọc Huyền", "label": "Ngọc Huyền — Nữ · Bắc · Ấm áp"},
    {"id": "Thùy Dung", "label": "Thùy Dung — Nữ · Nam · Rõ ràng"},
    {"id": "Ngọc Trân", "label": "Ngọc Trân — Nữ · Trung · Nhẹ nhàng"},
    {"id": "Hải Đăng", "label": "Hải Đăng — Nam · Bắc · Trẻ trung"},
    {"id": "Thiện Minh", "label": "Thiện Minh — Nam · Bắc · Kể chuyện"},
    {"id": "Thái Sơn", "label": "Thái Sơn — Nam · Nam · Thân thiện"},
    {"id": "Quang Sơn", "label": "Quang Sơn — Nam · Trung · Điềm đạm"},
    {"id": "Adam bựa", "label": "Adam bựa — Vui nhộn · Hài hước (hợp Mascot)"},
]


def tts_readiness() -> dict:
    vieneu_py = VIENEU_ROOT / ".venv" / "Scripts" / "python.exe"
    piper_dir = PIPER_MODELS_DIR
    piper_voices = []
    for model in piper_dir.glob("*.onnx"):
        try:
            config = json.loads(Path(f"{model}.json").read_text(encoding="utf-8"))
            language = config.get("language", {}).get("code", "").lower()
            espeak = config.get("espeak", {}).get("voice", "").lower()
            if language.split("_")[0] == "de" or (not language and espeak.split("-")[0] == "de"):
                piper_voices.append(model.stem)
        except (OSError, ValueError, AttributeError):
            continue
    piper_voices.sort()
    return {
        "vieneuReady": vieneu_py.exists(),
        "piperReady": DEFAULT_PIPER_GERMAN_VOICE in piper_voices or len(piper_voices) > 0,
        "piperVoices": piper_voices,
        "defaultPiperVoice": DEFAULT_PIPER_GERMAN_VOICE if DEFAULT_PIPER_GERMAN_VOICE in piper_voices else (piper_voices[0] if piper_voices else DEFAULT_PIPER_GERMAN_VOICE),
        "rolePiperVoices": {role: voice for role, voice in GERMAN_ROLE_MODELS.items() if voice in piper_voices},
        "vieneuVoices": VIENEU_CURATED_VOICES,
    }


def _write_vtt(lines: list[TimedLine], out_path: Path) -> Path:
    def stamp(sec: float) -> str:
        ms = max(0, round(sec * 1000))
        hrs, ms = divmod(ms, 3_600_000)
        mins, ms = divmod(ms, 60_000)
        secs, ms = divmod(ms, 1000)
        return f"{hrs:02d}:{mins:02d}:{secs:02d}.{ms:03d}"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    blocks = ["WEBVTT\n"]
    for item in lines:
        blocks.append(f"{stamp(item.start)} --> {stamp(item.end)}\n{item.text}\n")
    out_path.write_text("\n".join(blocks), encoding="utf-8")
    return out_path


def _batch_vieneu(items: list[tuple[str, Path]], voices: list[str] | None = None) -> None:
    """Synthesize multiple Vietnamese strings (with per-line preset voice) in one VieNeu load."""
    if not items:
        return
    vieneu_python = VIENEU_ROOT / ".venv" / "Scripts" / "python.exe"
    voice_list = voices or ["default"] * len(items)
    if not vieneu_python.exists():
        for (text, dst), vname in zip(items, voice_list):
            synthesize_scene(text=text, provider="vieneu", voice=vname, rate=1.0, out_wav=dst)
        return

    batch_payload = [
        {"text": text, "voice": vname, "raw": str(dst.with_suffix(".raw.wav"))}
        for (text, dst), vname in zip(items, voice_list)
    ]
    payload_file = items[0][1].parent / "vieneu_batch.json"
    payload_file.write_text(json.dumps(batch_payload, ensure_ascii=False), encoding="utf-8")
    runner = "\n".join(
        [
            "import json, sys",
            "from pathlib import Path",
            "sys.path.insert(0, sys.argv[2])",
            "from vieneu import Vieneu",
            "jobs = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))",
            "tts = Vieneu()",
            "cache = {}",
            "for j in jobs:",
            "    vn = j.get('voice')",
            "    preset = None if not vn or vn == 'default' else cache.setdefault(vn, tts.get_preset_voice(vn))",
            "    tts.save(tts.infer(text=j['text'], voice=preset), j['raw'])",
        ]
    )
    env = os.environ.copy()
    env.setdefault("HF_HUB_OFFLINE", "1")
    try:
        proc = subprocess.run(
            [str(vieneu_python), "-c", runner, str(payload_file), str(VIENEU_ROOT / "src")],
            cwd=str(VIENEU_ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"VieNeu-TTS lỗi tạo giọng: {proc.stderr.strip()[:300]}")
        for _, dst in items:
            raw = dst.with_suffix(".raw.wav")
            try:
                normalize_to_wav(raw, dst)
            finally:
                raw.unlink(missing_ok=True)
    finally:
        payload_file.unlink(missing_ok=True)


def _run_npx(args: list[str], cwd: Path) -> None:
    npx = shutil.which("npx") or "npx"
    proc = subprocess.run([npx, *args], cwd=str(cwd), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        combined = f"{proc.stdout}\n{proc.stderr}".strip()
        raise RuntimeError(f"HyperFrames `{args[1]}` thất bại: {combined[-450:]}")


def execute_lesson_job(
    storage: Storage,
    job_id: str,
    lesson: dict,
    character: dict,
    on_progress,
    cancelled,
) -> dict:
    """Build a complete bilingual lesson video and return output metadata."""
    width = int(lesson["width"])
    height = int(lesson["height"])
    fps = int(lesson["fps"])
    vi_provider = lesson["viProvider"]
    de_provider = lesson["deProvider"]
    de_voice = lesson["deVoice"] or DEFAULT_PIPER_GERMAN_VOICE

    # Resolve mascot primary image from mascot pack or character layers
    if lesson.get("mascotFile"):
        mascot_path = resolve_mascot_pack_file(lesson["mascotFile"])
    else:
        head_layer = next((l for l in character["layers"] if l["role"] == "head"), character["layers"][0])
        mascot_asset = storage.get("assets", head_layer["assetId"])
        mascot_path = storage.path(mascot_asset["path"])
    if not mascot_path.exists():
        raise FileNotFoundError("Không tìm thấy file ảnh nhân vật mascot.")

    bgm_path: Path | None = None
    if lesson.get("bgmAssetId"):
        bgm_asset = storage.get("assets", lesson["bgmAssetId"])
        bgm_path = storage.path(bgm_asset["path"])

    work_dir = storage.path(f"temp/lesson_{job_id}")
    hf_dir = work_dir / "hyperframes_project"
    audio_tmp = work_dir / "audio"
    audio_tmp.mkdir(parents=True, exist_ok=True)
    cache_dir = storage.path("cache/audio")
    cache_dir.mkdir(parents=True, exist_ok=True)

    # Set OPENAI_API_KEY temporarily inside child calls if stored in keyring
    if "openai" in (vi_provider, de_provider) and not os.environ.get("OPENAI_API_KEY"):
        stored_key = secret("openai")
        if stored_key:
            os.environ["OPENAI_API_KEY"] = stored_key

    cards = lesson["cards"]
    card_plans: list[list[dict]] = []
    uncached_vieneu: dict[str, tuple[str, Path]] = {}

    for c_idx, card in enumerate(cards):
        segs: list[dict] = []
        if card.get("viIntro", "").strip():
            segs.append({"lang": "vi", "text": card["viIntro"].strip(), "rate": 1.0, "pause": 0.28})
        segs.append({"lang": "de", "text": card["deText"].strip(), "rate": float(card.get("deRate", DEFAULT_DE_RATE)), "pause": DEFAULT_DE_PAUSE})
        if card.get("repeatSlow"):
            slow_rate = round(max(0.5, float(card.get("deRate", DEFAULT_DE_RATE)) - 0.15), 2)
            segs.append({"lang": "de", "text": card["deText"].strip(), "rate": slow_rate, "pause": DEFAULT_DE_PAUSE})
        if card.get("viOutro", "").strip():
            segs.append({"lang": "vi", "text": card["viOutro"].strip(), "rate": 1.0, "pause": 0.22})

        for seg in segs:
            prov = vi_provider if seg["lang"] == "vi" else de_provider
            voice = (
                ("vi-VN-HoaiMyNeural" if prov == "edge" else "coral" if prov == "openai" else "default")
                if seg["lang"] == "vi"
                else (de_voice if prov == "piper" else DEFAULT_GERMAN_VOICE if prov == "edge" else "coral")
            )
            seg["provider"] = prov
            seg["voice"] = voice
            key = digest({"lang": seg["lang"], "prov": prov, "voice": voice, "rate": seg["rate"], "text": seg["text"], "v": 1})
            cached_wav = cache_dir / f"lesson_{key}.wav"
            seg["cachedWav"] = cached_wav
            if prov == "vieneu" and not cached_wav.exists() and seg["text"]:
                uncached_vieneu[str(cached_wav)] = (seg["text"], cached_wav)
        card_plans.append(segs)

    try:
        if cancelled():
            raise Cancelled()

        if uncached_vieneu:
            on_progress(0.08, f"Đang tạo {len(uncached_vieneu)} câu giọng Tiếng Việt (VieNeu-TTS)...")
            _batch_vieneu(list(uncached_vieneu.values()))

        prepared_scenes: list[dict] = []
        scene_wavs: list[Path] = []
        subtitle_lines: list[TimedLine] = []
        cursor = 0.0
        max_sub_chars = 38 if width <= height else 62

        for c_idx, (card, segs) in enumerate(zip(cards, card_plans)):
            if cancelled():
                raise Cancelled()
            on_progress(
                0.15 + 0.35 * (c_idx / max(1, len(cards))),
                f"Đang xử lý âm thanh bài {c_idx + 1}/{len(cards)}...",
            )
            seg_wavs: list[Path] = []
            seg_cursor = cursor
            for s_idx, seg in enumerate(segs):
                cached_wav: Path = seg["cachedWav"]
                if not cached_wav.exists():
                    synthesize_scene(
                        text=seg["text"],
                        provider=seg["provider"],
                        voice=seg["voice"],
                        rate=seg["rate"],
                        out_wav=cached_wav,
                        fallback_duration=1.6,
                    )
                seg_dur = measure_audio_duration(cached_wav)
                seg_wavs.append(cached_wav)
                if seg["text"]:
                    subtitle_lines.extend(
                        split_caption_chunks(seg["text"], seg_cursor, seg_dur, max_chars=max_sub_chars)
                    )
                seg_cursor += seg_dur

                pause_after = float(seg["pause"]) if s_idx < len(segs) - 1 or seg["lang"] == "de" else 0.18
                if pause_after > 0:
                    pause_wav = audio_tmp / f"card_{c_idx:02d}_pause_{s_idx:02d}.wav"
                    generate_silent_wav(pause_wav, pause_after)
                    seg_wavs.append(pause_wav)
                    seg_cursor += measure_audio_duration(pause_wav)

            card_wav = audio_tmp / f"scene_{c_idx:02d}.wav"
            concat_wavs(seg_wavs, card_wav)
            card_dur = measure_audio_duration(card_wav)
            energy = extract_energy_envelope(card_wav, fps=fps)
            scene_wavs.append(card_wav)

            bg_from, bg_to, accent = THEMES.get(card.get("theme", "ocean"), THEMES["ocean"])
            card_mascot_path = (
                resolve_mascot_pack_file(card["mascotFile"])
                if card.get("mascotFile")
                else mascot_path
            )
            prepared_scenes.append(
                {
                    "id": card["id"],
                    "badge": card.get("badge") or f"BÀI {c_idx + 1}",
                    "title": card.get("title") or "Học tiếng Đức",
                    "deText": card["deText"],
                    "viMeaning": card["viMeaning"],
                    "note": card.get("note", ""),
                    "action": card.get("action", "wave"),
                    "bgFrom": bg_from,
                    "bgTo": bg_to,
                    "accent": accent,
                    "mascotPath": str(card_mascot_path),
                    "wavPath": str(card_wav),
                    "duration": card_dur,
                    "energy": energy,
                    "dialogue": f"{card['deText']} — {card['viMeaning']}",
                    "captions": [],
                }
            )
            cursor += card_dur

        if cancelled():
            raise Cancelled()

        out_dir = storage.path(f"renders/{job_id}")
        out_dir.mkdir(parents=True, exist_ok=True)
        voiceover_wav = out_dir / "audio.wav"
        concat_wavs(scene_wavs, voiceover_wav)

        srt_path = write_srt(subtitle_lines, out_dir / "captions.srt")
        vtt_path = _write_vtt(subtitle_lines, out_dir / "captions.vtt")
        ass_path = write_ass(subtitle_lines, out_dir / "captions.ass", width=width, height=height)

        on_progress(0.55, "Đang tạo bố cục chuyển động HyperFrames...")
        build_hyperframes_project(
            project_dir=hf_dir,
            mascot_image=mascot_path,
            scenes=prepared_scenes,
            width=width,
            height=height,
            fps=fps,
            title=lesson["title"],
        )
        _run_npx(["hyperframes", "check"], cwd=hf_dir)

        if cancelled():
            raise Cancelled()

        raw_mp4 = work_dir / "raw.mp4"
        on_progress(0.68, "Đang dựng hình video Mascot (HyperFrames)...")
        _run_npx(["hyperframes", "render", "--output", str(raw_mp4)], cwd=hf_dir)

        if cancelled():
            raise Cancelled()

        final_mp4 = out_dir / "video.mp4"
        on_progress(0.88, "Đang hậu kỳ âm thanh & ghép phụ đề (FFmpeg)...")
        metadata = post_process(
            video_path=raw_mp4,
            voice_wav=voiceover_wav,
            out_mp4=final_mp4,
            bgm_path=bgm_path,
            bgm_volume=float(lesson.get("bgmVolume", 0.2)),
            subs_ass=ass_path if lesson.get("burnSubtitles", True) else None,
            subs_srt=srt_path,
        )

        return {
            "video": final_mp4.relative_to(storage.root).as_posix(),
            "audio": voiceover_wav.relative_to(storage.root).as_posix(),
            "srt": srt_path.relative_to(storage.root).as_posix(),
            "vtt": vtt_path.relative_to(storage.root).as_posix(),
            "ass": ass_path.relative_to(storage.root).as_posix(),
            "scenes": [],
            "metadata": metadata,
        }
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def _resolve_actor_spec(actor: dict) -> dict:
    preset = actor.get("rolePreset", "female_teacher")
    slot = actor.get("slot", "left")

    def pack_or_fallback(fname: str) -> str:
        p = MASCOT_PACK_DIR / fname
        if p.exists():
            return str(p.resolve())
        items = list_mascot_pack()
        if items:
            return str(resolve_mascot_pack_file(items[0]["filename"]))
        raise FileNotFoundError(f"Không tìm thấy ảnh nhân vật '{fname}' trong thư mục mascot/")

    if preset == "female_teacher":
        # EUNO_Female_teacher naturally faces LEFT, so flip if placed on left slot
        return {
            "id": actor["id"],
            "name": actor["name"],
            "slot": slot,
            "flipX": slot == "left",
            "mouthX": 0.49 if slot == "left" else 0.51,
            "mouthY": 0.38,
            "showMouth": True,
            "poses": {
                "normal": pack_or_fallback("EUNO_Female_teacher.png"),
                "joy": pack_or_fallback("EUNO_Female_teacher_Joy.png"),
            },
        }
    if preset == "male_student":
        # EUNO_Male_teacher naturally faces RIGHT, so flip if placed on right slot
        return {
            "id": actor["id"],
            "name": actor["name"],
            "slot": slot,
            "flipX": slot == "right",
            "mouthX": 0.47 if slot == "right" else 0.53,
            "mouthY": 0.40,
            "showMouth": True,
            "poses": {
                "normal": pack_or_fallback("EUNO_Male_teacher.png"),
                "joy": pack_or_fallback("EUNO_Male_teacher_Joy.png"),
            },
        }
    if preset == "euno_bot":
        return {
            "id": actor["id"],
            "name": actor["name"],
            "slot": slot,
            "flipX": False,
            "showMouth": False,
            "poses": {
                "normal": pack_or_fallback("EUNO_Ger_1.png"),
                "joy": pack_or_fallback("EUNO_Happy_1.png"),
                "study": pack_or_fallback("EUNO_Study_2.png"),
                "ok": pack_or_fallback("EUNO_OK_1.png"),
                "sad": pack_or_fallback("EUNO_Sad_1.png"),
            },
        }

    custom_file = actor.get("mascotFile") or "EUNO_Ger_1.png"
    custom_path = str(resolve_mascot_pack_file(custom_file))
    return {
        "id": actor["id"],
        "name": actor["name"],
        "slot": slot,
        "flipX": False,
        "showMouth": False,
        "poses": {"normal": custom_path, "joy": custom_path},
    }


def _plan_show_audio(show: dict, cache_dir: Path) -> tuple[list[dict], list[tuple[str, Path, str]]]:
    cast_by_id = {actor["id"]: actor for actor in show["cast"]}
    plans, uncached = [], {}
    for turn in show["turns"]:
        lang = turn["lang"]
        provider = show["viProvider"] if lang == "vi" else show["deProvider"]
        voice = resolve_actor_voice(cast_by_id[turn["speakerId"]], lang, provider, show.get("deVoice") or DEFAULT_PIPER_GERMAN_VOICE)
        rate = float(turn.get("rate", 1.0 if lang == "vi" else DEFAULT_DE_RATE))
        text = turn["text"].strip()
        speech_text = spoken_text(text, lang)
        key = digest({"lang": lang, "prov": provider, "voice": voice, "rate": rate, "text": speech_text, "v": 2})
        cached = cache_dir / f"show_{key}.wav"
        pause = turn.get("pauseAfter", DEFAULT_DE_PAUSE if lang == "de" else 0.26)
        plans.append({**turn, "text": text, "speechText": speech_text, "provider": provider, "voice": voice, "rate": rate, "pauseAfter": pause, "cachedWav": cached})
        if provider == "vieneu" and not cached.exists() and text:
            uncached[str(cached)] = (speech_text, cached, voice)
    return plans, list(uncached.values())


def execute_show_job(
    storage: Storage,
    job_id: str,
    show: dict,
    on_progress,
    cancelled,
) -> dict:
    """Build a multi-character interactive 2.5D show with distinct voices, scenery, FX & SFX."""
    width = int(show["width"])
    height = int(show["height"])
    fps = int(show["fps"])
    vi_provider = show["viProvider"]
    de_provider = show["deProvider"]

    work_dir = storage.path(f"temp/show_{job_id}")
    hf_dir = work_dir / "hyperframes_project"
    audio_tmp = work_dir / "audio"
    audio_tmp.mkdir(parents=True, exist_ok=True)
    cache_dir = storage.path("cache/audio")
    sfx_dir = storage.path("cache/sfx")
    cache_dir.mkdir(parents=True, exist_ok=True)
    sfx_dir.mkdir(parents=True, exist_ok=True)

    if "openai" in (vi_provider, de_provider) and not os.environ.get("OPENAI_API_KEY"):
        stored_key = secret("openai")
        if stored_key:
            os.environ["OPENAI_API_KEY"] = stored_key

    cast_by_id = {a["id"]: a for a in show["cast"]}
    resolved_cast = [_resolve_actor_spec(a) for a in show["cast"]]
    resolved_backgrounds = resolve_backgrounds(storage, show)

    turn_plans, uncached_vieneu = _plan_show_audio(show, cache_dir)

    try:
        if cancelled():
            raise Cancelled()

        if uncached_vieneu:
            on_progress(0.08, f"Đang thu giọng diễn viên Tiếng Việt ({len(uncached_vieneu)} câu thoại)...")
            _batch_vieneu([(v[0], v[1]) for v in uncached_vieneu], [v[2] for v in uncached_vieneu])

        pop_wav = make_pop_sfx(sfx_dir / "pop_v1.wav")
        chime_wav = make_chime_sfx(sfx_dir / "chime_v1.wav")
        whoosh_wav = make_whoosh_sfx(sfx_dir / "whoosh_v1.wav")
        tada_wav = make_tada_sfx(sfx_dir / "tada_v1.wav")

        prepared_turns: list[dict] = []
        full_wav_parts: list[Path] = []
        subtitle_lines: list[TimedLine] = []
        sfx_events: list[dict] = []
        if show.get("enableSfx", True):
            sfx_events.append({"start": 0.04, "path": str(whoosh_wav), "volume": 0.48})

        cursor = 0.0
        max_sub_chars = 42 if width <= height else 66
        active_board_de = ""
        active_board_vi = ""
        active_board_note = ""
        active_background_id = resolved_backgrounds[0]["id"] if resolved_backgrounds else None

        for idx, plan in enumerate(turn_plans):
            if cancelled():
                raise Cancelled()
            on_progress(
                0.15 + 0.35 * (idx / max(1, len(turn_plans))),
                f"Đang lồng tiếng lượt thoại {idx + 1}/{len(turn_plans)}...",
            )
            cached_wav: Path = plan["cachedWav"]
            if not cached_wav.exists():
                synthesize_scene(
                    text=plan["speechText"],
                    provider=plan["provider"],
                    voice=plan["voice"],
                    rate=plan["rate"],
                    out_wav=cached_wav,
                    fallback_duration=1.6,
                )
            speech_dur = measure_audio_duration(cached_wav)
            pause_after = float(plan.get("pauseAfter", 0.26))
            if pause_after > 0:
                pause_wav = audio_tmp / f"turn_{idx:03d}_pause.wav"
                generate_silent_wav(pause_wav, pause_after)
                turn_wav = audio_tmp / f"turn_{idx:03d}_full.wav"
                concat_wavs([cached_wav, pause_wav], turn_wav)
            else:
                turn_wav = cached_wav

            turn_dur = measure_audio_duration(turn_wav)
            energy = extract_energy_envelope(turn_wav, fps=fps)
            full_wav_parts.append(turn_wav)

            next_background_id = plan.get("backgroundId") or active_background_id
            if next_background_id != active_background_id:
                active_board_de = active_board_vi = active_board_note = ""
            active_background_id = next_background_id
            # Update persistent chalkboard phrase when specified
            new_board = False
            if plan.get("boardDe", "").strip():
                if plan["boardDe"].strip() != active_board_de:
                    new_board = True
                active_board_de = plan["boardDe"].strip()
                active_board_vi = plan.get("boardVi", "").strip()
                active_board_note = plan.get("boardNote", "").strip()

            # Build per-actor reactive poses for this turn
            actor_poses: dict[str, str] = {}
            is_celebration = plan.get("fx") == "confetti" or plan.get("emotion") == "joy"
            for a in show["cast"]:
                aid = a["id"]
                if is_celebration:
                    actor_poses[aid] = "ok" if a["rolePreset"] == "euno_bot" and aid != plan["speakerId"] else "joy"
                elif aid == plan["speakerId"]:
                    actor_poses[aid] = plan.get("emotion", "normal")
                elif a["rolePreset"] == "euno_bot" and plan["lang"] == "de":
                    actor_poses[aid] = "study"
                else:
                    actor_poses[aid] = "normal"

            if show.get("enableSfx", True):
                sfx_events.append({"start": cursor + 0.02, "path": str(pop_wav), "volume": 0.42})
                if new_board or plan.get("fx") == "sparkles":
                    sfx_events.append({"start": cursor + 0.08, "path": str(chime_wav), "volume": 0.50})
                if plan.get("fx") == "confetti":
                    sfx_events.append({"start": cursor + 0.12, "path": str(tada_wav), "volume": 0.55})

            speaker_name = cast_by_id[plan["speakerId"]]["name"]
            labelled_text = f"{speaker_name}: {plan['text']}"
            subtitle_lines.extend(split_caption_chunks(labelled_text, cursor, speech_dur, max_chars=max_sub_chars))

            prepared_turns.append(
                {
                    "id": plan["id"],
                    "speakerId": plan["speakerId"],
                    "lang": plan["lang"],
                    "text": plan["text"],
                    "emotion": plan.get("emotion", "normal"),
                    "fx": plan.get("fx", "none"),
                    "boardDe": active_board_de,
                    "boardVi": active_board_vi,
                    "boardNote": active_board_note,
                    "actorPoses": actor_poses,
                    "wavPath": str(turn_wav),
                    "start": cursor,
                    "duration": turn_dur,
                    "energy": energy,
                    "backgroundId": active_background_id,
                }
            )
            cursor += turn_dur

        if cancelled():
            raise Cancelled()

        out_dir = storage.path(f"renders/{job_id}")
        out_dir.mkdir(parents=True, exist_ok=True)
        raw_voice_wav = work_dir / "voice_only.wav"
        concat_wavs(full_wav_parts, raw_voice_wav)
        voice_plus_sfx_wav = out_dir / "audio.wav"
        if show.get("enableSfx", True) and sfx_events:
            mix_sfx_into_wav(raw_voice_wav, sfx_events, voice_plus_sfx_wav)
        else:
            shutil.copy2(raw_voice_wav, voice_plus_sfx_wav)

        bgm_path: Path | None = None
        if show.get("bgmAssetId"):
            bgm_asset = storage.get("assets", show["bgmAssetId"])
            bgm_path = storage.path(bgm_asset["path"])
        elif show.get("autoBgm", True):
            bgm_path = make_cheerful_bgm(sfx_dir / "cheerful_loop_24s.wav", duration=24.0)

        srt_path = write_srt(subtitle_lines, out_dir / "captions.srt")
        vtt_path = _write_vtt(subtitle_lines, out_dir / "captions.vtt")
        ass_path = write_ass(subtitle_lines, out_dir / "captions.ass", width=width, height=height)

        on_progress(0.54, "Đang dàn dựng sân khấu, bối cảnh & chuyển động nhân vật...")
        build_interactive_show(
            project_dir=hf_dir,
            cast=resolved_cast,
            turns=prepared_turns,
            sfx_events=sfx_events if show.get("enableSfx", True) else [],
            setting=show.get("setting", "classroom"),
            width=width,
            height=height,
            fps=fps,
            title=show["title"],
            backgrounds=resolved_backgrounds,
        )
        _run_npx(["hyperframes", "check"], cwd=hf_dir)

        if cancelled():
            raise Cancelled()

        raw_mp4 = work_dir / "raw.mp4"
        on_progress(0.68, "Đang quay phim hoạt hình đa nhân vật (HyperFrames)...")
        _run_npx(["hyperframes", "render", "--output", str(raw_mp4)], cwd=hf_dir)

        if cancelled():
            raise Cancelled()

        final_mp4 = out_dir / "video.mp4"
        on_progress(0.88, "Đang trộn hiệu ứng âm thanh, nhạc nền & phụ đề (FFmpeg)...")
        metadata = post_process(
            video_path=raw_mp4,
            voice_wav=voice_plus_sfx_wav,
            out_mp4=final_mp4,
            bgm_path=bgm_path,
            bgm_volume=float(show.get("bgmVolume", 0.18)),
            subs_ass=ass_path if show.get("burnSubtitles", True) else None,
            subs_srt=srt_path,
        )

        return {
            "video": final_mp4.relative_to(storage.root).as_posix(),
            "audio": voice_plus_sfx_wav.relative_to(storage.root).as_posix(),
            "srt": srt_path.relative_to(storage.root).as_posix(),
            "vtt": vtt_path.relative_to(storage.root).as_posix(),
            "ass": ass_path.relative_to(storage.root).as_posix(),
            "scenes": [],
            "metadata": metadata,
        }
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def prepare_show_preview(storage: Storage, show: dict) -> dict:
    """Synthesize/reuse cached voice + SFX + stage HTML for instant live preview before MP4 render."""
    from backend.core.models import new_id

    preview_id = new_id()
    width = int(show["width"])
    height = int(show["height"])
    fps = int(show["fps"])
    vi_provider = show["viProvider"]
    de_provider = show["deProvider"]

    previews_root = storage.path("previews")
    previews_root.mkdir(parents=True, exist_ok=True)
    # Keep at most 8 recent previews so disk stays clean
    existing_dirs = sorted(
        (d for d in previews_root.iterdir() if d.is_dir()),
        key=lambda d: d.stat().st_mtime,
        reverse=True,
    )
    for old_dir in existing_dirs[7:]:
        shutil.rmtree(old_dir, ignore_errors=True)

    preview_dir = previews_root / preview_id
    hf_dir = preview_dir / "hyperframes_project"
    audio_tmp = preview_dir / "tmp_turns"
    audio_tmp.mkdir(parents=True, exist_ok=True)
    cache_dir = storage.path("cache/audio")
    sfx_dir = storage.path("cache/sfx")
    cache_dir.mkdir(parents=True, exist_ok=True)
    sfx_dir.mkdir(parents=True, exist_ok=True)

    if "openai" in (vi_provider, de_provider) and not os.environ.get("OPENAI_API_KEY"):
        stored_key = secret("openai")
        if stored_key:
            os.environ["OPENAI_API_KEY"] = stored_key

    cast_by_id = {a["id"]: a for a in show["cast"]}
    resolved_cast = [_resolve_actor_spec(a) for a in show["cast"]]
    resolved_backgrounds = resolve_backgrounds(storage, show)

    turn_plans, uncached_vieneu = _plan_show_audio(show, cache_dir)

    try:
        if uncached_vieneu:
            _batch_vieneu([(v[0], v[1]) for v in uncached_vieneu], [v[2] for v in uncached_vieneu])

        pop_wav = make_pop_sfx(sfx_dir / "pop_v1.wav")
        chime_wav = make_chime_sfx(sfx_dir / "chime_v1.wav")
        whoosh_wav = make_whoosh_sfx(sfx_dir / "whoosh_v1.wav")
        tada_wav = make_tada_sfx(sfx_dir / "tada_v1.wav")

        prepared_turns: list[dict] = []
        full_wav_parts: list[Path] = []
        subtitle_lines: list[TimedLine] = []
        sfx_events: list[dict] = []
        if show.get("enableSfx", True):
            sfx_events.append({"start": 0.04, "path": str(whoosh_wav), "volume": 0.48})

        cursor = 0.0
        max_sub_chars = 42 if width <= height else 66
        active_board_de = ""
        active_board_vi = ""
        active_board_note = ""
        active_background_id = resolved_backgrounds[0]["id"] if resolved_backgrounds else None

        for idx, plan in enumerate(turn_plans):
            cached_wav: Path = plan["cachedWav"]
            if not cached_wav.exists():
                synthesize_scene(
                    text=plan["speechText"],
                    provider=plan["provider"],
                    voice=plan["voice"],
                    rate=plan["rate"],
                    out_wav=cached_wav,
                    fallback_duration=1.6,
                )
            speech_dur = measure_audio_duration(cached_wav)
            pause_after = float(plan.get("pauseAfter", 0.26))
            if pause_after > 0:
                pause_wav = audio_tmp / f"turn_{idx:03d}_pause.wav"
                generate_silent_wav(pause_wav, pause_after)
                turn_wav = audio_tmp / f"turn_{idx:03d}_full.wav"
                concat_wavs([cached_wav, pause_wav], turn_wav)
            else:
                turn_wav = cached_wav

            turn_dur = measure_audio_duration(turn_wav)
            energy = extract_energy_envelope(turn_wav, fps=fps)
            full_wav_parts.append(turn_wav)

            next_background_id = plan.get("backgroundId") or active_background_id
            if next_background_id != active_background_id:
                active_board_de = active_board_vi = active_board_note = ""
            active_background_id = next_background_id
            new_board = False
            if plan.get("boardDe", "").strip():
                if plan["boardDe"].strip() != active_board_de:
                    new_board = True
                active_board_de = plan["boardDe"].strip()
                active_board_vi = plan.get("boardVi", "").strip()
                active_board_note = plan.get("boardNote", "").strip()

            actor_poses: dict[str, str] = {}
            is_celebration = plan.get("fx") == "confetti" or plan.get("emotion") == "joy"
            for a in show["cast"]:
                aid = a["id"]
                if is_celebration:
                    actor_poses[aid] = "ok" if a["rolePreset"] == "euno_bot" and aid != plan["speakerId"] else "joy"
                elif aid == plan["speakerId"]:
                    actor_poses[aid] = plan.get("emotion", "normal")
                elif a["rolePreset"] == "euno_bot" and plan["lang"] == "de":
                    actor_poses[aid] = "study"
                else:
                    actor_poses[aid] = "normal"

            if show.get("enableSfx", True):
                sfx_events.append({"start": cursor + 0.02, "path": str(pop_wav), "volume": 0.42})
                if new_board or plan.get("fx") == "sparkles":
                    sfx_events.append({"start": cursor + 0.08, "path": str(chime_wav), "volume": 0.50})
                if plan.get("fx") == "confetti":
                    sfx_events.append({"start": cursor + 0.12, "path": str(tada_wav), "volume": 0.55})

            speaker_name = cast_by_id[plan["speakerId"]]["name"]
            labelled_text = f"{speaker_name}: {plan['text']}"
            subtitle_lines.extend(split_caption_chunks(labelled_text, cursor, speech_dur, max_chars=max_sub_chars))

            prepared_turns.append(
                {
                    "id": plan["id"],
                    "speakerId": plan["speakerId"],
                    "lang": plan["lang"],
                    "text": plan["text"],
                    "emotion": plan.get("emotion", "normal"),
                    "fx": plan.get("fx", "none"),
                    "boardDe": active_board_de,
                    "boardVi": active_board_vi,
                    "boardNote": active_board_note,
                    "actorPoses": actor_poses,
                    "wavPath": str(turn_wav),
                    "start": cursor,
                    "duration": turn_dur,
                    "energy": energy,
                    "backgroundId": active_background_id,
                }
            )
            cursor += turn_dur

        raw_voice_wav = audio_tmp / "voice_only.wav"
        concat_wavs(full_wav_parts, raw_voice_wav)
        voice_plus_sfx_wav = preview_dir / "voice_plus_sfx.wav"
        if show.get("enableSfx", True) and sfx_events:
            mix_sfx_into_wav(raw_voice_wav, sfx_events, voice_plus_sfx_wav)
        else:
            shutil.copy2(raw_voice_wav, voice_plus_sfx_wav)

        bgm_url: str | None = None
        if show.get("bgmAssetId"):
            bgm_asset = storage.get("assets", show["bgmAssetId"])
            shutil.copy2(storage.path(bgm_asset["path"]), preview_dir / "bgm.wav")
            bgm_url = f"/api/v1/previews/{preview_id}/bgm.wav"
        elif show.get("autoBgm", True):
            bgm_src = make_cheerful_bgm(sfx_dir / "cheerful_loop_24s.wav", duration=24.0)
            shutil.copy2(bgm_src, preview_dir / "bgm.wav")
            bgm_url = f"/api/v1/previews/{preview_id}/bgm.wav"

        build_interactive_show(
            project_dir=hf_dir,
            cast=resolved_cast,
            turns=prepared_turns,
            sfx_events=sfx_events if show.get("enableSfx", True) else [],
            setting=show.get("setting", "classroom"),
            width=width,
            height=height,
            fps=fps,
            title=show["title"],
            backgrounds=resolved_backgrounds,
        )
    finally:
        shutil.rmtree(audio_tmp, ignore_errors=True)

    return {
        "previewId": preview_id,
        "title": show["title"],
        "width": width,
        "height": height,
        "fps": fps,
        "duration": round(cursor, 3),
        "htmlUrl": f"/api/v1/previews/{preview_id}/hyperframes_project/index.html",
        "audioUrl": f"/api/v1/previews/{preview_id}/voice_plus_sfx.wav",
        "bgmUrl": bgm_url,
        "bgmVolume": float(show.get("bgmVolume", 0.18)),
        "subtitles": [{"start": round(l.start, 3), "end": round(l.end, 3), "text": l.text} for l in subtitle_lines],
    }
