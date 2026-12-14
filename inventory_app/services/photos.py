"""Validate product images and expose their same-origin public URLs."""
import hashlib
import io
import re
from urllib.parse import urlsplit

import reflex as rx
from PIL import Image, ImageOps, UnidentifiedImageError
from reflex.config import get_config

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
_IMAGE_NAME = re.compile(r"sneaker_[0-9a-f]{12,64}\.(?:jpg|jpeg|png|webp)")
_LEGACY_HOSTS = {"localhost", "127.0.0.1"}


def image_url_for(value: str) -> str:
    if not value:
        return ""
    try:
        url = urlsplit(value)
    except ValueError:
        return ""
    basename = url.path.rsplit("/", 1)[-1]
    if _IMAGE_NAME.fullmatch(basename) and (
        value.startswith("upload:") or url.hostname in _LEGACY_HOSTS
    ):
        return get_config().prepend_backend_path(f"/_upload/{basename}")
    return value


def persist_photo(data: bytes) -> str:
    if not data or len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Choose an image smaller than 8 MB.")
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as original:
            if original.width * original.height > 20_000_000:
                raise ValueError("Choose an image below 20 megapixels.")
            cleaned = ImageOps.exif_transpose(original).convert("RGB")
            cleaned.thumbnail((1800, 1800))
            output = io.BytesIO()
            cleaned.save(output, "JPEG", quality=88, optimize=True)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("Choose a valid JPEG, PNG, or WebP image.") from error

    encoded = output.getvalue()
    filename = f"sneaker_{hashlib.sha256(encoded).hexdigest()}.jpg"
    path = rx.get_upload_dir() / filename
    try:
        with path.open("xb") as target:
            target.write(encoded)
    except FileExistsError:
        pass
    return image_url_for(f"upload:{filename}")


def stored_image_url(value: str) -> str:
    if not value:
        return ""
    url = urlsplit(value)
    name = url.path.rsplit("/", 1)[-1]
    public_path = get_config().prepend_backend_path(f"/_upload/{name}")
    if value == public_path and _IMAGE_NAME.fullmatch(name):
        return f"upload:{name}"
    if url.scheme not in {"http", "https"} or not url.hostname or url.username or url.password:
        raise ValueError("Enter an HTTP or HTTPS sneaker image URL.")
    return value
