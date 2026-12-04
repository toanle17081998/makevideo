"""Dynamic Vietnamese-German script analyzer: infers title, scenery, cast, voices & dialogue turns from pasted text."""

from __future__ import annotations

import json
import re
from uuid import uuid4

from pipeline.voices import DEFAULT_DE_PAUSE, DEFAULT_DE_RATE

VI_DIACRITICS_RE = re.compile(
    r"[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]",
    re.IGNORECASE,
)
DE_CHARS_RE = re.compile(r"[äöüßÄÖÜ]")
DE_COMMON_WORDS = {
    "hallo", "guten", "morgen", "tag", "abend", "nacht", "bitte", "danke", "vielen",
    "dank", "wie", "geht", "dir", "ihnen", "es", "mir", "gut", "sehr", "ich", "du",
    "sie", "wir", "ihr", "bin", "bist", "ist", "sind", "habe", "haben", "hätte",
    "gern", "gerne", "einen", "eine", "ein", "kein", "keine", "der", "die", "das",
    "den", "dem", "und", "oder", "aber", "nicht", "ja", "nein", "wo", "was", "wann",
    "warum", "wer", "heißt", "heißen", "heiße", "komme", "kommen", "aus", "spreche",
    "sprechen", "deutsch", "englisch", "vietnam", "entschuldigung", "tschüss", "auf",
    "wiedersehen", "bis", "bald", "später", "kaffee", "wasser", "tee", "bier", "brot",
    "rechnung", "zahlen", "kosten", "kostet", "viel", "heute", "alles", "klar",
    "super", "genau", "natürlich", "willkommen", "herr", "frau", "bahnhof", "straße",
}

FEMALE_VOICES = ["Trúc Ly", "Ngọc Huyền", "Thùy Dung", "Ngọc Trân"]
MALE_VOICES = ["Hải Đăng", "Thiện Minh", "Thái Sơn", "Quang Sơn"]
FEMALE_HINTS = (
    "cô", "chị", "bà", "mẹ", "nữ", "lan", "mai", "linh", "thư", "hương", "trang",
    "ngọc", "vy", "thảo", "hà", "anna", "lisa", "maria", "julia", "sarah", "lena", "frau",
)
MALE_HINTS = (
    "thầy", "anh", "ông", "bố", "chú", "nam", "minh", "hoàng", "hùng", "tuấn",
    "đức", "khánh", "hải", "long", "khoa", "max", "lukas", "paul", "peter", "jan", "herr",
)
MASCOT_HINTS = ("euno", "bé", "bot", "mascot", "robot", "trợ giảng")


def _new_id() -> str:
    return uuid4().hex


def is_likely_german(text: str) -> bool:
    clean = text.strip()
    if not clean:
        return False
    if VI_DIACRITICS_RE.search(clean):
        return False
    if DE_CHARS_RE.search(clean):
        return True
    words = re.findall(r"[A-Za-zÄÖÜäöüß]+", clean.lower())
    if not words:
        return False
    hits = sum(1 for w in words if w in DE_COMMON_WORDS)
    return hits >= 1 and (hits / len(words) >= 0.25 or len(words) <= 5)


