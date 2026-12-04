from fastapi import APIRouter, Query
from sqlalchemy import select

from app import schemas as s
from app.api.deps import Db, VerifiedUser
from app.api.projects import accessible_project
from app.models import Profile, ProfileSkill, Project, ProjectMember, ProjectRole, ProjectSkill, Swipe, User
from app.services.scoring import cosine
from app.services.views import profile_for, project_views, public_profiles

router = APIRouter(tags=["Recommendations"])


def user_vectors(db, profile_ids_query):
    vectors = {}
    for profile_id, skill_id, level in db.execute(
        select(ProfileSkill.profile_id, ProfileSkill.skill_id, ProfileSkill.level).where(
            ProfileSkill.profile_id.in_(profile_ids_query)
        )
    ):
        vectors.setdefault(profile_id, {})[skill_id] = level
    return vectors


def project_vectors(db, project_ids_query):
    vectors = {}
    for project_id, skill_id, weight in db.execute(
        select(ProjectSkill.project_id, ProjectSkill.skill_id, ProjectSkill.weight).where(
            ProjectSkill.project_id.in_(project_ids_query)
        )
    ):
        vectors.setdefault(project_id, {})[skill_id] = weight
    return vectors


@router.get("/recommendations/projects", response_model=list[s.ProjectScore])
def recommend_projects(
    user: VerifiedUser,
    db: Db,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    role_id: int | None = Query(None, gt=0),
    skill_id: int | None = Query(None, gt=0),
    work_format: str | None = Query(None, pattern="^(remote|hybrid|onsite)$"),
):
    profile_id = profile_for(db, user.id).id
    vector = user_vectors(db, select(Profile.id).where(Profile.id == profile_id)).get(profile_id, {})
    swiped = select(Swipe.project_id).where(
        Swipe.candidate_id == user.id, Swipe.direction == "student_to_project"
    )
    memberships = select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)
    query = select(Project).where(
        Project.status == "open",
        Project.visibility == "published",
        Project.owner_id != user.id,
        Project.id.not_in(swiped),
        Project.id.not_in(memberships),
    )
    if role_id:
        query = query.where(
            Project.id.in_(select(ProjectRole.project_id).where(ProjectRole.role_id == role_id))
        )
    if skill_id:
        query = query.where(
            Project.id.in_(select(ProjectSkill.project_id).where(ProjectSkill.skill_id == skill_id))
        )
    if work_format:
        query = query.where(Project.work_format == work_format)
    projects = list(db.scalars(query))
    vectors = project_vectors(db, query.with_only_columns(Project.id)) if projects else {}
    ranked = []
    for project in projects:
        requirements = vectors.get(project.id, {})
        ranked.append((cosine(vector, requirements), project, sorted(vector.keys() & requirements.keys())))
    ranked.sort(key=lambda x: (-x[0], x[1].id))
    page = ranked[offset : offset + limit]
    views = project_views(db, [project for _, project, _ in page])
    return [
        s.ProjectScore(project=view, score=round(score, 6), matched_skill_ids=matched)
        for (score, _, matched), view in zip(page, views, strict=True)
    ]


@router.get("/projects/{project_id}/recommendations/candidates", response_model=list[s.CandidateScore])
def recommend_candidates(
    project_id: int,
    user: VerifiedUser,
    db: Db,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    role_id: int | None = Query(None, gt=0),
    skill_id: int | None = Query(None, gt=0),
    work_format: str | None = Query(None, pattern="^(remote|hybrid|onsite)$"),
):
    accessible_project(db, project_id, user, owner=True)
    requirements = project_vectors(db, select(Project.id).where(Project.id == project_id)).get(project_id, {})
    swiped = select(Swipe.candidate_id).where(
        Swipe.project_id == project_id, Swipe.direction == "project_to_student"
    )
    members = select(ProjectMember.user_id).where(ProjectMember.project_id == project_id)
    query = (
        select(Profile)
        .join(User)
        .where(
            User.is_active.is_(True),
            User.is_verified.is_(True),
            User.id != user.id,
            Profile.visibility == "published",
            User.id.not_in(swiped),
            User.id.not_in(members),
        )
    )
    if role_id:
        query = query.where(Profile.role_id == role_id)
    if skill_id:
        query = query.where(
            Profile.id.in_(select(ProfileSkill.profile_id).where(ProfileSkill.skill_id == skill_id))
        )
    if work_format:
        query = query.where(Profile.work_format == work_format)
    profiles = list(db.scalars(query))
    vectors = user_vectors(db, query.with_only_columns(Profile.id)) if profiles else {}
    ranked = []
    for profile in profiles:
        vector = vectors.get(profile.id, {})
        ranked.append((cosine(vector, requirements), profile, sorted(vector.keys() & requirements.keys())))
    ranked.sort(key=lambda x: (-x[0], x[1].user_id))
    page = ranked[offset : offset + limit]
    views = public_profiles(db, [profile for _, profile, _ in page])
    return [
        s.CandidateScore(profile=view, score=round(score, 6), matched_skill_ids=matched)
        for (score, _, matched), view in zip(page, views, strict=True)
    ]
