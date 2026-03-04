from datetime import datetime, timedelta
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.core.config import get_agent_config


class SchedulerService:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.tracking_config = get_agent_config("tracking_agent")
    
    def start(self) -> None:
        checkin_day = self.tracking_config.get("check_in_day", "Sunday")
        checkin_time = self.tracking_config.get("check_in_time", "18:00")
        
        hour, minute = map(int, checkin_time.split(":"))
        
        day_map = {
            "monday": "mon", "tuesday": "tue", "wednesday": "wed",
            "thursday": "thu", "friday": "fri", "saturday": "sat", "sunday": "sun",
        }
        day_of_week = day_map.get(checkin_day.lower(), "sun")
        
        self.scheduler.add_job(
            self.send_weekly_checkins,
            CronTrigger(day_of_week=day_of_week, hour=hour, minute=minute),
            id="weekly_checkin",
            replace_existing=True,
        )
        
        self.scheduler.add_job(
            self.process_weekly_summaries,
            CronTrigger(day_of_week=day_of_week, hour=hour + 2, minute=0),
            id="weekly_summary",
            replace_existing=True,
        )
        
        self.scheduler.start()
    
    def shutdown(self) -> None:
        self.scheduler.shutdown()
    
    async def send_weekly_checkins(self) -> None:
        from app.core.database import async_session
        from app.models.models import Checkin, Plan
        from app.services.email import email_service
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        
        async with async_session() as session:
            result = await session.execute(
                select(Plan).where(Plan.is_active == True)
            )
            active_plans = result.scalars().all()
            
            for plan in active_plans:
                week_number = self.calculate_week_number(plan.created_at)
                
                checkin = Checkin(
                    user_id=plan.user_id,
                    week_number=week_number,
                    sent_at=datetime.utcnow(),
                )
                session.add(checkin)
                
                await email_service.send_checkin_email(
                    to_email=getattr(plan, "email", "user@example.com"),
                    user_name=getattr(plan, "name", "Learner"),
                    week_number=week_number,
                    questions=[
                        "How stressed did you feel this week? (1-10)",
                        "What worked well in your learning this week?",
                        "What didn't work or felt challenging?",
                    ],
                )
            
            await session.commit()
    
    async def process_weekly_summaries(self) -> None:
        pass
    
    def calculate_week_number(self, start_date: datetime) -> int:
        days_passed = (datetime.utcnow() - start_date).days
        return (days_passed // 7) + 1
    
    def add_job(self, func: Any, trigger: Any, job_id: str, **kwargs: Any) -> None:
        self.scheduler.add_job(func, trigger, id=job_id, **kwargs)
    
    def remove_job(self, job_id: str) -> None:
        self.scheduler.remove_job(job_id)


scheduler_service = SchedulerService()
