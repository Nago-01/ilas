from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select

from app.api.dependencies import CurrentAdmin, Session
from app.models.models import Checkin, DailyLog, PerformanceSnapshot, Plan, Profile, UserPattern

router = APIRouter(prefix="/admin", tags=["Admin"])


class UserSummary(BaseModel):
    id: str
    name: str
    email: str | None
    profile_type: str | None
    has_plan: bool
    total_hours: float
    checkins_count: int
    created_at: datetime


class SystemStats(BaseModel):
    total_users: int
    active_users_7d: int
    total_plans: int
    total_logs: int
    total_checkins: int
    avg_completion_rate: float
    avg_stress_level: float


class RecentActivity(BaseModel):
    type: str
    user_name: str
    user_email: str | None
    details: str
    timestamp: datetime


class UserDetail(BaseModel):
    id: str
    name: str
    email: str | None
    profile_type: str | None
    created_at: datetime
    plan: dict | None
    patterns: dict | None
    recent_logs: list
    recent_checkins: list


@router.get("/stats", response_model=SystemStats)
async def get_system_stats(session: Session, _current_admin: CurrentAdmin):
    total_users = await session.scalar(select(func.count()).select_from(Profile))
    
    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    active_users_7d = await session.scalar(
        select(func.count(func.distinct(DailyLog.user_id))).where(
            DailyLog.created_at >= seven_days_ago
        )
    )
    
    total_plans = await session.scalar(select(func.count()).select_from(Plan).where(Plan.is_active == True))
    total_logs = await session.scalar(select(func.count()).select_from(DailyLog))
    total_checkins = await session.scalar(select(func.count()).select_from(Checkin).where(Checkin.responded_at != None))
    
    avg_completion = await session.scalar(
        select(func.avg(PerformanceSnapshot.completion_rate)).where(
            PerformanceSnapshot.completion_rate != None
        )
    ) or 0
    
    avg_stress = await session.scalar(
        select(func.avg(Checkin.stress_level)).where(Checkin.stress_level != None)
    ) or 0
    
    return SystemStats(
        total_users=total_users or 0,
        active_users_7d=active_users_7d or 0,
        total_plans=total_plans or 0,
        total_logs=total_logs or 0,
        total_checkins=total_checkins or 0,
        avg_completion_rate=round(avg_completion, 2),
        avg_stress_level=round(avg_stress, 2),
    )


@router.get("/users", response_model=list[UserSummary])
async def get_all_users(
    session: Session,
    _current_admin: CurrentAdmin,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    search: str | None = None,
):
    offset = (page - 1) * limit
    
    query = select(Profile)
    if search:
        query = query.where(
            Profile.name.ilike(f"%{search}%") | Profile.email.ilike(f"%{search}%")
        )
    query = query.order_by(Profile.created_at.desc()).offset(offset).limit(limit)
    
    result = await session.execute(query)
    users = result.scalars().all()
    
    user_summaries = []
    for user in users:
        has_plan = await session.scalar(
            select(func.count()).select_from(Plan).where(
                Plan.user_id == user.id, Plan.is_active == True
            )
        )
        
        total_hours = await session.scalar(
            select(func.coalesce(func.sum(DailyLog.hours_logged), 0)).where(
                DailyLog.user_id == user.id
            )
        )
        
        checkins_count = await session.scalar(
            select(func.count()).select_from(Checkin).where(
                Checkin.user_id == user.id, Checkin.responded_at != None
            )
        )
        
        user_summaries.append(UserSummary(
            id=str(user.id),
            name=user.name,
            email=user.email,
            profile_type=user.profile_type,
            has_plan=bool(has_plan),
            total_hours=round(total_hours or 0, 2),
            checkins_count=checkins_count or 0,
            created_at=user.created_at,
        ))
    
    return user_summaries


