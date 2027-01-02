"""Safe server-side image validation, resizing, and re-encoding for group logos."""
import base64
import io

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_LOGO_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB raw upload limit
MAX_LOGO_DIMENSION = 128  # Max width/height in pixels (crisp at 28-64px on retina)
MAX_SOURCE_IMAGE_PIXELS = 25_000_000  # 25 MP decompression bomb guard
ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "WEBP"}


class LogoTooLargeError(ValueError):
    """Raised when an uploaded image exceeds MAX_LOGO_UPLOAD_BYTES."""


class LogoValidationError(ValueError):
    """Raised when an uploaded file is not a supported raster image."""


def process_group_logo(raw: bytes) -> str:
    """Validate, strip metadata, resize, and re-encode an uploaded logo as a data URI.

    Explicitly rejects SVGs and non-raster files to prevent XSS, caps source pixel
    dimensions to prevent decompression bombs, and re-encodes to a compact WebP
    (or PNG fallback) so output size stays a few kilobytes.
    """
    if not raw:
        raise LogoValidationError("Uploaded file is empty.")
    if len(raw) > MAX_LOGO_UPLOAD_BYTES:
        raise LogoTooLargeError("Logo image must be 2 MB or smaller.")

    previous_limit = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = MAX_SOURCE_IMAGE_PIXELS
    try:
        with Image.open(io.BytesIO(raw)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_IMAGE_FORMATS:
                raise LogoValidationError(
                    "Unsupported image format. Please upload a PNG, JPG, or WebP image."
                )

            img.load()
            oriented = ImageOps.exif_transpose(img)

            has_alpha = oriented.mode in ("RGBA", "LA") or (
                oriented.mode == "P" and "transparency" in oriented.info
            )
            converted = oriented.convert("RGBA" if has_alpha else "RGB")
            converted.thumbnail(
                (MAX_LOGO_DIMENSION, MAX_LOGO_DIMENSION),
                Image.Resampling.LANCZOS,
            )

            # Copy pixels into a fresh Image instance to guarantee all metadata/EXIF is stripped
            clean = Image.new(converted.mode, converted.size)
            clean.putdata(list(converted.getdata()))

            out = io.BytesIO()
            try:
                clean.save(out, format="WEBP", quality=85, method=4)
                mime = "image/webp"
            except Exception:
                out = io.BytesIO()
                clean.save(out, format="PNG", optimize=True)
                mime = "image/png"

            encoded = base64.b64encode(out.getvalue()).decode("ascii")
            return f"data:{mime};base64,{encoded}"
    except (LogoTooLargeError, LogoValidationError):
        raise
    except Image.DecompressionBombError as exc:
        raise LogoValidationError("Image dimensions are too large. Please use a smaller image.") from exc
    except (UnidentifiedImageError, OSError) as exc:
        raise LogoValidationError(
            "Invalid or corrupted image file. Please upload a PNG, JPG, or WebP image."
        ) from exc
    finally:
        Image.MAX_IMAGE_PIXELS = previous_limit
