from datetime import date, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.tracking import TrackingAgent
from app.api.dependencies import CurrentUser, Session
from app.models.models import DailyLog, Plan
from app.schemas.schemas import DailyLogInput, DailyLogOutput

router = APIRouter(prefix="/logs", tags=["Daily Logs"])


class LogRequest(BaseModel):
    log_date: date
    hours_logged: float
    notes: str | None = None


class LogSummary(BaseModel):
    total_hours: float
    days_logged: int
    average_hours: float
    logs: list[DailyLogOutput]


@router.post("", response_model=DailyLogOutput)
async def create_log(
    request: LogRequest,
    current_user: CurrentUser,
    session: Session,
):
    result = await session.execute(
        select(DailyLog).where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date == request.log_date,
            )
        )
    )
    existing_log = result.scalar_one_or_none()
    
    if existing_log:
        existing_log.hours_logged = request.hours_logged
        existing_log.notes = request.notes
        await session.commit()
        await session.refresh(existing_log)
        
        return DailyLogOutput(
            id=existing_log.id,
            user_id=existing_log.user_id,
            log_date=existing_log.log_date,
            hours_logged=existing_log.hours_logged,
            notes=existing_log.notes,
            created_at=existing_log.created_at,
        )
    
    log = DailyLog(
        user_id=current_user.id,
        log_date=request.log_date,
        hours_logged=request.hours_logged,
        notes=request.notes,
    )
    
    session.add(log)
    await session.commit()
    await session.refresh(log)
    
    return DailyLogOutput(
        id=log.id,
        user_id=log.user_id,
        log_date=log.log_date,
        hours_logged=log.hours_logged,
        notes=log.notes,
        created_at=log.created_at,
    )


@router.get("", response_model=LogSummary)
async def get_logs(
    current_user: CurrentUser,
    session: Session,
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
):
    if not start_date:
        start_date = date.today() - timedelta(days=7)
    if not end_date:
        end_date = date.today()
    
    result = await session.execute(
        select(DailyLog)
        .where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date >= start_date,
                DailyLog.log_date <= end_date,
            )
        )
        .order_by(DailyLog.log_date.desc())
    )
    logs = result.scalars().all()
    
    total_hours = sum(log.hours_logged for log in logs)
    days_logged = len([log for log in logs if log.hours_logged > 0])
    average_hours = total_hours / days_logged if days_logged > 0 else 0
    
    return LogSummary(
        total_hours=round(total_hours, 2),
        days_logged=days_logged,
        average_hours=round(average_hours, 2),
        logs=[
            DailyLogOutput(
                id=log.id,
                user_id=log.user_id,
                log_date=log.log_date,
                hours_logged=log.hours_logged,
                notes=log.notes,
                created_at=log.created_at,
            )
            for log in logs
        ],
    )


@router.get("/today", response_model=DailyLogOutput | None)
async def get_today_log(
    current_user: CurrentUser,
    session: Session,
):
    result = await session.execute(
        select(DailyLog).where(
            and_(
                DailyLog.user_id == current_user.id,
                DailyLog.log_date == date.today(),
            )
        )
    )
    log = result.scalar_one_or_none()
    
    if not log:
        return None
    
    return DailyLogOutput(
        id=log.id,
        user_id=log.user_id,
        log_date=log.log_date,
        hours_logged=log.hours_logged,
        notes=log.notes,
        created_at=log.created_at,
    )


@router.delete("/{log_id}")
async def delete_log(
    log_id: UUID,
    current_user: CurrentUser,
    session: Session,
):
    result = await session.execute(
        select(DailyLog).where(
            and_(
                DailyLog.id == log_id,
                DailyLog.user_id == current_user.id,
            )
        )
    )
    log = result.scalar_one_or_none()
    
    if not log:
        raise HTTPException(status_code=404, detail="Log not found")
    
    await session.delete(log)
    await session.commit()
    
    return {"message": "Log deleted successfully"}
