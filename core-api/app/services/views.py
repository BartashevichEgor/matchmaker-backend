from collections import defaultdict
from collections.abc import Sequence

from fastapi import HTTPException
from sqlalchemy import select

from app import schemas as s
from app.models import (
    Match,
    Profile,
    ProfileSkill,
    Project,
    ProjectMember,
    ProjectRole,
    ProjectSkill,
    Role,
    User,
)


def profile_for(db, user_id):
    profile = db.scalar(select(Profile).where(Profile.user_id == user_id))
    if not profile:
        raise HTTPException(404, "Profile not found")
    return profile


def profile_view(db, profile):
    return profile_views(db, [profile])[0]


def profile_views(db, profiles: Sequence[Profile]) -> list[s.ProfileRead]:
    if not profiles:
        return []
    user_ids = {profile.user_id for profile in profiles}
    users = {user.id: user for user in db.scalars(select(User).where(User.id.in_(user_ids)))}
    skills_by_profile = defaultdict(list)
    for skill in db.scalars(
        select(ProfileSkill)
        .where(ProfileSkill.profile_id.in_([profile.id for profile in profiles]))
        .order_by(ProfileSkill.profile_id, ProfileSkill.skill_id)
    ):
        skills_by_profile[skill.profile_id].append(s.SkillLevel(skill_id=skill.skill_id, level=skill.level))

    views = []
    for profile in profiles:
        user = users.get(profile.user_id)
        if not user:
            raise HTTPException(404, "Profile not found")
        values = {c.name: getattr(profile, c.name) for c in Profile.__table__.columns}
        values["username"] = user.username
        values["skills"] = skills_by_profile[profile.id]
        views.append(s.ProfileRead(**values))
    return views


def public_profile(db, profile):
    return public_profiles(db, [profile])[0]


def public_profiles(db, profiles: Sequence[Profile]) -> list[s.PublicProfile]:
    return [
        s.PublicProfile(
            **view.model_dump(exclude={"id", "birth_date", "has_photo"}),
            avatar_url=f"/profiles/{profile.user_id}/avatar" if profile.has_photo else None,
        )
        for profile, view in zip(profiles, profile_views(db, profiles), strict=True)
    ]


def project_view(db, project):
    return project_views(db, [project])[0]


def project_views(db, projects: Sequence[Project]) -> list[s.ProjectRead]:
    if not projects:
        return []
    project_ids = [project.id for project in projects]
    skills_by_project = defaultdict(list)
    for skill in db.scalars(
        select(ProjectSkill)
        .where(ProjectSkill.project_id.in_(project_ids))
        .order_by(ProjectSkill.project_id, ProjectSkill.skill_id)
    ):
        skills_by_project[skill.project_id].append(
            s.SkillWeight(skill_id=skill.skill_id, weight=skill.weight)
        )
    roles_by_project = defaultdict(list)
    for project_id, role_id in db.execute(
        select(ProjectRole.project_id, ProjectRole.role_id).where(ProjectRole.project_id.in_(project_ids))
    ):
        roles_by_project[project_id].append(role_id)

    return [
        s.ProjectRead(
            id=project.id,
            owner_id=project.owner_id,
            title=project.title,
            description=project.description,
            status=project.status,
            created_at=project.created_at,
            kind=project.kind,
            work_format=project.work_format,
            commitment=project.commitment,
            website_url=project.website_url,
            logo_url=project.logo_url,
            visibility=project.visibility,
            updated_at=project.updated_at,
            skills=skills_by_project[project.id],
            role_ids=roles_by_project[project.id],
        )
        for project in projects
    ]


def match_views(db, matches):
    if not matches:
        return []
    rows = db.execute(
        select(Match, Project, Profile, User, Role, ProjectMember.user_id)
        .join(Project, Project.id == Match.project_id)
        .join(User, User.id == Match.candidate_id)
        .outerjoin(Profile, Profile.user_id == User.id)
        .outerjoin(Role, Role.id == Profile.role_id)
        .outerjoin(
            ProjectMember,
            (ProjectMember.project_id == Match.project_id) & (ProjectMember.user_id == Match.candidate_id),
        )
        .where(Match.id.in_([match.id for match in matches]))
    ).all()
    views = {}
    for match, project, profile, user, role, member_user_id in rows:
        candidate_joined = member_user_id is not None
        display_name = (
            " ".join(
                value
                for value in (profile.first_name if profile else "", profile.last_name if profile else "")
                if value
            ).strip()
            or user.username
        )
        views[match.id] = s.MatchRead(
            id=match.id,
            project_id=project.id,
            candidate_id=user.id,
            candidate_joined=candidate_joined,
            candidate_can_join=(
                not candidate_joined and project.status == "open" and project.visibility == "published"
            ),
            created_at=match.created_at,
            room_key=f"match:{match.id}",
            project=s.MatchProjectSummary(
                id=project.id,
                title=project.title,
                owner_id=project.owner_id,
                kind=project.kind,
            ),
            candidate=s.MatchCandidateSummary(
                user_id=user.id,
                display_name=display_name,
                headline=role.name if role else None,
                avatar_url=f"/profiles/{user.id}/avatar" if profile and profile.has_photo else None,
            ),
        )
    if len(views) != len(matches):
        raise HTTPException(404, "Match not found")
    return [views[match.id] for match in matches]


def match_view(db, match):
    return match_views(db, [match])[0]


def ensure_ids(db, model, ids):
    if ids and len(list(db.scalars(select(model.id).where(model.id.in_(ids))))) != len(set(ids)):
        raise HTTPException(422, f"Unknown {model.__tablename__} ID")
