"""Install only the two approved EUNO role voices, from pinned Piper model files."""

import argparse
import hashlib
import json
import tempfile
import urllib.request
from pathlib import Path

from pipeline.tts import PIPER_MODELS_DIR

REVISION = "9642c3d66c983be64ac78d7c95eaa30aee17f638"
BASE = f"https://huggingface.co/rhasspy/piper-voices/resolve/{REVISION}"
# Sizes/checksums from the upstream voices.json catalog at the pinned revision.
MODELS = {
    "de_DE-kerstin-medium": {
        "directory": "de/de_DE/kerstin/medium",
        "files": {
            ".onnx": (63221984, "0013e471e4790f35b89d140b7fec8706"),
            ".onnx.json": (6390, "4492edc7e2a3d45887c981ccd9e0629a"),
            ".MODEL_CARD": (388, "5a72f7902d02dfd65bbb47cd3feb44f5"),
        },
    },
    "de_DE-eva_k-x_low": {
        "directory": "de/de_DE/eva_k/x_low",
        "files": {
            ".onnx": (20628813, "51bfc52a58282c2e4fc01ae66567a708"),
            ".onnx.json": (4158, "2034ba7a991ac47d911c98ee4844fc90"),
            ".MODEL_CARD": (246, "02b01f3d47b2798ece347b2c7e94c9e9"),
        },
    },
}


def install_voice(name: str, destination: Path) -> None:
    spec = MODELS[name]
    destination.mkdir(parents=True, exist_ok=True)
    records = []
    with tempfile.TemporaryDirectory(prefix=f".install_{name}_", dir=destination) as temporary:
        staged = []
        for suffix, (size, md5) in spec["files"].items():
            filename = f"{name}{suffix}"
            remote_name = "MODEL_CARD" if suffix == ".MODEL_CARD" else filename
            url = f"{BASE}/{spec['directory']}/{remote_name}"
            target = destination / filename
            if target.exists():
                data = target.read_bytes()
            else:
                with urllib.request.urlopen(url, timeout=30) as response:
                    data = response.read(size + 1)
            if len(data) != size or hashlib.md5(data).hexdigest() != md5:
                raise ValueError(f"Integrity mismatch for {filename}; existing files were not overwritten")
            records.append({"file": filename, "url": url, "bytes": size, "sha256": hashlib.sha256(data).hexdigest()})
            if not target.exists():
                stage = Path(temporary) / filename
                stage.write_bytes(data)
                staged.append((stage, target))
        # Publish the model last, after config/card and all integrity checks passed.
        for source, target in sorted(staged, key=lambda item: item[1].suffix == ".onnx"):
            source.rename(target)
    (destination / f"{name}.source.json").write_text(
        json.dumps({"repository": "rhasspy/piper-voices", "revision": REVISION, "files": records,
                    "rights": "See archived MODEL_CARD; local installation is not commercial/redistribution clearance."}, indent=2),
        encoding="utf-8",
    )
    print(f"Installed and verified: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-download", action="store_true", help="Explicit permission to download the two named model files (about 84 MB)")
    args = parser.parse_args()
    if not args.allow_download:
        parser.error("Downloads require --allow-download; nothing was downloaded")
    for name in MODELS:
        try:
            install_voice(name, PIPER_MODELS_DIR)
        except (OSError, ValueError) as error:
            raise SystemExit(f"Could not install {name} ({type(error).__name__}); no substitute voice was installed. Check access to Hugging Face/CDN.") from error


if __name__ == "__main__":
    main()
