"""Privacy shield: blur faces and number plates, strip EXIF (GPS, device), shrink.

Originals are only held in memory for the AI call. Only the cleaned copy is saved.
"""
import io
import logging
import uuid

from PIL import Image, ImageFilter, ImageOps

from ..ai import gemini
from ..ai.gemini import Media
from ..config import get_settings

log = logging.getLogger("civic.privacy")
settings = get_settings()
MAX_SIDE = 1600


def _clean(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img).convert("RGB")  # apply rotation, then drop EXIF
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    return img


def _to_jpeg(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)  # saved without EXIF
    return buf.getvalue()


def normalize(data: bytes) -> bytes:
    """Rotated, resized, EXIF-free JPEG (not blurred). Used for AI analysis, never stored."""
    return _to_jpeg(_clean(data))


async def protect(data: bytes) -> tuple[bytes, int]:
    """Return (cleaned JPEG bytes, number of regions blurred)."""
    img = _clean(data)
    regions = []
    try:
        regions = (await gemini.find_sensitive_regions(Media(_to_jpeg(img), "image/jpeg"))).regions
    except Exception as e:  # never block a report because blurring failed to detect
        log.warning("sensitive-region detection failed: %s", e)
    w, h = img.size
    for r in regions:
        if len(r.box_2d) != 4:
            continue
        ymin, xmin, ymax, xmax = r.box_2d
        box = (int(xmin / 1000 * w), int(ymin / 1000 * h), int(xmax / 1000 * w), int(ymax / 1000 * h))
        if box[2] - box[0] < 2 or box[3] - box[1] < 2:
            continue
        pad = max(4, (box[2] - box[0]) // 8)
        box = (max(0, box[0] - pad), max(0, box[1] - pad), min(w, box[2] + pad), min(h, box[3] + pad))
        region = img.crop(box).filter(ImageFilter.GaussianBlur(radius=max(8, (box[2] - box[0]) // 6)))
        img.paste(region, box)
    return _to_jpeg(img), len(regions)


def save_photo(jpeg: bytes) -> str:
    """Save and return the path relative to the storage dir, e.g. 'photos/ab12.jpg'."""
    rel = f"photos/{uuid.uuid4().hex}.jpg"
    (settings.storage_dir / rel).write_bytes(jpeg)
    return rel


def load_photo(rel: str | None) -> Media | None:
    if not rel:
        return None
    path = settings.storage_dir / rel
    return Media(path.read_bytes(), "image/jpeg") if path.exists() else None


def photo_url(rel: str | None) -> str | None:
    return f"{settings.public_base_url}/media/{rel}" if rel else None
