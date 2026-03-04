from typing import Any

from app.agents.base import BaseAgent
from app.core.config import get_agent_config
from app.schemas.schemas import BurnoutAssessment, PerformanceOutput


class PerformanceTrackingAgent(BaseAgent):
    name = "Performance Tracking Agent"
    description = "Monitors performance trends and detects burnout signals"
    
    def __init__(self):
        config = get_agent_config("performance_tracking_agent")
        super().__init__(config)
    
    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.validate_input(input_data, ["user_id"])
        
        performance_history = input_data.get("performance_history", [])
        current_week = input_data.get("current_week", {})
        
        trend = self.calculate_trend(performance_history)
        burnout = self.calculate_burnout_score(current_week, performance_history)
        intervention = self.determine_intervention(burnout.score)
        
        recommendation = {
            "action": intervention.get("action", "continue_current_plan"),
            "message_tone": intervention.get("message_tone", "neutral"),
            "discourage_learning": intervention.get("discourage_learning", False),
        }
        
        output = PerformanceOutput(
            performance_trend=trend,
            burnout_assessment=burnout,
            intervention=intervention if intervention.get("intervention") else None,
            recommendation=recommendation,
            next_action="send_to_adaptation_agent",
        )
        
        return output.model_dump()
    
    def calculate_trend(self, performance_history: list[dict], weeks_to_analyze: int = 2) -> str:
        thresholds = self.config.get("trend_thresholds", {})
        
        if len(performance_history) < weeks_to_analyze:
            return "insufficient_data"
        
        recent_weeks = performance_history[-weeks_to_analyze:]
        avg_completion = sum(w.get("completion_rate", 0) for w in recent_weeks) / len(recent_weeks)
        
        overworking_threshold = thresholds.get("overworking", 120)
        ambitious_threshold = thresholds.get("ambitious", 120)
        stable_threshold = thresholds.get("stable", 100)
        moderate_threshold = thresholds.get("moderate", 60)
        
        if avg_completion > overworking_threshold:
            return "overworking"
        elif avg_completion >= ambitious_threshold:
            return "ambitious"
        elif avg_completion >= stable_threshold:
            return "stable"
        elif avg_completion >= moderate_threshold:
            return "moderate"
        else:
            return "struggling"
    
    def calculate_burnout_score(
        self,
        current_week: dict,
        performance_history: list[dict],
    ) -> BurnoutAssessment:
        weights = self.config.get("burnout_weights", {})
        
        score = 0
        breakdown = {}
        
        engagement_drop = current_week.get("engagement_drop_percentage", 0)
        if engagement_drop >= 30:
            points = weights.get("engagement_drop", 30)
            score += points
            breakdown["engagement_drop_points"] = points
        
        missed_goals = current_week.get("missed_goals_count", 0)
        if missed_goals >= 3:
            points = weights.get("missed_goals", 30)
            score += points
            breakdown["missed_goals_points"] = points
        
        if len(performance_history) >= 3:
            stress_history = [w.get("stress_level", 0) for w in performance_history[-3:]]
            if self.is_increasing_trend(stress_history):
                points = weights.get("stress_trend", 25)
                score += points
                breakdown["stress_points"] = points
        
        if len(performance_history) >= 2:
            sentiment_history = [w.get("sentiment", "neutral") for w in performance_history[-2:]]
            if sentiment_history.count("negative") >= 2:
                points = weights.get("sentiment", 20)
                score += points
                breakdown["sentiment_points"] = points
        
        final_score = min(score, 100)
        
        if final_score > 80:
            risk_level = "high" if final_score <= 95 else "critical"
        elif final_score > 30:
            risk_level = "monitoring"
        else:
            risk_level = "healthy"
        
        return BurnoutAssessment(
            score=final_score,
            risk_level=risk_level,
            breakdown=breakdown,
        )
    
    def is_increasing_trend(self, values: list) -> bool:
        if len(values) < 2:
            return False
        
        increases = 0
        for i in range(1, len(values)):
            if values[i] > values[i - 1]:
                increases += 1
        
        return increases >= len(values) - 1
    
    def determine_intervention(self, burnout_score: int) -> dict:
        intervention_threshold = self.config.get("intervention_threshold", 80)
        wellness_threshold = self.config.get("wellness_threshold", 95)
        
        if burnout_score > wellness_threshold:
            return {
                "risk_level": "critical",
                "intervention": "send_wellness_resources",
                "action": "suggest_rest_week",
                "message_tone": "caring",
                "discourage_learning": False,
            }
        elif burnout_score > intervention_threshold:
            return {
                "risk_level": "high",
                "intervention": "suggest_workload_reduction",
                "action": "reduce_hours_by_30_percent",
                "message_tone": "supportive",
                "discourage_learning": False,
            }
        else:
            return {
                "risk_level": "healthy" if burnout_score < 30 else "monitoring",
                "intervention": None,
                "action": "continue_current_plan",
                "message_tone": "neutral",
                "discourage_learning": False,
            }