def infer_setting_from_text(raw_text: str) -> str:
    low = raw_text.lower()
    scores = {
        "cafe": sum(
            1
            for k in (
                "cà phê", "cafe", "coffee", "kaffee", "nhà hàng", "quán", "đồ uống",
                "ăn", "gọi món", "hóa đơn", "trà", "bia", "bánh", "nước", "brot",
                "wasser", "tee", "bier", "rechnung", "kellner", "speisekarte",
            )
            if k in low
        ),
        "berlin_street": sum(
            1
            for k in (
                "đường", "phố", "berlin", "siêu thị", "mua sắm", "nhà ga", "tàu",
                "xe buýt", "sân bay", "khách sạn", "hỏi đường", "straße", "bahnhof",
                "bus", "zug", "supermarkt", "kaufen", "wo ist", "rechts", "links",
            )
            if k in low
        ),
        "park": sum(
            1
            for k in (
                "công viên", "thời tiết", "mùa thu", "mùa hè", "đi dạo", "cây",
                "hoa", "nắng", "mưa", "cuối tuần", "dã ngoại", "park", "wetter",
                "sonne", "herbst", "spazieren", "wochenende",
            )
            if k in low
        ),
        "classroom": sum(
            1
            for k in (
                "lớp học", "bài học", "ngữ pháp", "từ vựng", "phát âm", "cô giáo",
                "thầy giáo", "bảng", "kiểm tra", "thi", "telc", "schule", "lernen",
            )
            if k in low
        ),
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "classroom"


def _scene_header(line: str) -> str | None:
    clean = line.strip().strip("[]()").strip()
    match = re.fullmatch(r"(?:cảnh|bối cảnh|scene|location)\s*\d*\s*[:：–-]\s*(.+)", clean, flags=re.IGNORECASE)
    return match.group(1).strip()[:120] if match else None


def _extract_title_and_lines(raw_text: str) -> tuple[str, list[str]]:
    raw_lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    if not raw_lines:
        raise ValueError("Bạn hãy dán nội dung kịch bản vào ô trước nhé!")

    title = ""
    first = raw_lines[0]
    title_match = re.match(r"^(?:#+\s*|(?:tiêu đề|chủ đề|bài|tập)\s*\d*\s*[:\-–]\s*)(.+)$", first, flags=re.IGNORECASE)
    if title_match and len(raw_lines) > 1:
        title = title_match.group(1).strip()
        raw_lines = raw_lines[1:]
    elif not _scene_header(first) and ":" not in first and "|" not in first and len(first) <= 70 and len(raw_lines) > 2 and not is_likely_german(first):
        title = first.lstrip("#*-• ")
        raw_lines = raw_lines[1:]

    cleaned = [re.sub(r"^\s*(?:[-•*]|\d+[.)])\s*", "", ln).strip() for ln in raw_lines]
    cleaned = [ln for ln in cleaned if ln]
    if not cleaned:
        cleaned = raw_lines

    if not title:
        title = "Học tiếng Đức cùng EUNO"
    return title[:120], cleaned


def _clean_speaker_label(head: str) -> tuple[str | None, str | None, bool]:
    low = head.lower().strip()
    lang_hint = "de" if ("[de" in low or "(de)" in low) else ("vi" if ("[vi" in low or "(vi)" in low) else None)
    celebrate = any(k in low for k in ("phao", "pháo", "joy", "vui", "khen", "chúc mừng"))
    name = re.sub(r"\[.*?\]|\(.*?\)", "", head).strip(" -•*0123456789.")
    if not name or len(name) > 26 or len(name.split()) > 5:
        return None, lang_hint, celebrate
    return name, lang_hint, celebrate


def _infer_persona(name: str, index: int) -> tuple[str, str, str]:
    """Return (rolePreset, viVoice, deTimbre) for a discovered speaker name."""
    low = name.lower()
    if any(k in low for k in MASCOT_HINTS):
        return ("euno_bot", "Adam bựa", "cute")
    if any(k in low for k in FEMALE_HINTS):
        return ("female_teacher", FEMALE_VOICES[index % len(FEMALE_VOICES)], "female")
    if any(k in low for k in MALE_HINTS):
        return ("male_student", MALE_VOICES[index % len(MALE_VOICES)], "male")
    # Alternate gender for generic labels like A / B / Học viên / Người bán
    if index % 2 == 0:
        return ("female_teacher", FEMALE_VOICES[(index // 2) % len(FEMALE_VOICES)], "female")
    return ("male_student", MALE_VOICES[(index // 2) % len(MALE_VOICES)], "male")


def _assign_slots(actors: list[dict]) -> list[dict]:
    """Place 1..3 discovered actors naturally across left / center / right stage slots."""
    actors = actors[:3]
    if len(actors) == 1:
        actors[0]["slot"] = "center"
    elif len(actors) == 2:
        # Put student/male on left, teacher/female on right for natural facing eye-lines
        if actors[0]["rolePreset"] == "female_teacher" and actors[1]["rolePreset"] != "female_teacher":
            actors[0]["slot"] = "right"
            actors[1]["slot"] = "left"
        else:
            actors[0]["slot"] = "left"
            actors[1]["slot"] = "right"
    else:
        bot = next((a for a in actors if a["rolePreset"] == "euno_bot"), None)
        others = [a for a in actors if a is not bot]
        if bot and len(others) == 2:
            bot["slot"] = "center"
            if others[0]["rolePreset"] == "female_teacher":
                others[0]["slot"], others[1]["slot"] = "right", "left"
            else:
                others[0]["slot"], others[1]["slot"] = "left", "right"
        else:
            actors[0]["slot"] = "left"
            actors[1]["slot"] = "center"
            actors[2]["slot"] = "right"
    return actors


def _default_cast_for_script() -> list[dict]:
    return [
        {
            "id": "student_1",
            "name": "Học viên",
            "slot": "left",
            "rolePreset": "male_student",
            "mascotFile": "EUNO_Male_teacher.png",
            "viVoice": "Hải Đăng",
            "deTimbre": "male",
        },
        {
            "id": "euno_bot",
            "name": "EUNO",
            "slot": "center",
            "rolePreset": "euno_bot",
            "mascotFile": "EUNO_Ger_1.png",
            "viVoice": "Adam bựa",
            "deTimbre": "cute",
        },
        {
            "id": "teacher_1",
            "name": "Cô giáo",
            "slot": "right",
            "rolePreset": "female_teacher",
            "mascotFile": "EUNO_Female_teacher.png",
            "viVoice": "Trúc Ly",
            "deTimbre": "female",
        },
    ]


def analyze_user_script(raw_text: str, preset_cast: list[dict] | None = None) -> dict:
    """Infer title, setting, dynamic cast & voices, and interactive turns from rawText."""
    title, lines = _extract_title_and_lines(raw_text)
    setting = infer_setting_from_text(raw_text)

    # Pass 1: Discover speakers mentioned in `Name: dialogue` lines
    discovered: dict[str, dict] = {}
    if preset_cast:
        for c in preset_cast:
            discovered[c["name"].lower()] = dict(c)
    parsed_rows: list[tuple[str | None, str | None, bool, str]] = []
    backgrounds, row_backgrounds = [], []
    active_background = None

    for line in lines:
        scene_name = _scene_header(line)
        if scene_name:
            if len(backgrounds) >= 20:
                raise ValueError("Tối đa 20 bối cảnh mỗi kịch bản")
            active_background = f"scene_{len(backgrounds) + 1}"
            backgrounds.append({"id": active_background, "name": scene_name, "description": scene_name, "mode": "template", "assetId": None})
            continue
        if active_background is None:
            active_background = "scene_1"
            backgrounds.append({
                "id": active_background, "name": "Bối cảnh theo kịch bản",
                "description": f"Khung cảnh cho bài: {title}. Nội dung: {raw_text}"[:2000],
                "mode": "template", "assetId": None,
            })
        sp_key = None
        l_hint = None
        celeb = False
        body = line
        if ":" in line:
            head, rest = line.split(":", 1)
            sp_name, l_h, cel = _clean_speaker_label(head)
            if sp_name and rest.strip() and not is_likely_german(head):
                norm_key = sp_name.lower()
                if norm_key not in discovered and len(discovered) < 3:
                    role_preset, vi_voice, de_timbre = _infer_persona(sp_name, len(discovered))
                    discovered[norm_key] = {
                        "id": f"actor_{len(discovered) + 1}",
                        "name": sp_name,
                        "slot": "left",
                        "rolePreset": role_preset,
                        "mascotFile": None,
                        "viVoice": vi_voice,
                        "deTimbre": de_timbre,
                    }
                if norm_key in discovered:
                    sp_key = discovered[norm_key]["id"]
                else:
                    # Map 4th+ speaker to closest existing actor
                    sp_key = list(discovered.values())[-1]["id"]
                l_hint = l_h
                celeb = cel
                body = rest.strip()
        parsed_rows.append((sp_key, l_hint, celeb, body))
        row_backgrounds.append(active_background)

    if not parsed_rows:
        raise ValueError("Cần ít nhất một lượt thoại bên dưới mô tả bối cảnh")

    if preset_cast:
        cast = list(preset_cast)
    elif discovered:
        cast = _assign_slots(list(discovered.values()))
        # If only 1 human speaker was written, add EUNO companion so there is visual interaction on stage!
        if len(cast) == 1 and cast[0]["rolePreset"] != "euno_bot":
            cast[0]["slot"] = "right" if cast[0]["rolePreset"] == "female_teacher" else "left"
            cast.append(
                {
                    "id": "euno_companion",
                    "name": "EUNO",
                    "slot": "left" if cast[0]["slot"] == "right" else "right",
                    "rolePreset": "euno_bot",
                    "mascotFile": "EUNO_Ger_1.png",
                    "viVoice": "Adam bựa",
                    "deTimbre": "cute",
                }
            )
    else:
        cast = _default_cast_for_script()

    teacher_id = next((c["id"] for c in cast if c["rolePreset"] == "female_teacher"), cast[-1]["id"])
    student_id = next((c["id"] for c in cast if c["rolePreset"] == "male_student"), cast[0]["id"])
    mascot_id = next((c["id"] for c in cast if c["rolePreset"] == "euno_bot"), cast[len(cast) // 2]["id"])

    turns: list[dict] = []
    vocab_pair_count = 0
    row_turn_starts = []

    for idx, (speaker_id, lang_hint, celebrate, body) in enumerate(parsed_rows):
        row_turn_starts.append((len(turns), row_backgrounds[idx]))
        if "|" in body:
            parts = [p.strip() for p in body.split("|") if p.strip()]
        elif speaker_id is None and re.search(r"\s+[-–—:]\s+", body):
            parts = [p.strip() for p in re.split(r"\s+[-–—:]\s+", body, maxsplit=2) if p.strip()]
        else:
            parts = [body]

        # Vocabulary / Phrase pair without explicit speaker
        if speaker_id is None and len(parts) >= 2 and (is_likely_german(parts[0]) or is_likely_german(parts[1])):
            de_phrase = parts[0] if is_likely_german(parts[0]) else parts[1]
            vi_meaning = parts[1] if de_phrase == parts[0] else parts[0]
            note = parts[2] if len(parts) >= 3 else ""
            vocab_pair_count += 1
            is_last_line = idx == len(parsed_rows) - 1
            if title == "Học tiếng Đức cùng EUNO" and vocab_pair_count == 1:
                title = f"Học tiếng Đức: {de_phrase.strip('\"“”')}"[:120]

            turns.append(
                {
                    "id": _new_id(),
                    "speakerId": teacher_id if vocab_pair_count % 2 == 1 else mascot_id,
                    "lang": "vi",
                    "text": (
                        f"Chào các bạn! Để nói câu “{vi_meaning}” bằng tiếng Đức, mình nói thế này nhé:"
                        if vocab_pair_count == 1
                        else f"Tiếp theo, khi muốn nói “{vi_meaning}”, bạn hãy dùng câu:"
                    ),
                    "rate": 1.0,
                    "emotion": "normal",
                    "fx": "none",
                    "boardDe": "",
                    "boardVi": "",
                    "boardNote": "",
                    "pauseAfter": 0.25,
                }
            )
            turns.append(
                {
                    "id": _new_id(),
                    "speakerId": teacher_id,
                    "lang": "de",
                    "text": de_phrase.strip("\"'“”"),
                    "rate": DEFAULT_DE_RATE,
                    "emotion": "normal",
                    "fx": "sparkles",
                    "boardDe": de_phrase.strip("\"'“”"),
                    "boardVi": vi_meaning.strip("\"'“”"),
                    "boardNote": note,
                    "pauseAfter": DEFAULT_DE_PAUSE,
                }
            )
            turns.append(
                {
                    "id": _new_id(),
                    "speakerId": student_id,
                    "lang": "de",
                    "text": de_phrase.strip("\"'“”"),
                    "rate": DEFAULT_DE_RATE,
                    "emotion": "joy" if is_last_line else "normal",
                    "fx": "confetti" if is_last_line else "none",
                    "boardDe": "",
                    "boardVi": "",
                    "boardNote": "",
                    "pauseAfter": DEFAULT_DE_PAUSE,
                }
            )
            if is_last_line:
                turns.append(
                    {
                        "id": _new_id(),
                        "speakerId": mascot_id,
                        "lang": "vi",
                        "text": "Phát âm chuẩn lắm! Hẹn gặp lại các bạn ở bài học tiếp theo cùng EUNO nhé!",
                        "rate": 1.0,
                        "emotion": "joy",
                        "fx": "none",
                        "boardDe": "",
                        "boardVi": "",
                        "boardNote": "",
                        "pauseAfter": 0.2,
                    }
                )
            continue

        if speaker_id is None:
            cycle = [c["id"] for c in cast]
            speaker_id = cycle[len(turns) % len(cycle)]

        spoken = parts[0].strip("\"'“” ")
        board_vi = parts[1] if len(parts) >= 2 else ""
        board_note = parts[2] if len(parts) >= 3 else ""

        # Split embedded German quote at end of a Vietnamese line (e.g. Cô nói: "Guten Tag!")
        embedded = re.search(r"[:：]\s*[\"“']([^\"”']+)[\"”']\s*$", spoken)
        if embedded and lang_hint is None and is_likely_german(embedded.group(1)):
            vi_part = spoken[: embedded.start()].strip()
            de_part = embedded.group(1).strip()
            if vi_part:
                turns.append(
                    {
                        "id": _new_id(),
                        "speakerId": speaker_id,
                        "lang": "vi",
                        "text": vi_part + ":",
                        "rate": 1.0,
                        "emotion": "normal",
                        "fx": "none",
                        "boardDe": "",
                        "boardVi": "",
                        "boardNote": "",
                        "pauseAfter": 0.22,
                    }
                )
            turns.append(
                {
                    "id": _new_id(),
                    "speakerId": speaker_id,
                    "lang": "de",
                    "text": de_part,
                    "rate": DEFAULT_DE_RATE,
                    "emotion": "joy" if celebrate else "normal",
                    "fx": "confetti" if celebrate else "sparkles",
                    "boardDe": de_part,
                    "boardVi": board_vi,
                    "boardNote": board_note,
                    "pauseAfter": DEFAULT_DE_PAUSE,
                }
            )
            continue

        detected_lang = lang_hint or ("de" if is_likely_german(spoken) else "vi")
        is_de = detected_lang == "de"
        emotion = "joy" if celebrate else ("study" if is_de else "normal")
        if any(w in spoken.lower() for w in ("tuyệt vời", "giỏi quá", "chuẩn lắm", "chúc mừng", "super", "sehr gut")):
            emotion = "joy"
        elif any(w in spoken.lower() for w in ("khó quá", "quên mất", "sợ", "run", "xin lỗi")):
            emotion = "sad"

        turns.append(
            {
                "id": _new_id(),
                "speakerId": speaker_id,
                "lang": detected_lang,
                "text": spoken,
                "rate": DEFAULT_DE_RATE if is_de else 1.0,
                "emotion": emotion,
                "fx": "confetti" if celebrate else ("sparkles" if is_de else "none"),
                "boardDe": spoken if (is_de and (board_vi or len(spoken) <= 60)) else "",
                "boardVi": board_vi if is_de else "",
                "boardNote": board_note if is_de else "",
                "pauseAfter": DEFAULT_DE_PAUSE if is_de else 0.25,
            }
        )

    if len(turns) >= 2 and all(t["fx"] != "confetti" for t in turns):
        last_de = next((t for t in reversed(turns) if t["lang"] == "de"), None)
        if last_de:
            last_de["fx"] = "confetti"
            last_de["emotion"] = "joy"

    for index, (start, background_id) in enumerate(row_turn_starts):
        end = row_turn_starts[index + 1][0] if index + 1 < len(row_turn_starts) else len(turns)
        for turn in turns[start:end]:
            turn["backgroundId"] = background_id
    turns = turns[:40]
    used_backgrounds = {turn["backgroundId"] for turn in turns}
    return {
        "title": title,
        "setting": setting,
        "cast": cast,
        "turns": turns,
        "backgrounds": [b for b in backgrounds if b["id"] in used_backgrounds],
    }


def parse_user_script(raw_text: str, cast: list[dict] | None = None) -> list[dict]:
    """Backward-compatible helper returning turns."""
    return analyze_user_script(raw_text, preset_cast=cast)["turns"]


def generate_ai_show_script(
    *,
    raw_text: str,
    base_url: str,
    model: str,
    api_key: str,
) -> dict:
    """Use configured OpenAI-compatible LLM to infer title, scenery, cast + distinct voices, and turns."""
    import httpx

    if not api_key:
        raise ValueError("Chưa cấu hình OpenAI/S2A API Key trong mục Cấu hình.")

    system_prompt = (
        "Bạn là đạo diễn phim hoạt hình dạy tiếng Đức cho người Việt của thương hiệu EUES (nhân vật EUNO). "
        "Dựa HOÀN TOÀN vào nội dung kịch bản người dùng dán vào, hãy tự động quyết định:\n"
        "1. Chia các phân cảnh theo thay đổi địa điểm/thời gian. Mỗi cảnh có id, name, description mô tả ảnh nền, "
        "địa điểm tự do (sân bay, bệnh viện, siêu thị, ga tàu... không giới hạn 4 mẫu). "
        "Giữ nguyên nền qua các lượt thoại cùng cảnh, không đổi nền mỗi câu. "
        "'setting' chỉ là nền mẫu dự phòng ('cafe' | 'classroom' | 'berlin_street' | 'park').\n"
        "2. Dàn nhân vật xuất hiện trong kịch bản (tối đa 3 nhân vật trên sân khấu, đặt vị trí slot không trùng nhau: 'left', 'center', 'right'). "
        "Mỗi nhân vật chọn 'rolePreset' ('female_teacher' | 'male_student' | 'euno_bot'), giọng Việt 'viVoice' riêng từ danh sách "
        "['Trúc Ly','Ngọc Huyền','Thùy Dung','Ngọc Trân','Hải Đăng','Thiện Minh','Thái Sơn','Quang Sơn','Adam bựa'] "
        "và âm sắc tiếng Đức 'deTimbre' ('female' | 'male' | 'cute' | 'warm').\n"
        "3. Lời thoại đối đáp tự nhiên, có hồn ('turns'): câu lang='vi' chỉ viết tiếng Việt để VieNeu-TTS đọc; câu lang='de' chỉ viết tiếng Đức để Piper đọc.\n"
        "Trả về DUY NHẤT 1 JSON object hợp lệ (không markdown):\n"
        '{"title":"...","setting":"cafe|classroom|berlin_street|park",'
        '"backgrounds":[{"id":"scene_1","name":"...","description":"Mô tả bối cảnh, ánh sáng và không gian; không có nhân vật hay chữ"}],'
        '"cast":[{"id":"c1","name":"...","slot":"left","rolePreset":"male_student","viVoice":"Hải Đăng","deTimbre":"male"}],'
        '"turns":[{"speakerId":"c1","lang":"vi|de","text":"...","emotion":"normal|joy|study|ok|sad",'
        '"fx":"none|sparkles|confetti","boardDe":"","boardVi":"","boardNote":"","backgroundId":"scene_1"}]}'
    )

    endpoint = (base_url or "https://api.openai.com/v1").rstrip("/")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    content_str = ""

    try:
        with httpx.Client(timeout=45) as client:
            resp = client.post(
                f"{endpoint}/chat/completions",
                headers=headers,
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": raw_text[:8000]},
                    ],
                    "temperature": 0.5,
                },
            )
            if resp.status_code == 404:
                resp2 = client.post(
                    f"{endpoint}/responses",
                    headers=headers,
                    json={
                        "model": model,
                        "instructions": system_prompt,
                        "input": raw_text[:8000],
                    },
                )
                resp2.raise_for_status()
                data2 = resp2.json()
                content_str = data2.get("output_text") or ""
                if not content_str:
                    for item in data2.get("output", []):
                        for c in item.get("content", []):
                            if c.get("text"):
                                content_str += c["text"]
            else:
                resp.raise_for_status()
                content_str = resp.json()["choices"][0]["message"]["content"] or ""
    except httpx.TimeoutException as exc:
        raise RuntimeError(
            "Không kết nối được tới máy chủ AI (timeout mạng). Hãy bấm '⚡ Dựng Kịch Bản Tự Động (Trên máy)' ngay bên cạnh!"
        ) from exc
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Máy chủ AI trả lỗi kết nối ({type(exc).__name__}). Hãy dùng nút phân tích trên máy bên cạnh.") from exc

    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", content_str.strip(), flags=re.IGNORECASE)
    parsed = json.loads(cleaned)

    raw_cast = parsed.get("cast") or []
    valid_presets = {"female_teacher", "male_student", "euno_bot"}
    valid_timbres = {"female", "male", "cute", "warm"}
    cast_list = []
    used_ids: set[str] = set()
    for i, c in enumerate(raw_cast[:3]):
        cid = re.sub(r"[^a-zA-Z0-9_-]", "", str(c.get("id") or f"actor_{i+1}"))[:40] or f"actor_{i+1}"
        if cid in used_ids:
            cid = f"{cid}_{i+1}"
        used_ids.add(cid)
        preset = c.get("rolePreset") if c.get("rolePreset") in valid_presets else "euno_bot"
        timbre = c.get("deTimbre") if c.get("deTimbre") in valid_timbres else ("female" if preset == "female_teacher" else "male")
        cast_list.append(
            {
                "id": cid,
                "name": str(c.get("name") or f"Nhân vật {i+1}").strip()[:60],
                "slot": "left",
                "rolePreset": preset,
                "mascotFile": None,
                "viVoice": str(c.get("viVoice") or ("Trúc Ly" if preset == "female_teacher" else "Hải Đăng")).strip()[:60],
                "deTimbre": timbre,
            }
        )
    if not cast_list:
        cast_list = _default_cast_for_script()
    else:
        cast_list = _assign_slots(cast_list)

    valid_ids = {c["id"] for c in cast_list}
    fallback_id = cast_list[0]["id"]
    raw_turns = parsed.get("turns") or []
    if not raw_turns:
        raise ValueError("AI không trả về danh sách lượt thoại hợp lệ.")

    backgrounds = []
    for scene in (parsed.get("backgrounds") or [])[:20]:
        if not isinstance(scene, dict):
            continue
        scene_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(scene.get("id") or f"scene_{len(backgrounds)+1}"))[:80]
        if not scene_id or any(b["id"] == scene_id for b in backgrounds):
            continue
        name = str(scene.get("name") or "Bối cảnh theo kịch bản").strip()[:120]
        backgrounds.append({"id": scene_id, "name": name or "Bối cảnh",
                            "description": str(scene.get("description") or name).strip()[:2000],
                            "mode": "template", "assetId": None})
    if not backgrounds:
        backgrounds = [{"id": "scene_1", "name": "Bối cảnh theo kịch bản",
                        "description": raw_text[:2000], "mode": "template", "assetId": None}]
    background_ids = {b["id"] for b in backgrounds}
    normalized_turns = []
    active_background_id = backgrounds[0]["id"]
    for t in raw_turns[:35]:
        lang = "de" if t.get("lang") == "de" else "vi"
        sp = t.get("speakerId") if t.get("speakerId") in valid_ids else fallback_id
        emotion = t.get("emotion") if t.get("emotion") in ("normal", "joy", "study", "ok", "sad") else "normal"
        fx = t.get("fx") if t.get("fx") in ("none", "sparkles", "confetti") else "none"
        if t.get("backgroundId") in background_ids:
            active_background_id = t["backgroundId"]
        normalized_turns.append(
            {
                "id": _new_id(),
                "speakerId": sp,
                "lang": lang,
                "text": str(t.get("text", "")).strip()[:600] or "Hallo!",
                "rate": DEFAULT_DE_RATE if lang == "de" else 1.0,
                "emotion": emotion,
                "fx": fx,
                "boardDe": str(t.get("boardDe", "")).strip()[:240],
                "boardVi": str(t.get("boardVi", "")).strip()[:240],
                "boardNote": str(t.get("boardNote", "")).strip()[:240],
                "pauseAfter": DEFAULT_DE_PAUSE if lang == "de" else 0.25,
                "backgroundId": active_background_id,
            }
        )

    setting = parsed.get("setting")
    if setting not in ("cafe", "classroom", "berlin_street", "park"):
        setting = infer_setting_from_text(raw_text)
    return {
        "title": str(parsed.get("title") or "Học tiếng Đức cùng EUNO").strip()[:140],
        "setting": setting,
        "cast": cast_list,
        "turns": normalized_turns,
        "backgrounds": backgrounds,
    }
