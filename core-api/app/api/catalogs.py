from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app import schemas as s
from app.api.deps import AdminUser, Db, VerifiedUser
from app.core.limits import limit as enforce_limit
from app.models import Role, Skill

router = APIRouter(tags=["Catalogs"])


def normalize_skill_name(name: str) -> str:
    return name.strip().casefold()


def save_item(db, model, data, item_id=None):
    item = db.get(model, item_id) if item_id else model()
    if item is None:
        raise HTTPException(404, "Item not found")
    name = data.name.strip()
    if model is Skill:
        existing = db.scalar(select(Skill).where(Skill.normalized_name == normalize_skill_name(name)))
    else:
        existing = db.scalar(select(model).where(func.lower(model.name) == name.lower()))
    if existing and existing.id != item_id:
        raise HTTPException(409, "Name already exists")
    item.name = name
    if model is Skill:
        item.normalized_name = normalize_skill_name(name)
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Name already exists") from None
    return item


@router.get("/skills", response_model=list[s.CatalogRead])
def skills(
    db: Db,
    q: str = Query("", max_length=80),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    normalized_query = normalize_skill_name(q)
    return list(
        db.scalars(
            select(Skill)
            .where(Skill.normalized_name.contains(normalized_query, autoescape=True))
            .order_by(Skill.id)
            .offset(offset)
            .limit(limit)
        )
    )


@router.post("/skills", response_model=s.CatalogRead)
def create_skill_for_user(data: s.CatalogInput, user: VerifiedUser, db: Db, request: Request):
    name = data.name.strip()
    normalized_name = normalize_skill_name(name)
    address = request.client.host if request.client else "unknown"
    enforce_limit(f"skills:create:user:{user.id}", 20, 3600)
    enforce_limit(f"skills:create:ip:{address}", 60, 3600)

    item = db.scalar(select(Skill).where(Skill.normalized_name == normalized_name))
    if item:
        return item

    item = Skill(name=name, normalized_name=normalized_name)
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        item = db.scalar(select(Skill).where(Skill.normalized_name == normalized_name))
        if item is None:
            raise
        return item
    db.refresh(item)
    return item


@router.get("/roles", response_model=list[s.CatalogRead])
def roles(db: Db, offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100)):
    return list(db.scalars(select(Role).order_by(Role.id).offset(offset).limit(limit)))


@router.post("/admin/skills", response_model=s.CatalogRead, status_code=201)
def create_skill(data: s.CatalogInput, admin: AdminUser, db: Db):
    return save_item(db, Skill, data)


@router.patch("/admin/skills/{item_id}", response_model=s.CatalogRead)
def edit_skill(item_id: int, data: s.CatalogInput, admin: AdminUser, db: Db):
    return save_item(db, Skill, data, item_id)


@router.post("/admin/roles", response_model=s.CatalogRead, status_code=201)
def create_role(data: s.CatalogInput, admin: AdminUser, db: Db):
    return save_item(db, Role, data)


@router.patch("/admin/roles/{item_id}", response_model=s.CatalogRead)
def edit_role(item_id: int, data: s.CatalogInput, admin: AdminUser, db: Db):
    return save_item(db, Role, data, item_id)
