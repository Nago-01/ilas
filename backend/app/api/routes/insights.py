from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import CurrentUser, Session
from app.models.models import Checkin, DailyLog, PerformanceSnapshot, Plan, UserPattern

router = APIRouter(prefix="/insights", tags=["Insights & Dashboard"])


@router.get("/dashboard")
async def get_dashboard(
    current_user: CurrentUser,
    session: Session,
):
    plan_result = await session.execute(
        select(Plan).where(Plan.user_id == current_user.id, Plan.is_active == True)
    )
    plan = plan_result.scalar_one_or_none()
    
    if not plan:
        return {
            "has_plan": False,
            "message": "Complete onboarding to see your dashboard",
        }
    
    week_start = date.today() - timedelta(days=date.today().weekday())
    week_end = week_start + timedelta(days=6)
    
    logs_result = await session.execute(
        select(DailyLog).where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date >= week_start,
                DailyLog.log_date <= week_end,
            )
        )
    )
    week_logs = logs_result.scalars().all()
    
    total_hours = sum(log.hours_logged for log in week_logs)
    days_active = len([log for log in week_logs if log.hours_logged > 0])
    completion_rate = (total_hours / plan.weekly_hours * 100) if plan.weekly_hours > 0 else 0
    
    week_number = ((datetime.now(timezone.utc) - plan.created_at).days // 7) + 1
    
    snapshot_result = await session.execute(
        select(PerformanceSnapshot)
        .where(PerformanceSnapshot.user_id == current_user.id)
        .order_by(PerformanceSnapshot.week_number.desc())
        .limit(4)
    )
    recent_snapshots = snapshot_result.scalars().all()
    
    trend_data = [
        {
            "week": snap.week_number,
            "completion_rate": snap.completion_rate,
            "pattern": snap.pattern,
        }
        for snap in reversed(recent_snapshots)
    ]
    
    last_checkin_result = await session.execute(
        select(Checkin)
        .where(Checkin.user_id == current_user.id)
        .order_by(Checkin.week_number.desc())
        .limit(1)
    )
    last_checkin = last_checkin_result.scalar_one_or_none()
    
    return {
        "has_plan": True,
        "current_week": {
            "week_number": week_number,
            "total_hours": round(total_hours, 2),
            "planned_hours": plan.weekly_hours,
            "completion_rate": round(completion_rate, 2),
            "days_active": days_active,
            "planned_days": len(plan.learning_days),
        },
        "plan": {
            "skills": plan.skills,
            "weekly_hours": plan.weekly_hours,
            "daily_hours": plan.daily_hours,
            "learning_days": plan.learning_days,
        },
        "trend": trend_data,
        "last_checkin": {
            "week_number": last_checkin.week_number if last_checkin else None,
            "stress_level": last_checkin.stress_level if last_checkin else None,
            "pattern": recent_snapshots[0].pattern if recent_snapshots else None,
        } if last_checkin else None,
    }


@router.get("/weekly-progress")
async def get_weekly_progress(
    current_user: CurrentUser,
    session: Session,
    weeks: int = 8,
):
    plan_result = await session.execute(
        select(Plan).where(Plan.user_id == current_user.id, Plan.is_active == True)
    )
    plan = plan_result.scalar_one_or_none()
    
    if not plan:
        return {"weeks": []}
    
    start_date = date.today() - timedelta(weeks=weeks)
    
    logs_result = await session.execute(
        select(DailyLog)
        .where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date >= start_date,
            )
        )
        .order_by(DailyLog.log_date)
    )
    logs = logs_result.scalars().all()
    
    weekly_data = {}
    for log in logs:
        week_start = log.log_date - timedelta(days=log.log_date.weekday())
        if week_start not in weekly_data:
            weekly_data[week_start] = {"hours": 0, "days": set()}
        weekly_data[week_start]["hours"] += log.hours_logged
        weekly_data[week_start]["days"].add(log.log_date)
    
    result = []
    for i in range(weeks):
        week_start = (date.today() - timedelta(days=date.today().weekday())) - timedelta(weeks=weeks - 1 - i)
        week_data = weekly_data.get(week_start, {"hours": 0, "days": set()})
        
        result.append({
            "week_start": week_start.isoformat(),
            "hours_logged": round(week_data["hours"], 2),
            "days_active": len(week_data["days"]),
            "planned_hours": plan.weekly_hours,
        })
    
    return {"weeks": result}


