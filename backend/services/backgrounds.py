"""Local, immutable raster backgrounds and explicitly opted-in image generation."""

import base64
import binascii
import io
import json
import threading
import warnings
from urllib.parse import urlparse

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.core.models import new_id
from backend.core.storage import digest
from backend.providers.configuration import secret, settings
from backend.services.assets import MAX_UPLOAD, store_bytes

GENERATION_LOCK = threading.Lock()
BACKGROUND_SOURCES = {"background-upload", "background-ai"}


class ImageProviderError(RuntimeError):
    pass


def import_background(storage, data: bytes, filename: str, metadata: dict | None = None) -> dict:
    if not data or len(data) > MAX_UPLOAD:
        raise ValueError("Ảnh nền tối đa 20 MB")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as image:
                if image.format not in ("PNG", "JPEG", "WEBP") or image.width * image.height > 16_000_000:
                    raise ValueError("Chỉ dùng PNG/JPEG/WebP tối đa 16 megapixel")
                image.load()
                raster = ImageOps.exif_transpose(image).convert("RGB")
                raster.thumbnail((2560, 2560))
                output = io.BytesIO()
                raster.save(output, "PNG")
    except (UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning, OSError) as exc:
        raise ValueError("Ảnh nền không hợp lệ hoặc không an toàn") from exc
    original = f"originals/{new_id()}.bin"
    storage.path(original).write_bytes(data)
    return store_bytes(storage, output.getvalue(), "png", {
        "source": "background-upload", "name": filename[:160], "originalPath": original,
        "license": "User-provided; rights must be confirmed", **(metadata or {}),
        "mime": "image/png", "width": raster.width, "height": raster.height,
    })


def resolve_backgrounds(storage, show: dict) -> list[dict]:
    resolved = []
    for scene in show.get("backgrounds", []):
        item = dict(scene)
        if scene.get("mode") == "image":
            asset = storage.get("assets", scene["assetId"])
            if asset.get("source") not in BACKGROUND_SOURCES or asset.get("mime") != "image/png":
                raise ValueError("Bối cảnh chỉ dùng ảnh nền đã tải lên hoặc đã tạo và kiểm tra")
            path = storage.path(asset["path"])
            if not path.is_file():
                raise ValueError("Không tìm thấy ảnh nền đã chọn; hãy tải lại ảnh")
            item.update(imagePath=str(path), contentHash=asset["contentHash"])
        resolved.append(item)
    return resolved


def _connection(storage, allow_external: bool) -> tuple[str, str]:
    if not allow_external:
        raise ValueError("Cần cho phép kết nối API tạo ảnh trước; chưa gửi yêu cầu nào")
    base = settings(storage).openaiBaseUrl.rstrip("/")
    parsed = urlparse(base)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("API tạo ảnh cần HTTPS, không chứa tài khoản hay khóa trong URL")
    key = secret("openai")
    if not key:
        raise ValueError("Chưa cấu hình API key trong mục Cấu hình")
    return base, key


def _provider_json(method: str, url: str, key: str, payload: dict | None = None) -> dict:
    limit = 30 * 1024 * 1024 if method == "POST" else 2 * 1024 * 1024
    try:
        with httpx.Client(timeout=httpx.Timeout(120, connect=10), follow_redirects=False) as client:
            with client.stream(method, url, headers={"Authorization": f"Bearer {key}"},
                               json=payload) as response:
                if not response.is_success:
                    raise ImageProviderError(f"API tạo ảnh trả HTTP {response.status_code}; không tự đổi model hoặc dùng ảnh giả")
                chunks, size = [], 0
                for chunk in response.iter_bytes():
                    size += len(chunk)
                    if size > limit:
                        raise ImageProviderError("Phản hồi API vượt giới hạn dung lượng")
                    chunks.append(chunk)
                result = json.loads(b"".join(chunks))
                if not isinstance(result, dict):
                    raise ImageProviderError("API không trả JSON hợp lệ")
                return result
    except httpx.TimeoutException as exc:
        raise ImageProviderError("API tạo ảnh bị timeout; chưa xác nhận kết quả. Không tự gửi lại yêu cầu có thể tính phí.") from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise ImageProviderError("Không đọc được phản hồi API tạo ảnh; kiểm tra kết nối/cấu hình") from exc


