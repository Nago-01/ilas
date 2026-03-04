from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import and_, select

from app.agents.adaptation import AdaptationAgent
from app.agents.pattern import PatternRecognitionAgent
from app.agents.performance import PerformanceTrackingAgent
from app.agents.tracking import TrackingAgent
from app.api.dependencies import CurrentUser, Session
from app.models.models import Checkin, DailyLog, PerformanceSnapshot, Plan, UserPattern
from app.services.email import email_service

router = APIRouter(prefix="/checkins", tags=["Check-ins"])


class CheckinRequest(BaseModel):
    week_number: int
    stress_level: int
    what_worked: str | None = None
    what_didnt_work: str | None = None


class CheckinResponse(BaseModel):
    id: UUID
    week_number: int
    stress_level: int
    what_worked: str | None
    what_didnt_work: str | None
    responded_at: datetime
    message: dict


@router.post("", response_model=CheckinResponse)
async def submit_checkin(
    request: CheckinRequest,
    current_user: CurrentUser,
    session: Session,
):
    result = await session.execute(
        select(Checkin).where(
            and_(
                Checkin.user_id == current_user.id,
                Checkin.week_number == request.week_number,
            )
        )
    )
    checkin = result.scalar_one_or_none()
    
    if not checkin:
        checkin = Checkin(
            user_id=current_user.id,
            week_number=request.week_number,
            sent_at=datetime.now(timezone.utc),
        )
        session.add(checkin)
    
    now = datetime.now(timezone.utc)
    checkin.responded_at = now
    checkin.stress_level = request.stress_level
    checkin.what_worked = request.what_worked
    checkin.what_didnt_work = request.what_didnt_work
    
    if checkin.sent_at:
        delay = (now - checkin.sent_at).total_seconds() / 3600
        checkin.delay_hours = delay
        
        if delay < 2:
            checkin.delay_category = "immediate"
        elif delay < 24:
            checkin.delay_category = "delayed"
        elif delay < 72:
            checkin.delay_category = "late"
        else:
            checkin.delay_category = "missed"
    
    plan_result = await session.execute(
        select(Plan).where(Plan.user_id == current_user.id, Plan.is_active == True)
    )
    plan = plan_result.scalar_one_or_none()

    if plan:
        week_start_date = plan.created_at.date() + timedelta(weeks=max(request.week_number - 1, 0))
        week_end_date = week_start_date + timedelta(days=6)
    else:
        week_end_date = now.date()
        week_start_date = week_end_date - timedelta(days=6)

    week_logs_result = await session.execute(
        select(DailyLog).where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date >= week_start_date,
                DailyLog.log_date <= week_end_date,
            )
        )
    )
    week_logs = week_logs_result.scalars().all()

    behavior_window_start = week_start_date - timedelta(days=56)
    recent_logs_result = await session.execute(
        select(DailyLog).where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date >= behavior_window_start,
                DailyLog.log_date <= week_end_date,
            )
        )
    )
    recent_logs = recent_logs_result.scalars().all()
    
    tracking_agent = TrackingAgent()
    tracking_output = await tracking_agent.execute({
        "user_id": str(current_user.id),
        "daily_logs": [
            {"hours_logged": log.hours_logged, "log_date": str(log.log_date)}
            for log in week_logs
        ],
        "baseline_plan": {
            "total_weekly_hours": plan.weekly_hours if plan else 7.5,
            "learning_days": plan.learning_days if plan else [],
        },
        "checkin_response": {
            "timestamp": now.isoformat(),
            "stress_level": request.stress_level,
            "what_worked": request.what_worked,
            "what_didnt_work": request.what_didnt_work,
        },
        "checkin_sent_at": checkin.sent_at.isoformat() if checkin.sent_at else now.isoformat(),
        "week_number": request.week_number,
    })
    
    history_result = await session.execute(
        select(PerformanceSnapshot)
        .where(PerformanceSnapshot.user_id == current_user.id)
        .order_by(PerformanceSnapshot.week_number.desc())
        .limit(8)
    )
    history = list(reversed(history_result.scalars().all()))

    checkin_history_result = await session.execute(
        select(Checkin)
        .where(
            and_(
                Checkin.user_id == current_user.id,
                Checkin.responded_at != None,
                Checkin.week_number != request.week_number,
            )
        )
        .order_by(Checkin.week_number.desc())
        .limit(8)
    )
    recent_checkins = checkin_history_result.scalars().all()
    stress_by_week = {
        checkin_item.week_number: checkin_item.stress_level
        for checkin_item in recent_checkins
        if checkin_item.stress_level is not None
    }
    planned_hours_reference = plan.weekly_hours if plan else 7.5

    performance_history = [
        {
            "week_number": snap.week_number,
            "completion_rate": snap.completion_rate or 0,
            "consistency_score": snap.consistency_score or 0,
            "stress_level": stress_by_week.get(snap.week_number, 5),
            "actual_hours": round(((snap.completion_rate or 0) / 100) * planned_hours_reference, 2),
            "trend": snap.trend,
        }
        for snap in history
    ]
    
    performance_agent = PerformanceTrackingAgent()
    performance_output = await performance_agent.execute({
        "user_id": str(current_user.id),
        "performance_history": performance_history,
        "current_week": {
            "completion_rate": tracking_output["tracking_summary"]["completion_rate"],
            "missed_goals_count": 1 if tracking_output["tracking_summary"]["completion_rate"] < 60 else 0,
            "stress_level": request.stress_level,
        },
    })
    
    pattern_agent = PatternRecognitionAgent()
    pattern_output = await pattern_agent.execute({
        "user_id": str(current_user.id),
        "performance_data": {
            "completion_rate": tracking_output["tracking_summary"]["completion_rate"],
            "consistency_score": tracking_output["tracking_summary"]["consistency_score"],
            "actual_hours": tracking_output["tracking_summary"]["total_actual_hours"],
            "planned_hours": tracking_output["tracking_summary"]["total_planned_hours"],
            "trend": performance_output["performance_trend"],
        },
        "stress_indicators": {
            "current_stress": request.stress_level,
            "missed_goals_count": 1 if tracking_output["tracking_summary"]["completion_rate"] < 60 else 0,
            "what_didnt_work": request.what_didnt_work,
        },
        "user_data": {
            "name": current_user.name,
        },
    })
    
    snapshot = PerformanceSnapshot(
        user_id=current_user.id,
        week_number=request.week_number,
        completion_rate=tracking_output["tracking_summary"]["completion_rate"],
        consistency_score=tracking_output["tracking_summary"]["consistency_score"],
        pattern=pattern_output["pattern_recognized"],
        burnout_score=performance_output["burnout_assessment"]["score"],
        trend=performance_output["performance_trend"],
    )
    session.add(snapshot)
    
    if plan:
        existing_patterns = {}
        patterns_result = await session.execute(
            select(UserPattern).where(UserPattern.user_id == current_user.id)
        )
        user_pattern = patterns_result.scalar_one_or_none()
        
        if user_pattern:
            existing_patterns = {
                "time_preferences": user_pattern.time_preferences or {},
                "day_energy_patterns": user_pattern.day_energy_patterns or {},
                "session_preferences": user_pattern.session_preferences or {},
                "learning_velocity": user_pattern.learning_velocity or {},
                "stress_triggers": user_pattern.stress_triggers or [],
                "recovery_patterns": user_pattern.recovery_patterns or {},
                "preferred_days": user_pattern.preferred_days or [],
                "avoided_days": user_pattern.avoided_days or [],
                "optimal_session_length": user_pattern.optimal_session_length,
            }
        
        daily_logs_data = [
            {
                "hours_logged": log.hours_logged,
                "log_date": str(log.log_date),
                "day_of_week": log.log_date.strftime("%A") if hasattr(log.log_date, "strftime") else None,
            }
            for log in recent_logs
        ]

        checkin_behavior_history = [
            {
                "week_number": request.week_number,
                "stress_level": request.stress_level,
                "delay_hours": checkin.delay_hours,
                "delay_category": checkin.delay_category,
            }
        ]
        checkin_behavior_history.extend([
            {
                "week_number": prior.week_number,
                "stress_level": prior.stress_level,
                "delay_hours": prior.delay_hours,
                "delay_category": prior.delay_category,
            }
            for prior in recent_checkins
        ])
        
        adaptation_agent = AdaptationAgent()
        adaptation_output = await adaptation_agent.execute({
            "user_id": str(current_user.id),
            "current_plan": {
                "weekly_hours": plan.weekly_hours,
                "daily_hours": plan.daily_hours,
                "learning_days": plan.learning_days,
            },
            "performance_data": {
                "actual_hours": tracking_output["tracking_summary"]["total_actual_hours"],
                "completion_rate": tracking_output["tracking_summary"]["completion_rate"],
                "trend": performance_output["performance_trend"],
            },
            "reflection_data": {
                "what_worked": request.what_worked,
                "what_didnt_work": request.what_didnt_work,
            },
            "burnout_status": {
                "risk_level": performance_output["burnout_assessment"]["risk_level"],
            },
            "performance_history": performance_history,
            "daily_logs": daily_logs_data,
            "checkin_behavior_history": checkin_behavior_history,
            "existing_patterns": existing_patterns,
        })
        
        plan.weekly_hours = adaptation_output["next_week_plan"]["weekly_hours"]
        plan.daily_hours = adaptation_output["next_week_plan"]["daily_hours"]
        plan.learning_days = adaptation_output["next_week_plan"]["learning_days"]
        
        if adaptation_output.get("learned_patterns"):
            learned = adaptation_output["learned_patterns"]
            
            if not user_pattern:
                user_pattern = UserPattern(
                    user_id=current_user.id,
                    time_preferences=learned.get("time_preferences", {}),
                    day_energy_patterns=learned.get("day_energy_patterns", {}),
                    session_preferences=learned.get("session_preferences", {}),
                    learning_velocity=learned.get("learning_velocity", {}),
                    stress_triggers=learned.get("stress_triggers", []),
                    recovery_patterns=learned.get("recovery_patterns", {}),
                    preferred_days=learned.get("preferred_days", []),
                    avoided_days=learned.get("avoided_days", []),
                    optimal_session_length=learned.get("optimal_session_length"),
                )
                session.add(user_pattern)
            else:
                user_pattern.time_preferences = learned.get("time_preferences", user_pattern.time_preferences)
                user_pattern.day_energy_patterns = learned.get("day_energy_patterns", user_pattern.day_energy_patterns)
                user_pattern.session_preferences = learned.get("session_preferences", user_pattern.session_preferences)
                user_pattern.learning_velocity = learned.get("learning_velocity", user_pattern.learning_velocity)
                user_pattern.stress_triggers = learned.get("stress_triggers", user_pattern.stress_triggers)
                user_pattern.recovery_patterns = learned.get("recovery_patterns", user_pattern.recovery_patterns)
                user_pattern.preferred_days = learned.get("preferred_days", user_pattern.preferred_days)
                user_pattern.avoided_days = learned.get("avoided_days", user_pattern.avoided_days)
                user_pattern.optimal_session_length = learned.get("optimal_session_length", user_pattern.optimal_session_length)
            
            if adaptation_output.get("agent_guidance"):
                user_pattern.agent_guidance = adaptation_output["agent_guidance"]
            
            if adaptation_output.get("reasoning_trace"):
                user_pattern.last_reasoning = adaptation_output["reasoning_trace"].get("decision")
            
            user_pattern.weeks_of_data = (user_pattern.weeks_of_data or 0) + 1
            user_pattern.confidence_score = min(1.0, (user_pattern.confidence_score or 0) + 0.1)
    
    await session.commit()
    await session.refresh(checkin)
    
    message = pattern_output["message_template"]
    
    if current_user.email:
        await email_service.send_weekly_summary(
            to_email=current_user.email,
            user_name=current_user.name,
            week_number=request.week_number,
            summary=tracking_output["tracking_summary"],
            message=message,
        )
    
    return CheckinResponse(
        id=checkin.id,
        week_number=checkin.week_number,
        stress_level=checkin.stress_level,
        what_worked=checkin.what_worked,
        what_didnt_work=checkin.what_didnt_work,
        responded_at=checkin.responded_at,
        message=message,
    )


