from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_PROFILE_PHOTO_BYTES = 5 * 1024 * 1024
MAX_PROFILE_PHOTO_PIXELS = 20_000_000
MAX_PROFILE_PHOTO_DIMENSION = 512
MAX_PROFILE_PHOTO_OUTPUT_BYTES = 512 * 1024
ALLOWED_PROFILE_PHOTO_FORMATS = {"JPEG", "PNG", "WEBP"}


class InvalidProfilePhoto(ValueError):
    pass


def normalize_profile_photo(raw: bytes) -> bytes:
    if not raw or len(raw) > MAX_PROFILE_PHOTO_BYTES:
        raise InvalidProfilePhoto("Photo must be between 1 byte and 5 MiB")

    try:
        with Image.open(BytesIO(raw)) as image:
            if image.format not in ALLOWED_PROFILE_PHOTO_FORMATS:
                raise InvalidProfilePhoto("Unsupported photo format")
            if image.width * image.height > MAX_PROFILE_PHOTO_PIXELS:
                raise InvalidProfilePhoto("Photo dimensions are too large")
            image.verify()

        with Image.open(BytesIO(raw)) as image:
            image.load()
            image = ImageOps.exif_transpose(image)
            image.thumbnail(
                (MAX_PROFILE_PHOTO_DIMENSION, MAX_PROFILE_PHOTO_DIMENSION), Image.Resampling.LANCZOS
            )
            if "A" in image.getbands() or "transparency" in image.info:
                rgba = image.convert("RGBA")
                background = Image.new("RGB", rgba.size, "white")
                background.paste(rgba, mask=rgba.getchannel("A"))
                normalized = background
            else:
                normalized = image.convert("RGB")
            output = BytesIO()
            normalized.save(output, format="JPEG", quality=85, optimize=True)
    except InvalidProfilePhoto:
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        UnidentifiedImageError,
        ValueError,
    ):
        raise InvalidProfilePhoto("Invalid or unsupported image") from None

    content = output.getvalue()
    if len(content) > MAX_PROFILE_PHOTO_OUTPUT_BYTES:
        raise InvalidProfilePhoto("Photo could not be compressed to the allowed size")
    return content