def discover_image_models(storage, allow_external: bool) -> dict:
    base, key = _connection(storage, allow_external)
    result = _provider_json("GET", f"{base}/models", key)
    rows = result.get("data", [])
    if not isinstance(rows, list):
        raise ImageProviderError("Danh sách model từ API không hợp lệ")
    models, seen = [], set()
    for row in rows[:2000]:
        name = row.get("id") if isinstance(row, dict) else None
        if not isinstance(name, str) or not 1 <= len(name) <= 120 or name in seen:
            continue
        if any(term in name.lower() for term in ("image", "dall-e", "imagen", "flux", "seedream")):
            models.append({"id": name, "verified": False})
            seen.add(name)
    return {"models": models, "endpoint": f"{base}/images/generations",
            "note": "Ứng viên từ /models, chưa kiểm chứng tạo ảnh. Model cần hỗ trợ Images API; model chat/vision không đồng nghĩa tạo được ảnh."}


def background_prompt(description: str, aspect_ratio: str) -> str:
    return (
        "Create one original 2D cartoon environment background for an educational character animation. "
        f"Scene brief (interpret the location and atmosphere, do not draw the dialogue): {description.strip()}\n"
        f"Composition: {aspect_ratio} frame, eye-level wide view, coherent perspective, warm friendly colors, "
        "clean readable shapes, soft natural lighting. Keep the lower third spacious for three foreground "
        "characters and the upper center uncluttered for teaching overlays. "
        "No people, no characters, no mascot, no text, no letters, no logo, no watermark, no borders. "
        "Environment only; characters and captions will be composited separately."
    )


def generate_background(storage, request) -> dict:
    base, key = _connection(storage, request.allowExternal)
    prompt = background_prompt(request.description, request.aspectRatio)
    cache_key = digest({"provider": base, "model": request.model, "prompt": prompt, "v": 1})
    cache_file = storage.path(f"cache/backgrounds/{cache_key}.json")
    if not GENERATION_LOCK.acquire(blocking=False):
        raise ImageProviderError("Đang tạo một ảnh nền khác; hãy chờ xong trước khi tạo tiếp")
    try:
        if cache_file.exists():
            try:
                asset = storage.get("assets", json.loads(cache_file.read_text())["assetId"])
                if storage.path(asset["path"]).is_file() and asset.get("generationKey") == cache_key:
                    return asset
            except (KeyError, OSError, ValueError):
                pass
        size = "1024x1536" if request.aspectRatio == "9:16" else "1536x1024"
        payload = {"model": request.model, "prompt": prompt, "n": 1, "size": size}
        if request.model.startswith("dall-e"):
            payload.update(response_format="b64_json", size="1024x1792" if request.aspectRatio == "9:16" else "1792x1024")
        result = _provider_json("POST", f"{base}/images/generations", key, payload)
        rows = result.get("data")
        encoded = rows[0].get("b64_json") if isinstance(rows, list) and rows and isinstance(rows[0], dict) else None
        if not isinstance(encoded, str) or not encoded or len(encoded) > 28 * 1024 * 1024:
            raise ImageProviderError("API không trả ảnh base64. Cần model hỗ trợ /images/generations với b64_json; không tải URL tùy ý.")
        try:
            raw = base64.b64decode(encoded, validate=True)
            asset = import_background(storage, raw, f"{request.model.rsplit('/', 1)[-1]}.png", {
                "source": "background-ai", "model": request.model, "prompt": prompt,
                "description": request.description, "aspectRatio": request.aspectRatio,
                "generationKey": cache_key, "license": "AI-generated; review provider output terms",
            })
        except (ValueError, binascii.Error) as exc:
            raise ImageProviderError("API trả dữ liệu không phải ảnh an toàn; chưa lưu ảnh nền") from exc
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps({"assetId": asset["id"]}), encoding="utf-8")
        return asset
    finally:
        GENERATION_LOCK.release()