@router.get("/pending")
async def get_pending_checkin(
    current_user: CurrentUser,
    session: Session,
):
    result = await session.execute(
        select(Plan).where(Plan.user_id == current_user.id, Plan.is_active == True)
    )
    plan = result.scalar_one_or_none()
    
    if not plan:
        raise HTTPException(status_code=404, detail="No active plan found")
    
    week_number = ((datetime.now(timezone.utc) - plan.created_at).days // 7) + 1
    
    checkin_result = await session.execute(
        select(Checkin).where(
            and_(
                Checkin.user_id == current_user.id,
                Checkin.week_number == week_number,
            )
        )
    )
    checkin = checkin_result.scalar_one_or_none()
    
    if checkin and checkin.responded_at:
        return {"pending": False, "week_number": week_number, "submitted": True}
    
    return {
        "pending": True,
        "week_number": week_number,
        "submitted": False,
        "questions": [
            "How stressed did you feel this week? (1-10)",
            "What worked well in your learning this week?",
            "What didn't work or felt challenging?",
        ],
    }


@router.get("/history")
async def get_checkin_history(
    current_user: CurrentUser,
    session: Session,
    limit: int = 10,
):
    result = await session.execute(
        select(Checkin)
        .where(Checkin.user_id == current_user.id)
        .order_by(Checkin.week_number.desc())
        .limit(limit)
    )
    checkins = result.scalars().all()
    
    return {
        "checkins": [
            {
                "id": str(c.id),
                "week_number": c.week_number,
                "stress_level": c.stress_level,
                "what_worked": c.what_worked,
                "what_didnt_work": c.what_didnt_work,
                "responded_at": c.responded_at.isoformat() if c.responded_at else None,
            }
            for c in checkins
        ]
    }
