import json
from typing import Any

from app.agents.base import BaseAgent
from app.core.config import get_agent_config, get_config
from app.schemas.schemas import (
    AdaptationOutput,
    AdjustmentSummary,
    AgentGuidance,
    LearnedCapacity,
    LearnedPatterns,
    NextWeekPlan,
    PlanChanges,
    ReasoningTrace,
)

AGENT_SYSTEM_PROMPT = """You are an intelligent learning adaptation agent. Your role is to:

1. OBSERVE: Analyze user's learning patterns, behaviors, and feedback
2. LEARN: Extract actionable patterns about their habits, preferences, and limitations
3. REASON: Make decisions about plan adjustments using chain-of-thought
4. GUIDE: Provide instructions to other agents on how to best support this user

You have memory of past interactions stored in user_patterns. Use this to personalize decisions.

Always respond in valid JSON with this structure:
{
  "reasoning": {
    "observation": "What I observe about the user's current state",
    "analysis": "Why this is happening, connecting to past patterns",
    "decision": "What I recommend and why",
    "confidence": 0.0-1.0,
    "alternatives": ["option1", "option2"]
  },
  "learned_patterns": {
    "time_preferences": {"morning": 0.8, "afternoon": 0.3, "evening": 0.5},
    "day_energy_patterns": {"Monday": 0.9, "Tuesday": 0.7, ...},
    "session_preferences": {"optimal_length": 1.5, "prefers_short_sessions": false},
    "learning_velocity": {"trend": "improving", "weeks_to_habit": 3},
    "stress_triggers": ["late_nights", "overloaded_days"],
    "recovery_patterns": {"needs_rest_after": 2, "prefers_lighter_mondays": true},
    "preferred_days": ["Monday", "Wednesday", "Friday"],
    "avoided_days": ["Thursday"],
    "optimal_session_length": 1.5
  },
  "plan_adjustment": {
    "weekly_hours": 7.5,
    "daily_hours": 1.5,
    "learning_days": ["Monday", "Tuesday", "Wednesday", "Friday"],
    "adjustment_type": "maintain|increase|decrease|restructure",
    "rationale": "explanation"
  },
  "agent_guidance": {
    "pattern_agent_hints": {
      "preferred_style": "encouraging",
      "tone_modifiers": ["supportive", "patient"],
      "focus_on": ["consistency", "small wins"]
    },
    "performance_agent_adjustments": {
      "burnout_sensitivity": 0.7,
      "trend_analysis_weeks": 4,
      "intervention_threshold_modifier": 0.9
    },
    "response_tone_recommendation": "encouraging|gentle|neutral|protective",
    "focus_areas": ["building habit", "reducing overwhelm"],
    "avoid_topics": ["missed goals", "strict schedules"]
  }
}"""


