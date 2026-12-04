import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path

from backend.services.media import binary, probe, run_media


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duration", type=float, default=30)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    metadata = probe(args.video)
    video = next(stream for stream in metadata["streams"] if stream["codec_type"] == "video")
    audio = next(stream for stream in metadata["streams"] if stream["codec_type"] == "audio")
    assert (video["width"], video["height"]) == (args.width, args.height)
    assert Fraction(video["avg_frame_rate"]) == args.fps
    assert video["codec_name"] == "h264" and audio["codec_name"] == "aac"
    assert abs(float(video["duration"]) - args.duration) <= 1 / args.fps
    assert abs(float(video["duration"]) - float(audio["duration"])) < 0.05
    assert abs(float(video["start_time"]) - float(audio["start_time"])) < 0.034
    run_media([binary("ffmpeg"), "-v", "error", "-i", str(args.video), "-f", "null", "-"])
    with args.video.open("rb") as stream:
        sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    result = dict(passed=True, file=str(args.video), sha256=sha256,
                  resolution=[video["width"], video["height"]], fps=video["avg_frame_rate"],
                  videoDuration=video["duration"], audioDuration=audio["duration"],
                  frames=video["nb_frames"], videoCodec=video["codec_name"], audioCodec=audio["codec_name"],
                  videoStart=video["start_time"], audioStart=audio["start_time"],
                  fullDecode="passed", note="Offline artwork fixture with synthetic tones; not EAUT/AI speech.")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
