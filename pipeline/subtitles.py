"""Subtitle (.srt and .ass) generator for timed mascot dialogue scenes."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class TimedLine:
    start: float
    end: float
    text: str
    speaker: str = ""


def _fmt_srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    hrs = ms // 3_600_000
    ms %= 3_600_000
    mins = ms // 60_000
    ms %= 60_000
    secs = ms // 1000
    ms %= 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _fmt_ass_time(seconds: float) -> str:
    cs = max(0, int(round(seconds * 100)))
    hrs = cs // 360_000
    cs %= 360_000
    mins = cs // 6_000
    cs %= 6_000
    secs = cs // 100
    cs %= 100
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"


def split_caption_chunks(text: str, start: float, duration: float, max_chars: int = 44) -> list[TimedLine]:
    """Split a scene's dialogue into readable chunks proportional to character count."""
    words = text.strip().split()
    if not words:
        return []
    chunks: list[str] = []
    cur: list[str] = []
    for w in words:
        candidate = " ".join([*cur, w])
        if cur and len(candidate) > max_chars:
            chunks.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
    if cur:
        chunks.append(" ".join(cur))

    total_chars = sum(len(c) for c in chunks) or 1
    result: list[TimedLine] = []
    cursor = start
    for idx, chunk in enumerate(chunks):
        portion = duration * (len(chunk) / total_chars)
        end = start + duration if idx == len(chunks) - 1 else cursor + portion
        result.append(TimedLine(start=cursor, end=end, text=chunk))
        cursor = end
    return result


def write_srt(lines: list[TimedLine], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    blocks: list[str] = []
    for i, item in enumerate(lines, start=1):
        blocks.append(f"{i}\n{_fmt_srt_time(item.start)} --> {_fmt_srt_time(item.end)}\n{item.text}\n")
    out_path.write_text("\n".join(blocks), encoding="utf-8")
    return out_path


def write_ass(
    lines: list[TimedLine],
    out_path: Path,
    *,
    width: int = 1080,
    height: int = 1920,
    font_name: str = "Arial",
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    font_size = 54 if width <= height else 46
    margin_v = 190 if width <= height else 70
    margin_lr = 60
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {width}\n"
        f"PlayResY: {height}\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{font_name},{font_size},&H00FFFFFF,&H0000FFFF,&H00141414,&H80000000,"
        f"1,0,0,0,100,100,0,0,1,3.5,1.5,2,{margin_lr},{margin_lr},{margin_v},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events = [
        f"Dialogue: 0,{_fmt_ass_time(item.start)},{_fmt_ass_time(item.end)},Default,,0,0,0,,{item.text}"
        for item in lines
    ]
    out_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return out_path
