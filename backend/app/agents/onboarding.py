import re
from typing import Any

from app.agents.base import BaseAgent
from app.core.config import get_agent_config
from app.schemas.schemas import (
    BaselinePlan,
    OnboardingOutput,
    UserProfile,
    ValidationStatus,
)


class OnboardingAgent(BaseAgent):
    name = "Onboarding & Scheduling Agent"
    description = "Converts vague user inputs into realistic, structured learning plans"
    
    def __init__(self):
        config = get_agent_config("onboarding_agent")
        super().__init__(config)
    
    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.validate_input(input_data, ["name"])
        
        user_info = input_data.get("user_info", {})
        user_input = input_data.get("user_input", {})
        
        name = user_info.get("name") or input_data.get("name", "User")
        profile_type = user_info.get("profile_type", "other")
        raw_goals = user_input.get("raw_goals", "")
        selected_skills = user_input.get("selected_skills", [])
        hours_per_week = user_input.get("hours_per_week")
        available_days = user_input.get("available_days", [])
        
        parsed = self.translate_vague_goal(raw_goals, selected_skills)
        time_plan = self.calculate_time_plan(hours_per_week, available_days, profile_type)
        validation = self.validate_plan(time_plan["total_weekly_hours"], profile_type)
        
        baseline_plan = BaselinePlan(
            skills_to_learn=parsed["skills_to_learn"],
            daily_hours=time_plan["daily_hours"],
            learning_days=time_plan["days"],
            total_weekly_hours=time_plan["total_weekly_hours"],
            validation_status=validation,
        )
        
        user_profile = UserProfile(
            user_id=input_data.get("user_id"),
            name=name,
            profile_type=profile_type,
            onboarding_date=input_data.get("onboarding_date"),
        )
        
        output = OnboardingOutput(
            user_profile=user_profile,
            baseline_plan=baseline_plan,
            next_action="schedule_first_checkin",
        )
        
        return output.model_dump()
    
    def translate_vague_goal(self, raw_input: str, selected_skills: list[str]) -> dict:
        skill_keywords = {
            "python": ["python", "py"],
            "javascript": ["javascript", "js", "node", "nodejs"],
            "react": ["react", "reactjs", "frontend"],
            "sql": ["sql", "database", "databases"],
            "data science": ["data science", "data analysis", "analytics"],
            "machine learning": ["machine learning", "ml", "ai", "artificial intelligence"],
            "devops": ["devops", "ci/cd", "kubernetes", "docker"],
            "cloud computing": ["cloud", "aws", "azure", "gcp"],
        }
        
        detected_skills = []
        raw_lower = raw_input.lower() if raw_input else ""
        
        for skill, keywords in skill_keywords.items():
            if any(kw in raw_lower for kw in keywords):
                detected_skills.append(skill.title())
        
        final_skills = selected_skills if selected_skills else detected_skills
        if not final_skills:
            final_skills = ["General Learning"]
        
        return {
            "skills_to_learn": final_skills,
            "parsed_intent": self.categorize_intent(raw_input),
        }
    
    def categorize_intent(self, raw_input: str) -> str:
        if not raw_input:
            return "general_improvement"
        
        raw_lower = raw_input.lower()
        
        if any(kw in raw_lower for kw in ["career", "job", "switch", "hire"]):
            return "career_change"
        elif any(kw in raw_lower for kw in ["learn", "start", "begin"]):
            return "skill_acquisition"
        elif any(kw in raw_lower for kw in ["improve", "better", "enhance"]):
            return "skill_improvement"
        else:
            return "general_improvement"
    
    def calculate_time_plan(
        self,
        hours_per_week: float | None,
        available_days: list[str],
        profile_type: str,
    ) -> dict:
        default_daily = self.config.get("default_daily_hours", 1.5)
        workdays = self.config.get("workdays", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        
        if not hours_per_week:
            return {
                "daily_hours": default_daily,
                "days": workdays,
                "total_weekly_hours": default_daily * len(workdays),
            }
        
        days = available_days if available_days else workdays
        daily_hours = round(hours_per_week / len(days), 2)
        
        return {
            "daily_hours": daily_hours,
            "days": days,
            "total_weekly_hours": hours_per_week,
        }
    
    def validate_plan(
        self,
        hours_per_week: float,
        profile_type: str,
    ) -> ValidationStatus:
        thresholds = self.config.get("overambitious_thresholds", {})
        threshold = thresholds.get(profile_type, 15)
        
        if hours_per_week > threshold:
            suggested_range = (threshold * 0.8, threshold)
            return ValidationStatus(
                is_overambitious=True,
                flag="overambitious",
                approved_hours=threshold,
                suggested_hours=suggested_range,
                message=f"Based on your profile, we recommend starting with {suggested_range[0]:.1f}-{suggested_range[1]:.1f} hours per week to prevent burnout.",
            )
        
        return ValidationStatus(
            is_overambitious=False,
            flag="realistic",
            approved_hours=hours_per_week,
        )
