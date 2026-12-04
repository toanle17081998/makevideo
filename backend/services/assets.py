import hashlib
import io

from PIL import Image, UnidentifiedImageError

from backend.core.models import Character, Layer, new_id
from backend.core.storage import now

MAX_UPLOAD = 20 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 16_000_000


def store_bytes(storage, data: bytes, suffix: str, metadata: dict) -> dict:
    identifier = new_id()
    path = f"assets/{identifier}.{suffix}"
    storage.path(path).write_bytes(data)
    asset = dict(id=identifier, path=path, contentHash=hashlib.sha256(data).hexdigest(),
                 createdAt=now(), **metadata)
    storage.put("assets", identifier, asset)
    return asset


def import_image(storage, data: bytes, filename: str, name: str) -> Character:
    if not data or len(data) > MAX_UPLOAD:
        raise ValueError("Image must be between 1 byte and 20 MB")
    try:
        image = Image.open(io.BytesIO(data))
        if image.format not in ("PNG", "JPEG", "WEBP") or image.width * image.height > 16_000_000:
            raise ValueError("Only PNG/JPEG/WebP up to 16 megapixels are accepted")
        image.load()
        image = image.convert("RGBA")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as exc:
        raise ValueError("Invalid or unsafe raster image") from exc
    original = f"originals/{new_id()}.bin"
    storage.path(original).write_bytes(data)
    image.thumbnail((1600, 1600))
    output = io.BytesIO()
    image.save(output, "PNG")
    asset = store_bytes(storage, output.getvalue(), "png", {
        "source": "upload", "originalName": filename[:200], "originalPath": original,
        "license": "User-provided; rights must be confirmed", "width": image.width,
        "height": image.height, "mime": "image/png",
    })
    scale = min(400 / image.width, 500 / image.height)
    character = Character(name=name[:150] or "Mascot", layers=[
        Layer(assetId=asset["id"], name="Original pose", scale=scale)
    ])
    storage.put("characters", character.id, character.model_dump())
    return character
