import hashlib
import io
import json

import pytest

from scripts import install_german_voices as installer


def test_installer_verifies_files_and_preserves_existing_models(tmp_path, monkeypatch):
    files = {".onnx": b"test model, not real weights", ".onnx.json": b"{}", ".MODEL_CARD": b"TEST FIXTURE"}
    monkeypatch.setattr(installer, "MODELS", {
        "test_voice": {"directory": "test", "files": {
            suffix: (len(data), hashlib.md5(data).hexdigest()) for suffix, data in files.items()
        }},
    })

    def fetch(url, **_):
        suffix = ".MODEL_CARD" if url.endswith("/MODEL_CARD") else ".onnx.json" if url.endswith(".json") else ".onnx"
        return io.BytesIO(files[suffix])

    monkeypatch.setattr(installer.urllib.request, "urlopen", fetch)
    installer.install_voice("test_voice", tmp_path)
    for suffix, data in files.items():
        assert (tmp_path / f"test_voice{suffix}").read_bytes() == data
    provenance = json.loads((tmp_path / "test_voice.source.json").read_text())
    assert provenance["revision"] == installer.REVISION
    (tmp_path / "test_voice.onnx").write_bytes(b"user-owned file")
    with pytest.raises(ValueError, match="Integrity mismatch"):
        installer.install_voice("test_voice", tmp_path)
    assert (tmp_path / "test_voice.onnx").read_bytes() == b"user-owned file"


def test_failed_download_never_publishes_a_ready_model(tmp_path, monkeypatch):
    monkeypatch.setattr(installer.urllib.request, "urlopen", lambda *args, **kwargs: io.BytesIO(b"bad download"))
    with pytest.raises(ValueError, match="Integrity mismatch"):
        installer.install_voice("de_DE-kerstin-medium", tmp_path)
    assert list(tmp_path.iterdir()) == []
