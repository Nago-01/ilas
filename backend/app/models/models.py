from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Profile(Base, TimestampMixin):
    __tablename__ = "profiles"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    profile_type: Mapped[str | None] = mapped_column(String(50))
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    category: Mapped[str | None] = mapped_column(String(50))


class Plan(Base, TimestampMixin):
    __tablename__ = "plans"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    skills: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    weekly_hours: Mapped[float] = mapped_column(Float, nullable=False)
    daily_hours: Mapped[float] = mapped_column(Float, nullable=False)
    learning_days: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    validation_status: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class DailyLog(Base):
    __tablename__ = "daily_logs"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    log_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    hours_logged: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Checkin(Base):
    __tablename__ = "checkins"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delay_hours: Mapped[float | None] = mapped_column(Float)
    delay_category: Mapped[str | None] = mapped_column(String(20))
    stress_level: Mapped[int | None] = mapped_column(Integer)
    what_worked: Mapped[str | None] = mapped_column(Text)
    what_didnt_work: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PerformanceSnapshot(Base):
    __tablename__ = "performance_snapshots"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    week_number: Mapped[int] = mapped_column(Integer, nullable=False)
    completion_rate: Mapped[float | None] = mapped_column(Float)
    consistency_score: Mapped[float | None] = mapped_column(Float)
    pattern: Mapped[str | None] = mapped_column(String(30))
    burnout_score: Mapped[int | None] = mapped_column(Integer)
    trend: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PlanHistory(Base):
    __tablename__ = "plan_history"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    plan_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    adjustment_type: Mapped[str | None] = mapped_column(String(50))
    previous_weekly_hours: Mapped[float | None] = mapped_column(Float)
    new_weekly_hours: Mapped[float | None] = mapped_column(Float)
    rationale: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UserPattern(Base, TimestampMixin):
    __tablename__ = "user_patterns"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True, unique=True)
    
    time_preferences: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    day_energy_patterns: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    session_preferences: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    learning_velocity: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    stress_triggers: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    recovery_patterns: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    
    learned_capacity_hours: Mapped[float | None] = mapped_column(Float)
    optimal_session_length: Mapped[float | None] = mapped_column(Float)
    preferred_days: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    avoided_days: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    
    agent_guidance: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    weeks_of_data: Mapped[int] = mapped_column(Integer, default=0)
    last_reasoning: Mapped[str | None] = mapped_column(Text)
