from datetime import UTC, date, datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

ID = BigInteger().with_variant(Integer, "sqlite")


def now():
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("onboarding_mode IN ('developer', 'project')", name="ck_user_onboarding_mode"),
    )
    id: Mapped[int] = mapped_column(ID, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    token_version: Mapped[int] = mapped_column(Integer, default=0)
    onboarding_mode: Mapped[str] = mapped_column(String(20), default="developer")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Profile(Base):
    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint("visibility IN ('draft', 'published', 'hidden')", name="ck_profile_visibility"),
        CheckConstraint("work_format IN ('remote', 'hybrid', 'onsite')", name="ck_profile_work_format"),
        Index("ix_profiles_visibility_role_work_format", "visibility", "role_id", "work_format"),
    )
    id: Mapped[int] = mapped_column(ID, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    first_name: Mapped[str] = mapped_column(String(80), default="")
    last_name: Mapped[str] = mapped_column(String(80), default="")
    bio: Mapped[str] = mapped_column(Text, default="")
    birth_date: Mapped[date | None] = mapped_column(Date)
    github_url: Mapped[str | None] = mapped_column(String(300))
    experience: Mapped[str] = mapped_column(Text, default="")
    interests: Mapped[str] = mapped_column(Text, default="")
    role_id: Mapped[int | None] = mapped_column(ForeignKey("roles.id", ondelete="SET NULL"))
    visibility: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft")
    work_format: Mapped[str] = mapped_column(String(20), default="remote", server_default="remote")
    has_photo: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)


class ProfilePhoto(Base):
    __tablename__ = "profile_photos"
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True)
    image_data: Mapped[bytes] = mapped_column(LargeBinary)


class Role(Base):
    __tablename__ = "roles"
    __table_args__ = (Index("uq_roles_normalized_name", "normalized_name", unique=True),)
    id: Mapped[int] = mapped_column(ID, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    normalized_name: Mapped[str] = mapped_column(String(240))


class Skill(Base):
    __tablename__ = "skills"
    __table_args__ = (Index("uq_skills_normalized_name", "normalized_name", unique=True),)
    id: Mapped[int] = mapped_column(ID, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    normalized_name: Mapped[str] = mapped_column(String(240))


class ProfileSkill(Base):
    __tablename__ = "profile_skills"
    __table_args__ = (
        CheckConstraint("level BETWEEN 1 AND 5", name="ck_profile_skill_level"),
        Index("ix_profile_skills_skill_profile", "skill_id", "profile_id"),
    )
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="RESTRICT"), primary_key=True)
    level: Mapped[int] = mapped_column(Integer, default=1)


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'closed', 'blocked')", name="ck_project_status"),
        CheckConstraint("visibility IN ('draft', 'published', 'hidden')", name="ck_project_visibility"),
        CheckConstraint("kind IN ('project', 'company')", name="ck_project_kind"),
        CheckConstraint("work_format IN ('remote', 'hybrid', 'onsite')", name="ck_project_work_format"),
        CheckConstraint("commitment IN ('full_time', 'part_time', 'flexible')", name="ck_project_commitment"),
        UniqueConstraint("owner_id", name="uq_project_owner"),
        Index("ix_projects_catalog", "visibility", "status", "updated_at", "id"),
    )
    id: Mapped[int] = mapped_column(ID, primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="open", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now, onupdate=now, server_default=func.now()
    )
    visibility: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft")
    kind: Mapped[str] = mapped_column(String(20), default="project", server_default="project")
    work_format: Mapped[str] = mapped_column(String(20), default="remote", server_default="remote")
    commitment: Mapped[str] = mapped_column(String(20), default="flexible", server_default="flexible")
    website_url: Mapped[str | None] = mapped_column(String(300))
    logo_url: Mapped[str | None] = mapped_column(String(300))


class SavedProfile(Base):
    __tablename__ = "saved_profiles"
    __table_args__ = (Index("ix_saved_profiles_user_created", "user_id", "created_at"),)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    target_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SavedProject(Base):
    __tablename__ = "saved_projects"
    __table_args__ = (Index("ix_saved_projects_user_created", "user_id", "created_at"),)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ProjectSkill(Base):
    __tablename__ = "project_skills"
    __table_args__ = (
        CheckConstraint("weight BETWEEN 1 AND 5", name="ck_project_skill_weight"),
        Index("ix_project_skills_skill_project", "skill_id", "project_id"),
    )
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="RESTRICT"), primary_key=True)
    weight: Mapped[int] = mapped_column(Integer, default=1)


class ProjectRole(Base):
    __tablename__ = "project_roles"
    __table_args__ = (Index("ix_project_roles_role_project", "role_id", "project_id"),)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="RESTRICT"), primary_key=True)


class Swipe(Base):
    __tablename__ = "swipes"
    __table_args__ = (
        UniqueConstraint("project_id", "candidate_id", "direction", name="uq_swipe_direction"),
        Index("ix_swipes_candidate_direction_project", "candidate_id", "direction", "project_id"),
        CheckConstraint(
            "direction IN ('student_to_project', 'project_to_student')", name="ck_swipe_direction"
        ),
        CheckConstraint("decision IN ('like', 'pass')", name="ck_swipe_decision"),
    )
    id: Mapped[int] = mapped_column(ID, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    direction: Mapped[str] = mapped_column(String(30))
    decision: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (UniqueConstraint("project_id", "candidate_id", name="uq_match_pair"),)
    id: Mapped[int] = mapped_column(ID, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (Index("ix_project_members_user_project", "user_id", "project_id"),)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint("type IN ('match_created', 'project_joined')", name="ck_notification_type"),
        UniqueConstraint("event_key", name="uq_notification_event_key"),
        Index("ix_notifications_recipient_created", "recipient_id", "created_at"),
        Index("ix_notifications_recipient_read", "recipient_id", "read_at"),
    )
    id: Mapped[int] = mapped_column(ID, primary_key=True)
    recipient_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(30))
    payload: Mapped[dict[str, int | str]] = mapped_column(JSON)
    event_key: Mapped[str] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class EmailCode(Base):
    __tablename__ = "email_codes"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    purpose: Mapped[str] = mapped_column(String(20), primary_key=True)
    digest: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[int] = mapped_column(BigInteger)
    attempts: Mapped[int] = mapped_column(Integer, default=0)


class RefreshSession(Base):
    __tablename__ = "refresh_sessions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[int] = mapped_column(BigInteger)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revocation_reason: Mapped[str | None] = mapped_column(String(50))
    user_agent: Mapped[str | None] = mapped_column(String(300))
    client_ip_hash: Mapped[str | None] = mapped_column(String(64))
