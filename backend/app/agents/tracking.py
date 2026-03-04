from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from app.agents.base import BaseAgent
from app.core.config import get_agent_config
from app.schemas.schemas import (
    CheckinTracking,
    TrackingOutput,
    TrackingSummary,
)


class TrackingAgent(BaseAgent):
    name = "Tracking Agent"
    description = "Collects time-based logs, sends check-in requests, and tracks response patterns"
    
    def __init__(self):
        config = get_agent_config("tracking_agent")
        super().__init__(config)
    
    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.validate_input(input_data, ["user_id"])
        
        user_id = input_data.get("user_id")
        daily_logs = input_data.get("daily_logs", [])
        baseline_plan = input_data.get("baseline_plan", {})
        checkin_response = input_data.get("checkin_response")
        checkin_sent_at = input_data.get("checkin_sent_at")
        week_number = input_data.get("week_number", 1)
        
        summary = self.aggregate_logs(daily_logs, baseline_plan)
        
        tracking = self.track_response_pattern(checkin_response, checkin_sent_at)
        
        checkin_tracking = CheckinTracking(
            checkin_sent_at=datetime.fromisoformat(checkin_sent_at) if isinstance(checkin_sent_at, str) else checkin_sent_at or datetime.utcnow(),
            response_received_at=datetime.fromisoformat(checkin_response.get("timestamp")) if checkin_response and isinstance(checkin_response.get("timestamp"), str) else checkin_response.get("timestamp") if checkin_response else None,
            delay_hours=tracking.get("delay_hours"),
            delay_category=tracking.get("delay_category"),
            status=tracking.get("status", "pending"),
        )
        
        tracking_summary = TrackingSummary(
            week_number=week_number,
            total_actual_hours=summary["total_actual_hours"],
            total_planned_hours=summary["total_planned_hours"],
            completion_rate=summary["completion_rate"],
            consistency_score=summary["consistency_score"],
            days_active=summary["days_active"],
        )
        
        response_data = None
        if checkin_response:
            response_data = {
                "stress_level": checkin_response.get("stress_level"),
                "what_worked": checkin_response.get("what_worked"),
                "what_didnt_work": checkin_response.get("what_didnt_work"),
            }
        
        output = TrackingOutput(
            tracking_summary=tracking_summary,
            checkin_tracking=checkin_tracking,
            response_data=response_data,
            next_action="send_to_pattern_recognition",
        )
        
        return output.model_dump()
    
    def aggregate_logs(self, daily_logs: list[dict], baseline_plan: dict) -> dict:
        if not daily_logs:
            return {
                "total_actual_hours": 0.0,
                "total_planned_hours": baseline_plan.get("total_weekly_hours", 7.5),
                "completion_rate": 0.0,
                "days_active": 0,
                "planned_days": len(baseline_plan.get("learning_days", [])),
                "consistency_score": 0.0,
            }
        
        total_actual = sum(log.get("hours_logged", 0) for log in daily_logs)
        total_planned = baseline_plan.get("total_weekly_hours", 7.5)
        
        completion_rate = (total_actual / total_planned * 100) if total_planned > 0 else 0
        
        days_active = len([log for log in daily_logs if log.get("hours_logged", 0) > 0])
        planned_days = len(baseline_plan.get("learning_days", []))
        
        consistency_score = (days_active / planned_days * 100) if planned_days > 0 else 0
        
        return {
            "total_actual_hours": total_actual,
            "total_planned_hours": total_planned,
            "completion_rate": round(completion_rate, 2),
            "days_active": days_active,
            "planned_days": planned_days,
            "consistency_score": round(consistency_score, 2),
        }
    
    def trigger_checkin(self, user_id: UUID, current_date: datetime) -> dict | None:
        checkin_day = self.config.get("check_in_day", "Sunday")
        checkin_time = self.config.get("check_in_time", "18:00")
        
        day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        current_day_name = day_names[current_date.weekday()]
        
        if current_day_name == checkin_day:
            hour, minute = map(int, checkin_time.split(":"))
            checkin_datetime = current_date.replace(hour=hour, minute=minute, second=0, microsecond=0)
            
            if current_date >= checkin_datetime:
                return {
                    "action": "send_checkin",
                    "user_id": str(user_id),
                    "checkin_id": str(UUID(int=0)).replace("0", "a"),
                    "questions": [
                        "How stressed did you feel this week? (1-10)",
                        "What worked well in your learning this week?",
                        "What didn't work or felt challenging?",
                    ],
                    "sent_at": checkin_datetime.isoformat(),
                }
        
        return None
    
    def track_response_pattern(
        self,
        checkin_response: dict | None,
        checkin_sent_at: str | datetime | None,
    ) -> dict:
        if not checkin_response:
            return {
                "status": "missed",
                "delay_hours": None,
                "delay_category": None,
                "missed_count": 1,
            }
        
        if not checkin_sent_at:
            return {
                "status": "responded",
                "delay_hours": 0,
                "delay_category": "immediate",
            }
        
        sent_at = datetime.fromisoformat(checkin_sent_at) if isinstance(checkin_sent_at, str) else checkin_sent_at
        responded_at_str = checkin_response.get("timestamp")
        
        if not responded_at_str:
            return {
                "status": "responded",
                "delay_hours": 0,
                "delay_category": "immediate",
            }
        
        responded_at = datetime.fromisoformat(responded_at_str) if isinstance(responded_at_str, str) else responded_at_str
        
        delay = responded_at - sent_at
        delay_hours = delay.total_seconds() / 3600
        
        delay_category = self.categorize_delay(delay_hours)
        
        return {
            "status": "responded",
            "delay_hours": round(delay_hours, 2),
            "delay_category": delay_category,
        }
    
    def categorize_delay(self, delay_hours: float) -> str:
        if delay_hours < 2:
            return "immediate"
        elif delay_hours < 24:
            return "delayed"
        elif delay_hours < 72:
            return "late"
        else:
            return "missed"