@router.get("/patterns")
async def get_patterns(
    current_user: CurrentUser,
    session: Session,
):
    snapshot_result = await session.execute(
        select(PerformanceSnapshot)
        .where(PerformanceSnapshot.user_id == current_user.id)
        .order_by(PerformanceSnapshot.week_number.desc())
        .limit(12)
    )
    snapshots = snapshot_result.scalars().all()
    
    if not snapshots:
        return {"patterns": [], "insights": []}
    
    patterns_count = {}
    for snap in snapshots:
        pattern = snap.pattern or "unknown"
        patterns_count[pattern] = patterns_count.get(pattern, 0) + 1
    
    avg_completion = sum(s.completion_rate or 0 for s in snapshots) / len(snapshots)
    avg_burnout = sum(s.burnout_score or 0 for s in snapshots) / len(snapshots)
    
    insights = []
    
    most_common_pattern = max(patterns_count, key=patterns_count.get)
    if most_common_pattern == "stable":
        insights.append("You've been consistently meeting your learning goals. Great job!")
    elif most_common_pattern == "overworking":
        insights.append("You tend to push yourself hard. Remember to pace yourself.")
    elif most_common_pattern == "struggling":
        insights.append("Consider reducing your weekly goals to build sustainable habits.")
    
    if avg_burnout > 50:
        insights.append("Your burnout indicators have been elevated. Consider lighter sessions.")
    
    if avg_completion > 110:
        insights.append("You might be ready to increase your weekly commitment if desired.")
    
    return {
        "patterns": patterns_count,
        "averages": {
            "completion_rate": round(avg_completion, 2),
            "burnout_score": round(avg_burnout, 2),
        },
        "insights": insights,
    }


@router.get("/streak")
async def get_streak(
    current_user: CurrentUser,
    session: Session,
):
    logs_result = await session.execute(
        select(DailyLog)
        .where(DailyLog.user_id == current_user.id)
        .order_by(DailyLog.log_date.desc())
    )
    logs = logs_result.scalars().all()
    
    if not logs:
        return {"current_streak": 0, "longest_streak": 0, "total_days_logged": 0}
    
    log_dates = sorted(set(log.log_date for log in logs), reverse=True)
    
    current_streak = 0
    today = date.today()
    
    for i, log_date in enumerate(log_dates):
        expected = today - timedelta(days=i)
        if log_date == expected and any(
            log.log_date == log_date and log.hours_logged > 0 for log in logs
        ):
            current_streak += 1
        else:
            break
    
    longest_streak = 0
    temp_streak = 0
    prev_date = None
    
    for log_date in sorted(log_dates):
        logs_on_day = [log for log in logs if log.log_date == log_date and log.hours_logged > 0]
        if logs_on_day:
            if prev_date and (log_date - prev_date).days == 1:
                temp_streak += 1
            else:
                temp_streak = 1
            longest_streak = max(longest_streak, temp_streak)
            prev_date = log_date
    
    return {
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "total_days_logged": len(log_dates),
    }


@router.get("/learned-patterns")
async def get_learned_patterns(
    current_user: CurrentUser,
    session: Session,
):
    patterns_result = await session.execute(
        select(UserPattern).where(UserPattern.user_id == current_user.id)
    )
    user_pattern = patterns_result.scalar_one_or_none()
    
    if not user_pattern:
        return {
            "has_patterns": False,
            "message": "Complete a few weekly check-ins to learn your patterns",
            "confidence_score": 0.0,
            "weeks_of_data": 0,
        }
    
    return {
        "has_patterns": True,
        "confidence_score": user_pattern.confidence_score or 0.0,
        "weeks_of_data": user_pattern.weeks_of_data or 0,
        "patterns": {
            "time_preferences": user_pattern.time_preferences or {},
            "day_energy_patterns": user_pattern.day_energy_patterns or {},
            "session_preferences": user_pattern.session_preferences or {},
            "learning_velocity": user_pattern.learning_velocity or {},
            "stress_triggers": user_pattern.stress_triggers or [],
            "recovery_patterns": user_pattern.recovery_patterns or {},
            "preferred_days": user_pattern.preferred_days or [],
            "avoided_days": user_pattern.avoided_days or [],
            "optimal_session_length": user_pattern.optimal_session_length,
        },
        "agent_guidance": user_pattern.agent_guidance or {},
        "last_reasoning": user_pattern.last_reasoning,
        "learned_capacity_hours": user_pattern.learned_capacity_hours,
    }


@router.get("/agent-guidance")
async def get_agent_guidance(
    current_user: CurrentUser,
    session: Session,
):
    patterns_result = await session.execute(
        select(UserPattern).where(UserPattern.user_id == current_user.id)
    )
    user_pattern = patterns_result.scalar_one_or_none()
    
    if not user_pattern or not user_pattern.agent_guidance:
        return {
            "has_guidance": False,
            "message": "Agent guidance will be generated after your first check-in",
        }
    
    guidance = user_pattern.agent_guidance
    
    return {
        "has_guidance": True,
        "pattern_agent_hints": guidance.get("pattern_agent_hints", {}),
        "performance_agent_adjustments": guidance.get("performance_agent_adjustments", {}),
        "response_tone_recommendation": guidance.get("response_tone_recommendation", "neutral"),
        "focus_areas": guidance.get("focus_areas", []),
        "avoid_topics": guidance.get("avoid_topics", []),
    }