class AdaptationAgent(BaseAgent):
    name = "Adaptation Agent"
    description = "Agentic learner that understands user habits, reasons about adjustments, and guides other agents"
    
    def __init__(self):
        config = get_agent_config("adaptation_agent")
        super().__init__(config)
        self.llm_config = get_agent_config("llm_config")
    
    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.validate_input(input_data, ["user_id"])
        
        user_id = str(input_data.get("user_id", ""))
        current_plan = input_data.get("current_plan", {})
        performance_data = input_data.get("performance_data", {})
        reflection_data = input_data.get("reflection_data", {})
        burnout_status = input_data.get("burnout_status", {})
        user_request = input_data.get("user_request", {})
        performance_history = input_data.get("performance_history", [])
        daily_logs = input_data.get("daily_logs", [])
        checkin_behavior_history = input_data.get("checkin_behavior_history", [])
        existing_patterns = input_data.get("existing_patterns", {})
        
        reasoning_result = await self.reason_with_llm(
            user_id=user_id,
            current_plan=current_plan,
            performance_data=performance_data,
            reflection_data=reflection_data,
            burnout_status=burnout_status,
            performance_history=performance_history,
            daily_logs=daily_logs,
            checkin_behavior_history=checkin_behavior_history,
            existing_patterns=existing_patterns,
        )
        
        if reasoning_result:
            return self.build_output_from_reasoning(
                reasoning_result,
                current_plan,
                performance_data,
            )
        
        return self.fallback_deterministic_execution(
            current_plan,
            performance_data,
            reflection_data,
            burnout_status,
            user_request,
            performance_history,
            checkin_behavior_history,
        )
    
    async def reason_with_llm(
        self,
        user_id: str,
        current_plan: dict,
        performance_data: dict,
        reflection_data: dict,
        burnout_status: dict,
        performance_history: list,
        daily_logs: list,
        checkin_behavior_history: list,
        existing_patterns: dict,
    ) -> dict | None:
        if not self.llm_config.get("enabled"):
            return None
        
        groq_api_key = get_config().groq_api_key
        if not groq_api_key:
            return None
        
        try:
            import openai
            
            client = openai.AsyncOpenAI(
                api_key=groq_api_key,
                base_url="https://api.groq.com/openai/v1",
            )
            
            user_context = self.build_user_context(
                current_plan,
                performance_data,
                reflection_data,
                burnout_status,
                performance_history,
                daily_logs,
                checkin_behavior_history,
                existing_patterns,
            )
            
            response = await client.chat.completions.create(
                model=self.llm_config.get("model", "llama-3.3-70b-versatile"),
                messages=[
                    {"role": "system", "content": AGENT_SYSTEM_PROMPT},
                    {"role": "user", "content": user_context},
                ],
                max_tokens=1500,
                temperature=0.3,
            )
            
            content = response.choices[0].message.content
            if not content:
                return None
            
            return self.parse_llm_response(content)
            
        except Exception as e:
            print(f"LLM reasoning failed: {e}")
            return None
    
    def build_user_context(
        self,
        current_plan: dict,
        performance_data: dict,
        reflection_data: dict,
        burnout_status: dict,
        performance_history: list,
        daily_logs: list,
        checkin_behavior_history: list,
        existing_patterns: dict,
    ) -> str:
        context_parts = [
            "=== CURRENT PLAN ===",
            json.dumps(current_plan, indent=2),
            "",
            "=== THIS WEEK'S PERFORMANCE ===",
            json.dumps(performance_data, indent=2),
            "",
            "=== USER REFLECTION ===",
            f"What worked: {reflection_data.get('what_worked', 'Not specified')}",
            f"What didn't work: {reflection_data.get('what_didnt_work', 'Not specified')}",
            "",
            "=== BURNOUT STATUS ===",
            json.dumps(burnout_status, indent=2),
            "",
            "=== PERFORMANCE HISTORY (last 4 weeks) ===",
            json.dumps(performance_history[-4:] if performance_history else [], indent=2),
            "",
            "=== RECENT DAILY LOGS (up to 3 weeks) ===",
            json.dumps(daily_logs[-21:] if daily_logs else [], indent=2),
            "",
            "=== CHECK-IN BEHAVIOR HISTORY ===",
            json.dumps(checkin_behavior_history[:8] if checkin_behavior_history else [], indent=2),
        ]
        
        if existing_patterns:
            context_parts.extend([
                "",
                "=== LEARNED PATTERNS (from previous weeks) ===",
                json.dumps(existing_patterns, indent=2),
            ])
        
        context_parts.extend([
            "",
            "Based on all this information, analyze the user's learning patterns,",
            "decide on plan adjustments, and provide guidance for other agents.",
        ])
        
        return "\n".join(context_parts)
    
    def parse_llm_response(self, content: str) -> dict | None:
        try:
            json_start = content.find("{")
            json_end = content.rfind("}") + 1
            if json_start == -1 or json_end == 0:
                return None
            
            json_str = content[json_start:json_end]
            return json.loads(json_str)
        except json.JSONDecodeError:
            return None
    
    def build_output_from_reasoning(
        self,
        reasoning_result: dict,
        current_plan: dict,
        performance_data: dict,
    ) -> dict[str, Any]:
        reasoning_data = reasoning_result.get("reasoning", {})
        reasoning_trace = ReasoningTrace(
            observation=reasoning_data.get("observation", ""),
            analysis=reasoning_data.get("analysis", ""),
            decision=reasoning_data.get("decision", ""),
            confidence=reasoning_data.get("confidence", 0.5),
            alternative_options=reasoning_data.get("alternatives", []),
        )
        
        patterns_data = reasoning_result.get("learned_patterns", {})
        learned_patterns = LearnedPatterns(
            time_preferences=patterns_data.get("time_preferences", {}),
            day_energy_patterns=patterns_data.get("day_energy_patterns", {}),
            session_preferences=patterns_data.get("session_preferences", {}),
            learning_velocity=patterns_data.get("learning_velocity", {}),
            stress_triggers=patterns_data.get("stress_triggers", []),
            recovery_patterns=patterns_data.get("recovery_patterns", {}),
            preferred_days=patterns_data.get("preferred_days", []),
            avoided_days=patterns_data.get("avoided_days", []),
            optimal_session_length=patterns_data.get("optimal_session_length"),
        )
        
        guidance_data = reasoning_result.get("agent_guidance", {})
        agent_guidance = AgentGuidance(
            pattern_agent_hints=guidance_data.get("pattern_agent_hints", {}),
            performance_agent_adjustments=guidance_data.get("performance_agent_adjustments", {}),
            response_tone_recommendation=guidance_data.get("response_tone_recommendation", "neutral"),
            focus_areas=guidance_data.get("focus_areas", []),
            avoid_topics=guidance_data.get("avoid_topics", []),
        )
        
        plan_data = reasoning_result.get("plan_adjustment", {})
        current_days = current_plan.get("learning_days", [])
        new_days = plan_data.get("learning_days", current_days)
        
        changes = None
        if set(new_days) != set(current_days):
            changes = PlanChanges(
                removed_days=[d for d in current_days if d not in new_days],
                added_days=[d for d in new_days if d not in current_days],
                reason=plan_data.get("rationale"),
            )
        
        next_week_plan = NextWeekPlan(
            weekly_hours=plan_data.get("weekly_hours", current_plan.get("weekly_hours", 7.5)),
            daily_hours=plan_data.get("daily_hours", current_plan.get("daily_hours", 1.5)),
            learning_days=new_days,
            changes_from_current=changes,
        )
        
        adjustment_summary = AdjustmentSummary(
            adjustment_type=plan_data.get("adjustment_type", "maintain"),
            rationale=plan_data.get("rationale", "Based on agentic analysis"),
            requires_confirmation=False,
        )
        
        learned_capacity = LearnedCapacity(
            capacity=plan_data.get("weekly_hours"),
            confidence="high" if reasoning_data.get("confidence", 0) > 0.7 else "medium",
            weeks_analyzed=len(patterns_data.get("day_energy_patterns", {})),
        )
        
        output = AdaptationOutput(
            next_week_plan=next_week_plan,
            adjustment_summary=adjustment_summary,
            learned_capacity=learned_capacity,
            learned_patterns=learned_patterns,
            agent_guidance=agent_guidance,
            reasoning_trace=reasoning_trace,
            next_action="send_to_response_styling",
        )
        
        return output.model_dump()
    
    def fallback_deterministic_execution(
        self,
        current_plan: dict,
        performance_data: dict,
        reflection_data: dict,
        burnout_status: dict,
        user_request: dict,
        performance_history: list,
        checkin_behavior_history: list,
    ) -> dict[str, Any]:
        capacity = self.learn_capacity(performance_history)
        behavior_insights = self.analyze_checkin_behavior(checkin_behavior_history)
        insights = self.parse_reflections(
            reflection_data.get("what_worked", ""),
            reflection_data.get("what_didnt_work", ""),
        )
        
        adjustment_result = self.adjust_plan(
            current_plan,
            performance_data,
            burnout_status,
            user_request,
            behavior_insights,
        )
        
        adjusted_plan = adjustment_result["adjusted_plan"]
        adjusted_plan = self.apply_insights(adjusted_plan, insights)
        
        changes = None
        if set(adjusted_plan.get("learning_days", [])) != set(current_plan.get("learning_days", [])):
            removed = [d for d in current_plan.get("learning_days", []) if d not in adjusted_plan.get("learning_days", [])]
            added = [d for d in adjusted_plan.get("learning_days", []) if d not in current_plan.get("learning_days", [])]
            changes = PlanChanges(
                removed_days=removed,
                added_days=added,
                reason=insights.get("day_change_reason"),
            )
        
        next_week_plan = NextWeekPlan(
            weekly_hours=adjusted_plan.get("weekly_hours", current_plan.get("weekly_hours", 7.5)),
            daily_hours=adjusted_plan.get("daily_hours", current_plan.get("daily_hours", 1.5)),
            learning_days=adjusted_plan.get("learning_days", current_plan.get("learning_days", [])),
            changes_from_current=changes,
        )
        
        adjustment_summary = AdjustmentSummary(
            adjustment_type=adjustment_result["adjustment_type"],
            rationale=adjustment_result["rationale"],
            requires_confirmation=adjustment_result.get("requires_confirmation", False),
        )
        
        learned_capacity = LearnedCapacity(
            capacity=capacity.get("learned_capacity"),
            confidence=capacity.get("confidence", "low"),
            weeks_analyzed=capacity.get("weeks_analyzed", 0),
        )
        
        learned_patterns = self.extract_patterns_from_history(performance_history, insights)
        
        output = AdaptationOutput(
            next_week_plan=next_week_plan,
            adjustment_summary=adjustment_summary,
            learned_capacity=learned_capacity,
            learned_patterns=learned_patterns,
            agent_guidance=None,
            reasoning_trace=None,
            next_action="send_to_response_styling",
        )
        
        return output.model_dump()
    
    def learn_capacity(self, performance_history: list[dict]) -> dict:
        stability_weeks = self.config.get("stability_requirement_weeks", 3)
        
        stable_weeks = [
            w for w in performance_history
            if w.get("stress_level", 10) <= 5 and w.get("completion_rate", 0) >= 60
        ]
        
        if len(stable_weeks) >= stability_weeks:
            avg_actual = sum(w.get("actual_hours", 0) for w in stable_weeks) / len(stable_weeks)
            return {
                "learned_capacity": round(avg_actual, 2),
                "confidence": "high",
                "weeks_analyzed": len(stable_weeks),
            }
        
        if len(performance_history) >= 2:
            avg_actual = sum(w.get("actual_hours", 0) for w in performance_history) / len(performance_history)
            return {
                "learned_capacity": round(avg_actual, 2),
                "confidence": "medium",
                "weeks_analyzed": len(performance_history),
            }
        
        return {
            "learned_capacity": None,
            "confidence": "low",
            "weeks_analyzed": len(performance_history),
            "message": "Need more data to determine capacity",
        }
    
    def parse_reflections(self, what_worked: str, what_didnt_work: str) -> dict:
        insights = {
            "successful_patterns": [],
            "obstacles": [],
            "suggestions": [],
            "day_change_reason": None,
        }
        
        if not what_worked and not what_didnt_work:
            return insights
        
        what_worked_lower = what_worked.lower() if what_worked else ""
        what_didnt_lower = what_didnt_work.lower() if what_didnt_work else ""
        
        time_preferences = {
            "morning": ["morning", "early", "before work", "before breakfast"],
            "afternoon": ["afternoon", "lunch", "midday"],
            "evening": ["evening", "night", "after work", "late"],
        }
        
        for pref, keywords in time_preferences.items():
            if any(kw in what_worked_lower for kw in keywords):
                insights["successful_patterns"].append(f"{pref}_preferred")
        
        days_of_week = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        fatigue_keywords = ["tired", "exhausted", "drained", "fatigue", "no energy", "burnt out"]
        
        for day in days_of_week:
            if day in what_didnt_lower:
                if any(kw in what_didnt_lower for kw in fatigue_keywords):
                    insights["obstacles"].append(f"low_energy_{day.capitalize()}")
                    insights["suggestions"].append(f"Consider reducing or removing {day.capitalize()}")
                    insights["day_change_reason"] = f"Low energy reported on {day.capitalize()}"
        
        if "too long" in what_didnt_lower or "too much" in what_didnt_lower:
            insights["obstacles"].append("session_length_too_long")
            insights["suggestions"].append("Consider shorter, more frequent sessions")
        
        if "distracted" in what_didnt_lower or "interruption" in what_didnt_lower:
            insights["obstacles"].append("distractions")
            insights["suggestions"].append("Consider finding a quieter study environment")
        
        return insights
    
    def adjust_plan(
        self,
        current_plan: dict,
        performance_data: dict,
        burnout_status: dict,
        user_request: dict,
        behavior_insights: dict,
    ) -> dict:
        new_plan = {
            "weekly_hours": current_plan.get("weekly_hours", 7.5),
            "daily_hours": current_plan.get("daily_hours", 1.5),
            "learning_days": current_plan.get("learning_days", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]).copy(),
        }
        
        risk_level = burnout_status.get("risk_level", "healthy")
        
        if risk_level in ["high", "critical"]:
            reduction = 0.3 if risk_level == "high" else 0.5
            new_plan["weekly_hours"] = current_plan.get("weekly_hours", 7.5) * (1 - reduction)
            new_plan["daily_hours"] = new_plan["weekly_hours"] / len(new_plan["learning_days"])
            
            return {
                "adjusted_plan": new_plan,
                "adjustment_type": "burnout_reduction",
                "rationale": f"Reduced by {reduction*100:.0f}% due to {risk_level} burnout risk",
            }

        if behavior_insights.get("late_ratio", 0) >= 0.5 and behavior_insights.get("avg_stress", 0) >= 7:
            reduction = 0.15
            new_plan["weekly_hours"] = current_plan.get("weekly_hours", 7.5) * (1 - reduction)
            new_plan["daily_hours"] = new_plan["weekly_hours"] / len(new_plan["learning_days"])
            return {
                "adjusted_plan": new_plan,
                "adjustment_type": "checkin_behavior_reduction",
                "rationale": "Reduced by 15% due to sustained delayed check-ins and elevated stress",
            }
        
        wants_increase = user_request.get("wants_increase", False)
        trend = performance_data.get("trend", "moderate")
        
        if wants_increase and trend == "stable":
            max_increase = self.config.get("max_increase_percent", 50) / 100
            requested_increase = user_request.get("requested_adjustment_percent", 0) / 100
            user_adjustment = min(requested_increase, max_increase)
            
            if user_adjustment > 0:
                new_plan["weekly_hours"] = current_plan.get("weekly_hours", 7.5) * (1 + user_adjustment)
                new_plan["daily_hours"] = new_plan["weekly_hours"] / len(new_plan["learning_days"])
                
                return {
                    "adjusted_plan": new_plan,
                    "adjustment_type": "user_controlled_increase",
                    "rationale": f"User requested {user_adjustment*100:.0f}% increase",
                    "requires_confirmation": user_request.get("manual_override", False),
                }
        
        if trend == "struggling":
            reduction = self.config.get("min_decrease_percent", 30) / 100
            new_plan["weekly_hours"] = current_plan.get("weekly_hours", 7.5) * (1 - reduction)
            new_plan["daily_hours"] = new_plan["weekly_hours"] / len(new_plan["learning_days"])
            
            return {
                "adjusted_plan": new_plan,
                "adjustment_type": "struggling_reduction",
                "rationale": f"Reduced by {reduction*100:.0f}% based on consistent underperformance",
            }
        
        return {
            "adjusted_plan": new_plan,
            "adjustment_type": "maintain",
            "rationale": "Current plan is working well",
        }

    def analyze_checkin_behavior(self, checkin_behavior_history: list[dict]) -> dict[str, float]:
        if not checkin_behavior_history:
            return {"avg_stress": 0.0, "late_ratio": 0.0, "avg_delay_hours": 0.0}

        entries = checkin_behavior_history[:4]
        stress_values = [float(entry.get("stress_level", 0) or 0) for entry in entries]
        delay_values = [float(entry.get("delay_hours", 0) or 0) for entry in entries if entry.get("delay_hours") is not None]
        late_count = sum(
            1 for entry in entries
            if entry.get("delay_category") in {"late", "missed"}
        )

        return {
            "avg_stress": sum(stress_values) / len(stress_values) if stress_values else 0.0,
            "late_ratio": late_count / len(entries),
            "avg_delay_hours": sum(delay_values) / len(delay_values) if delay_values else 0.0,
        }
    
    def apply_insights(self, adjusted_plan: dict, insights: dict) -> dict:
        learning_days = adjusted_plan.get("learning_days", []).copy()
        
        for obstacle in insights.get("obstacles", []):
            if obstacle.startswith("low_energy_"):
                day = obstacle.replace("low_energy_", "")
                if day in learning_days:
                    learning_days.remove(day)
        
        if len(learning_days) == 0:
            learning_days = adjusted_plan.get("learning_days", ["Monday", "Wednesday", "Friday"])
        
        if len(learning_days) != len(adjusted_plan.get("learning_days", [])):
            adjusted_plan["learning_days"] = learning_days
            adjusted_plan["daily_hours"] = round(
                adjusted_plan["weekly_hours"] / len(learning_days), 2
            )
        
        return adjusted_plan
    
    def extract_patterns_from_history(
        self,
        performance_history: list,
        insights: dict,
    ) -> LearnedPatterns | None:
        if not performance_history:
            return None
        
        day_energy = {}
        for entry in performance_history:
            day = entry.get("day_of_week")
            completion = entry.get("completion_rate", 0)
            if day:
                if day not in day_energy:
                    day_energy[day] = []
                day_energy[day].append(completion)
        
        day_energy_patterns = {
            day: sum(scores) / len(scores) / 100
            for day, scores in day_energy.items()
        }
        
        preferred_days = [
            day for day, score in day_energy_patterns.items()
            if score > 0.8
        ]
        avoided_days = [
            day for day, score in day_energy_patterns.items()
            if score < 0.5
        ]
        
        for obstacle in insights.get("obstacles", []):
            if obstacle.startswith("low_energy_"):
                day = obstacle.replace("low_energy_", "")
                if day not in avoided_days:
                    avoided_days.append(day)
        
        return LearnedPatterns(
            time_preferences={},
            day_energy_patterns=day_energy_patterns,
            session_preferences={},
            learning_velocity={},
            stress_triggers=insights.get("obstacles", []),
            recovery_patterns={},
            preferred_days=preferred_days,
            avoided_days=avoided_days,
            optimal_session_length=None,
        )
