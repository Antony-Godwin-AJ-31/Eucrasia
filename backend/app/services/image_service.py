"""
Image Optimization Service for Eucrasia.
Features:
1. Converts uploaded medical reports, prescriptions, and avatars to modern WebP format.
2. Compresses high-resolution images to optimal web dimensions (max 1600px width/height).
3. Generates lightweight 200x200 thumbnails for fast list/grid views.
4. Strips unnecessary EXIF metadata to protect patient location/camera privacy.
"""

import io
import os
from typing import Tuple, Optional
import structlog

logger = structlog.get_logger()

try:
    from PIL import Image, ImageOps
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False


def optimize_uploaded_image(
    file_bytes: bytes,
    max_dimension: int = 1600,
    quality: int = 82,
    generate_thumbnail: bool = True
) -> Tuple[bytes, Optional[bytes], str]:
    """
    Compresses an image and converts it to WebP.
    Returns: (optimized_webp_bytes, thumbnail_webp_bytes, mime_type)
    """
    if not PILLOW_AVAILABLE:
        logger.warning("pillow_not_installed", reason="Returning raw bytes without compression")
        return file_bytes, None, "application/octet-stream"

    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            # Correct orientation from EXIF tags before stripping metadata
            img = ImageOps.exif_transpose(img)

            # Convert to RGB/RGBA if palette or CMYK
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")

            # Resize if exceeds max dimension while preserving aspect ratio
            img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

            # Save optimized WebP
            output_buffer = io.BytesIO()
            img.save(output_buffer, format="WEBP", quality=quality, method=4)
            optimized_bytes = output_buffer.getvalue()

            thumbnail_bytes = None
            if generate_thumbnail:
                thumb = img.copy()
                thumb.thumbnail((200, 200), Image.Resampling.LANCZOS)
                thumb_buffer = io.BytesIO()
                thumb.save(thumb_buffer, format="WEBP", quality=75, method=3)
                thumbnail_bytes = thumb_buffer.getvalue()

            logger.info(
                "image_optimized",
                original_size_kb=round(len(file_bytes) / 1024, 1),
                optimized_size_kb=round(len(optimized_bytes) / 1024, 1),
                savings_pct=round((1 - len(optimized_bytes) / max(1, len(file_bytes))) * 100, 1)
            )

            return optimized_bytes, thumbnail_bytes, "image/webp"

    except Exception as e:
        logger.error("image_optimization_failed", error=str(e))
        return file_bytes, None, "application/octet-stream"