@router.get("/users/{user_id}", response_model=UserDetail)
async def get_user_detail(user_id: UUID, session: Session, _current_admin: CurrentAdmin):
    user = await session.get(Profile, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    plan_result = await session.execute(
        select(Plan).where(Plan.user_id == user_id, Plan.is_active == True)
    )
    plan = plan_result.scalar_one_or_none()
    
    patterns_result = await session.execute(
        select(UserPattern).where(UserPattern.user_id == user_id)
    )
    patterns = patterns_result.scalar_one_or_none()
    
    logs_result = await session.execute(
        select(DailyLog)
        .where(DailyLog.user_id == user_id)
        .order_by(DailyLog.log_date.desc())
        .limit(10)
    )
    recent_logs = logs_result.scalars().all()
    
    checkins_result = await session.execute(
        select(Checkin)
        .where(Checkin.user_id == user_id)
        .order_by(Checkin.week_number.desc())
        .limit(5)
    )
    recent_checkins = checkins_result.scalars().all()
    
    return UserDetail(
        id=str(user.id),
        name=user.name,
        email=user.email,
        profile_type=user.profile_type,
        created_at=user.created_at,
        plan={
            "skills": plan.skills,
            "weekly_hours": plan.weekly_hours,
            "daily_hours": plan.daily_hours,
            "learning_days": plan.learning_days,
            "created_at": plan.created_at.isoformat() if plan else None,
        } if plan else None,
        patterns={
            "confidence_score": patterns.confidence_score,
            "weeks_of_data": patterns.weeks_of_data,
            "optimal_session_length": patterns.optimal_session_length,
            "preferred_days": patterns.preferred_days,
            "stress_triggers": patterns.stress_triggers,
        } if patterns else None,
        recent_logs=[
            {
                "date": str(log.log_date),
                "hours": log.hours_logged,
                "notes": log.notes,
            }
            for log in recent_logs
        ],
        recent_checkins=[
            {
                "week": c.week_number,
                "stress_level": c.stress_level,
                "what_worked": c.what_worked,
                "what_didnt_work": c.what_didnt_work,
            }
            for c in recent_checkins
        ],
    )


@router.get("/activity", response_model=list[RecentActivity])
async def get_recent_activity(
    session: Session,
    _current_admin: CurrentAdmin,
    limit: int = Query(20, ge=1, le=100),
):
    activities = []
    
    recent_logs = await session.execute(
        select(DailyLog, Profile)
        .join(Profile, DailyLog.user_id == Profile.id)
        .order_by(DailyLog.created_at.desc())
        .limit(10)
    )
    for log, profile in recent_logs.all():
        activities.append(RecentActivity(
            type="log",
            user_name=profile.name,
            user_email=profile.email,
            details=f"Logged {log.hours_logged} hours",
            timestamp=log.created_at,
        ))
    
    recent_checkins = await session.execute(
        select(Checkin, Profile)
        .join(Profile, Checkin.user_id == Profile.id)
        .where(Checkin.responded_at != None)
        .order_by(Checkin.responded_at.desc())
        .limit(10)
    )
    for checkin, profile in recent_checkins.all():
        activities.append(RecentActivity(
            type="checkin",
            user_name=profile.name,
            user_email=profile.email,
            details=f"Week {checkin.week_number} check-in (stress: {checkin.stress_level})",
            timestamp=checkin.responded_at,
        ))
    
    activities.sort(key=lambda x: x.timestamp, reverse=True)
    return activities[:limit]


@router.get("/patterns-distribution")
async def get_patterns_distribution(session: Session, _current_admin: CurrentAdmin):
    result = await session.execute(
        select(PerformanceSnapshot.pattern, func.count().label("count"))
        .where(PerformanceSnapshot.pattern != None)
        .group_by(PerformanceSnapshot.pattern)
    )
    
    distribution = {row.pattern: row.count for row in result.all()}
    
    total = sum(distribution.values())
    percentages = {k: round(v / total * 100, 1) if total > 0 else 0 for k, v in distribution.items()}
    
    return {
        "counts": distribution,
        "percentages": percentages,
        "total_snapshots": total,
    }


@router.get("/health")
async def admin_health_check(_current_admin: CurrentAdmin):
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
