import json
import platform
import shutil
import subprocess
import sys

import psutil

from backend.core.storage import ROOT


def system_report(storage) -> dict:
    gpu = []
    if platform.system() == "Windows":
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json -Compress"],
                capture_output=True, timeout=8, encoding="utf-8")
            parsed = json.loads(result.stdout) if result.returncode == 0 else []
            gpu = parsed if isinstance(parsed, list) else [parsed]
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
    return dict(os=platform.platform(), cpu=platform.processor(), cores=psutil.cpu_count(),
                ramGB=round(psutil.virtual_memory().total / 1024**3, 1),
                freeDiskGB=round(shutil.disk_usage(storage.root).free / 1024**3, 1),
                gpu=gpu, python=sys.version.split()[0], node=shutil.which("node"),
                ffmpeg=shutil.which("ffmpeg"), ffprobe=shutil.which("ffprobe"),
                cuda=bool(shutil.which("nvidia-smi")), ollama=bool(shutil.which("ollama")),
                mode="Lite", workspace=str(storage.root), root=str(ROOT),
                note="CUDA executable detection is not a CUDA execution test. ComfyUI/model scan is opt-in.")
