from io import BytesIO

import pytest
from PIL import Image

from app.models import User
from app.services.profile_photos import InvalidProfilePhoto, normalize_profile_photo


def image_bytes(image_format="PNG", size=(32, 24), *, mode="RGB", exif=None):
    image = Image.new(mode, size, 0 if mode == "1" else (20, 80, 140))
    output = BytesIO()
    metadata = image.getexif()
    if exif:
        metadata[270] = "private metadata"
    image.save(output, format=image_format, exif=metadata.tobytes())
    return output.getvalue()


def test_normalizes_valid_png_to_bounded_jpeg_without_metadata():
    normalized = normalize_profile_photo(image_bytes(exif=b"Exif\x00\x00"))

    with Image.open(BytesIO(normalized)) as image:
        assert image.format == "JPEG"
        assert image.size == (32, 24)
        assert not image.getexif()


@pytest.mark.parametrize("content", [b"<svg xmlns='http://www.w3.org/2000/svg'/>", b"not an image"])
def test_rejects_svg_and_malformed_image(content):
    with pytest.raises(InvalidProfilePhoto):
        normalize_profile_photo(content)


def test_rejects_unsupported_gif():
    with pytest.raises(InvalidProfilePhoto, match="Unsupported photo format"):
        normalize_profile_photo(image_bytes("GIF"))


def test_rejects_input_over_five_mib():
    with pytest.raises(InvalidProfilePhoto, match="5 MiB"):
        normalize_profile_photo(b"x" * (5 * 1024 * 1024 + 1))


def test_rejects_image_over_pixel_limit_before_decoding():
    oversized = image_bytes(size=(5001, 4000), mode="1")

    with pytest.raises(InvalidProfilePhoto, match="dimensions are too large"):
        normalize_profile_photo(oversized)


def test_owner_photo_is_private_until_profile_is_published_and_can_be_removed(client, account):
    user, headers, _ = account("photo-owner@example.com")
    content = image_bytes()

    uploaded = client.put(
        "/api/v1/profiles/me/avatar",
        headers=headers,
        files={"file": ("user-controlled-name.png", content, "image/svg+xml")},
    )
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json() == {"has_photo": True}
    replaced = client.put(
        "/api/v1/profiles/me/avatar",
        headers=headers,
        files={"file": ("replacement.webp", image_bytes(size=(80, 60)), "image/webp")},
    )
    assert replaced.status_code == 200, replaced.text
    own_photo = client.get("/api/v1/profiles/me/avatar", headers=headers)
    assert own_photo.status_code == 200
    assert own_photo.headers["content-type"] == "image/jpeg"
    assert own_photo.headers["x-content-type-options"] == "nosniff"
    assert own_photo.headers["cache-control"] == "private, no-store"
    with Image.open(BytesIO(own_photo.content)) as saved_image:
        assert saved_image.size == (80, 60)

    assert client.get(f"/api/v1/profiles/{user['id']}/avatar").status_code == 404
    profile = client.get("/api/v1/profiles/me", headers=headers)
    assert profile.status_code == 200 and profile.json()["has_photo"] is True

    published = client.patch("/api/v1/profiles/me", headers=headers, json={"visibility": "published"})
    assert published.status_code == 200, published.text
    _, viewer_headers, _ = account("photo-viewer@example.com")
    public_profile = client.get(f"/api/v1/profiles/{user['id']}", headers=viewer_headers)
    assert public_profile.status_code == 200
    assert public_profile.json()["avatar_url"] == f"/profiles/{user['id']}/avatar"
    avatar = client.get(f"/api/v1/profiles/{user['id']}/avatar")
    assert avatar.status_code == 200
    assert avatar.headers["cache-control"] == "public, max-age=60"

    removed = client.delete("/api/v1/profiles/me/avatar", headers=headers)
    assert removed.status_code == 200 and removed.json() == {"has_photo": False}
    assert client.get(f"/api/v1/profiles/{user['id']}/avatar").status_code == 404
    assert client.get("/api/v1/profiles/me", headers=headers).json()["has_photo"] is False


def test_upload_rejects_invalid_content_and_missing_auth(client, account):
    _, headers, _ = account("photo-validation@example.com")
    invalid = client.put(
        "/api/v1/profiles/me/avatar",
        headers=headers,
        files={"file": ("photo.png", b"not an image", "image/png")},
    )
    assert invalid.status_code == 422
    assert (
        client.put("/api/v1/profiles/me/avatar", files={"file": ("photo.png", image_bytes())}).status_code
        == 401
    )
    assert client.get("/api/v1/profiles/me/avatar").status_code == 401
    assert client.delete("/api/v1/profiles/me/avatar").status_code == 401


def test_upload_requires_verified_account(client, account, db):
    user, headers, _ = account("photo-unverified@example.com")
    db.get(User, user["id"]).is_verified = False
    db.commit()

    response = client.put(
        "/api/v1/profiles/me/avatar",
        headers=headers,
        files={"file": ("photo.png", image_bytes(), "image/png")},
    )

    assert response.status_code == 403


def test_upload_rejects_file_larger_than_five_mib(client, account):
    _, headers, _ = account("photo-large@example.com")
    response = client.put(
        "/api/v1/profiles/me/avatar",
        headers=headers,
        files={"file": ("large.png", b"x" * (5 * 1024 * 1024 + 1), "image/png")},
    )
    assert response.status_code == 413


def test_upload_is_rate_limited_per_verified_user(client, account):
    _, headers, _ = account("photo-rate-limit@example.com")
    for _ in range(10):
        response = client.put(
            "/api/v1/profiles/me/avatar",
            headers=headers,
            files={"file": ("photo.png", image_bytes(), "image/png")},
        )
        assert response.status_code == 200

    limited = client.put(
        "/api/v1/profiles/me/avatar",
        headers=headers,
        files={"file": ("photo.png", image_bytes(), "image/png")},
    )
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "600"
