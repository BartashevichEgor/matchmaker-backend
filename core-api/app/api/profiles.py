from fastapi import APIRouter, HTTPException, Query, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from starlette.datastructures import UploadFile

from app import schemas as s
from app.api.deps import CurrentUser, Db, VerifiedUser
from app.core.limits import limit
from app.models import Profile, ProfilePhoto, ProfileSkill, Role, Skill, User
from app.services.profile_photos import MAX_PROFILE_PHOTO_BYTES, InvalidProfilePhoto, normalize_profile_photo
from app.services.views import ensure_ids, profile_for, profile_view, public_profile

router = APIRouter(tags=["Profiles"])
PRIVATE_PHOTO_HEADERS = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}
PUBLIC_PHOTO_HEADERS = {"Cache-Control": "public, max-age=60", "X-Content-Type-Options": "nosniff"}


def photo_response(photo: ProfilePhoto, *, public: bool = False):
    return Response(
        content=photo.image_data,
        media_type="image/jpeg",
        headers=PUBLIC_PHOTO_HEADERS if public else PRIVATE_PHOTO_HEADERS,
    )


@router.get("/profiles", response_model=list[s.PublicProfile])
def list_profiles(
    user: VerifiedUser,
    db: Db,
    q: str = Query("", max_length=80),
    role_id: int | None = Query(None, gt=0),
    skill_id: int | None = Query(None, gt=0),
    work_format: str | None = Query(None, pattern="^(remote|hybrid|onsite)$"),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    query = (
        select(Profile)
        .join(User)
        .where(
            User.id != user.id,
            User.is_active.is_(True),
            User.is_verified.is_(True),
            Profile.visibility == "published",
        )
    )
    if q:
        query = query.where(User.username.icontains(q, autoescape=True))
    if role_id:
        query = query.where(Profile.role_id == role_id)
    if skill_id:
        query = query.where(
            Profile.id.in_(select(ProfileSkill.profile_id).where(ProfileSkill.skill_id == skill_id))
        )
    if work_format:
        query = query.where(Profile.work_format == work_format)
    profiles = db.scalars(query.order_by(User.id.asc()).offset(offset).limit(limit))
    return [public_profile(db, profile) for profile in profiles]


@router.get("/users/me", response_model=s.UserRead)
def me(user: CurrentUser):
    return user


@router.get("/profiles/me", response_model=s.ProfileRead)
def my_profile(user: CurrentUser, db: Db):
    return profile_view(db, profile_for(db, user.id))


@router.get("/profiles/me/avatar", responses={200: {"content": {"image/jpeg": {}}}})
def my_profile_avatar(user: CurrentUser, db: Db):
    profile = profile_for(db, user.id)
    photo = db.get(ProfilePhoto, profile.id)
    if not photo:
        raise HTTPException(404, "Profile photo not found")
    return photo_response(photo)


@router.put("/profiles/me/avatar", response_model=s.ProfilePhotoStatus)
async def upload_profile_avatar(user: VerifiedUser, db: Db, request: Request):
    limit(f"profile-photo:user:{user.id}", 10, 600)
    try:
        form = await request.form(max_files=1, max_fields=0)
    except Exception:
        raise HTTPException(422, "Invalid photo upload") from None
    try:
        upload = form.get("file")
        if set(form.keys()) != {"file"} or not isinstance(upload, UploadFile):
            raise HTTPException(422, "Upload one image in the file field")
        raw = await upload.read(MAX_PROFILE_PHOTO_BYTES + 1)
        if len(raw) > MAX_PROFILE_PHOTO_BYTES:
            raise HTTPException(413, "Photo must not exceed 5 MiB")
        try:
            image_data = normalize_profile_photo(raw)
        except InvalidProfilePhoto as error:
            raise HTTPException(422, str(error)) from None
    finally:
        await form.close()

    profile = db.scalar(select(Profile).where(Profile.user_id == user.id).with_for_update())
    if not profile:
        raise HTTPException(404, "Profile not found")
    photo = db.get(ProfilePhoto, profile.id)
    if photo:
        photo.image_data = image_data
    else:
        db.add(ProfilePhoto(profile_id=profile.id, image_data=image_data))
    profile.has_photo = True
    db.commit()
    return {"has_photo": True}


@router.delete("/profiles/me/avatar", response_model=s.ProfilePhotoStatus)
def remove_profile_avatar(user: VerifiedUser, db: Db):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id).with_for_update())
    if not profile:
        raise HTTPException(404, "Profile not found")
    db.execute(delete(ProfilePhoto).where(ProfilePhoto.profile_id == profile.id))
    profile.has_photo = False
    db.commit()
    return {"has_photo": False}


@router.get("/profiles/{user_id}/avatar", responses={200: {"content": {"image/jpeg": {}}}})
def public_profile_avatar(user_id: int, db: Db):
    profile = db.scalar(
        select(Profile)
        .join(User, User.id == Profile.user_id)
        .where(
            Profile.user_id == user_id,
            Profile.visibility == "published",
            User.is_active.is_(True),
            User.is_verified.is_(True),
        )
    )
    if not profile or not profile.has_photo:
        raise HTTPException(404, "Profile photo not found")
    photo = db.get(ProfilePhoto, profile.id)
    if not photo:
        raise HTTPException(404, "Profile photo not found")
    return photo_response(photo, public=True)


@router.patch("/profiles/me", response_model=s.ProfileRead)
@router.patch("/users/me", response_model=s.ProfileRead, include_in_schema=False)
def edit_profile(data: s.ProfileUpdate, user: VerifiedUser, db: Db):
    profile = profile_for(db, user.id)
    values = data.model_dump(exclude_unset=True)
    skills = values.pop("skills", None)
    if data.role_id is not None:
        ensure_ids(db, Role, [data.role_id])
    if skills is not None:
        ensure_ids(db, Skill, [item["skill_id"] for item in skills])
    try:
        for key, value in values.items():
            setattr(profile, key, str(value) if key == "github_url" and value else value)
        if skills is not None:
            db.execute(delete(ProfileSkill).where(ProfileSkill.profile_id == profile.id))
            db.add_all(ProfileSkill(profile_id=profile.id, **item) for item in skills)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    return profile_view(db, profile)


@router.put("/profiles/me/skills", response_model=s.ProfileRead)
@router.put("/users/me/skills", response_model=s.ProfileRead, include_in_schema=False)
def set_skills(data: s.ProfileSkills, user: VerifiedUser, db: Db):
    profile = profile_for(db, user.id)
    ensure_ids(db, Skill, [v.skill_id for v in data.skills])
    db.execute(delete(ProfileSkill).where(ProfileSkill.profile_id == profile.id))
    db.add_all(ProfileSkill(profile_id=profile.id, **v.model_dump()) for v in data.skills)
    db.commit()
    return profile_view(db, profile)


@router.get("/profiles/{user_id}", response_model=s.PublicProfile)
def get_profile(user_id: int, user: VerifiedUser, db: Db):
    target = db.scalar(
        select(User).where(User.id == user_id, User.is_active.is_(True), User.is_verified.is_(True))
    )
    if not target:
        raise HTTPException(404, "Profile not found")
    profile = profile_for(db, target.id)
    if profile.visibility != "published":
        raise HTTPException(404, "Profile not found")
    return public_profile(db, profile)
