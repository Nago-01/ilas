import os
from typing import Any

from app.agents.base import BaseAgent
from app.core.config import get_agent_config, get_config
from app.schemas.schemas import (
    MessageTemplate,
    PatternRecognitionOutput,
    ResponseStyle,
)


class PatternRecognitionAgent(BaseAgent):
    name = "Pattern Recognition & Response Styling Agent"
    description = "Analyzes performance patterns and generates contextually-appropriate responses"
    
    def __init__(self):
        config = get_agent_config("pattern_recognition_agent")
        super().__init__(config)
        self.llm_config = get_agent_config("llm_config")
    
    async def execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.validate_input(input_data, ["user_id"])
        
        performance_data = input_data.get("performance_data", {})
        stress_indicators = input_data.get("stress_indicators", {})
        historical_sentiment = input_data.get("historical_sentiment", {})
        user_data = input_data.get("user_data", {})
        
        completion_rate = performance_data.get("completion_rate", 0)
        consistency_score = performance_data.get("consistency_score", 0)
        trend = performance_data.get("trend", "moderate")
        
        pattern = self.recognize_pattern(completion_rate, consistency_score, trend)
        
        stress_level = stress_indicators.get("current_stress", 5)
        missed_goals = stress_indicators.get("missed_goals_count", 0)
        
        response_style = self.select_response_style(pattern, stress_level, missed_goals)
        
        message_template = await self.generate_response_template(
            response_style.style,
            pattern,
            user_data,
            performance_data,
            stress_indicators,
        )
        
        output = PatternRecognitionOutput(
            pattern_recognized=pattern,
            response_style=response_style,
            message_template=message_template,
            next_action="send_to_adaptation_agent",
        )
        
        return output.model_dump()
    
    def recognize_pattern(
        self,
        completion_rate: float,
        consistency_score: float,
        trend: str,
    ) -> str:
        if completion_rate >= 120:
            return "overworking"
        elif completion_rate >= 100:
            if trend == "ambitious":
                return "ambitious"
            return "stable"
        elif completion_rate >= 60:
            return "moderate"
        else:
            return "struggling"
    
    def select_response_style(
        self,
        pattern: str,
        stress_level: int,
        missed_goals: int,
    ) -> ResponseStyle:
        style_rules = self.config.get("style_rules", {})
        
        gentle_triggers = style_rules.get("gentle", {}).get("triggers", {})
        if stress_level >= gentle_triggers.get("stress_level_min", 7) and missed_goals >= gentle_triggers.get("missed_goals", 1):
            return ResponseStyle(
                style="gentle",
                tone_modifiers=["validating", "reassuring"],
                rationale="Early stress detection - preventing withdrawal",
            )
        
        encouraging_triggers = style_rules.get("encouraging", {}).get("triggers", {})
        if pattern == encouraging_triggers.get("pattern", "stable") and stress_level <= encouraging_triggers.get("stress_level_max", 5):
            return ResponseStyle(
                style="encouraging",
                tone_modifiers=["celebratory", "motivating"],
                rationale="Reinforcing positive behavior",
            )
        
        protective_triggers = style_rules.get("protective", {}).get("triggers", {})
        if pattern == protective_triggers.get("pattern", "overworking"):
            return ResponseStyle(
                style="protective",
                tone_modifiers=["caring", "boundary-setting"],
                rationale="Preventing burnout from overperformance",
            )
        
        if pattern == "struggling":
            return ResponseStyle(
                style="neutral",
                tone_modifiers=["supportive", "problem-solving"],
                rationale="Helping without judgment",
            )
        
        return ResponseStyle(
            style="neutral",
            tone_modifiers=["friendly"],
            rationale="Standard check-in",
        )
    
    async def generate_response_template(
        self,
        style: str,
        pattern: str,
        user_data: dict,
        performance_data: dict,
        stress_indicators: dict,
    ) -> MessageTemplate:
        templates = self.get_templates(style)
        
        if self.llm_config.get("enabled") and self.should_use_llm(style, pattern):
            llm_template = await self.generate_llm_response(
                style, pattern, user_data, performance_data, stress_indicators
            )
            if llm_template:
                return llm_template
        
        return self.fill_template(templates, user_data, performance_data, stress_indicators)
    
    def get_templates(self, style: str) -> dict:
        templates = {
            "gentle": {
                "opening": "It sounds like things have been {adjective} lately.",
                "body": "I noticed you {observation}. That's completely understandable given {context}.",
                "closing": "What if we {suggestion}? No pressure - whatever feels right for you.",
            },
            "encouraging": {
                "opening": "You're building great momentum!",
                "body": "You {achievement} this week. {specific_praise}.",
                "closing": "Want to keep the same pace, or try something different?",
            },
            "protective": {
                "opening": "I see you're putting in extra effort.",
                "body": "You logged {hours} hours this week (planned: {planned}). How sustainable does this feel?",
                "closing": "Remember: consistency beats intensity. Would you like to adjust?",
            },
            "neutral": {
                "opening": "Let's check in on this week.",
                "body": "You mentioned {what_didnt_work}. What would help address that?",
                "closing": "What's one small change we could try next week?",
            },
        }
        return templates.get(style, templates["neutral"])
    
    def fill_template(
        self,
        template: dict,
        user_data: dict,
        performance_data: dict,
        stress_indicators: dict,
    ) -> MessageTemplate:
        name = user_data.get("name", "there")
        hours = performance_data.get("actual_hours", 0)
        planned = performance_data.get("planned_hours", 0)
        completion = performance_data.get("completion_rate", 0)
        
        opening = template["opening"].format(
            adjective="challenging" if stress_indicators.get("current_stress", 5) > 5 else "productive"
        )
        
        body = template["body"].format(
            hours=hours,
            planned=planned,
            achievement=f"completed {completion:.0f}% of your goals" if completion > 0 else "showed up for your learning",
            specific_praise="Your consistency is impressive" if completion >= 100 else "Every bit of progress counts",
            observation="had a tough week" if stress_indicators.get("current_stress", 5) > 5 else "made good progress",
            context="everything going on" if stress_indicators.get("current_stress", 5) > 5 else "your commitment",
            what_didnt_work=stress_indicators.get("what_didnt_work", "some challenges"),
        )
        
        closing = template["closing"].format(
            suggestion="try a lighter schedule next week" if stress_indicators.get("current_stress", 5) > 5 else "keep building on this momentum"
        )
        
        return MessageTemplate(opening=opening, body=body, closing=closing)
    
    def should_use_llm(self, style: str, pattern: str) -> bool:
        return style in ["gentle", "protective"] or pattern in ["struggling", "overworking"]
    
    async def generate_llm_response(
        self,
        style: str,
        pattern: str,
        user_data: dict,
        performance_data: dict,
        stress_indicators: dict,
    ) -> MessageTemplate | None:
        try:
            import openai
            
            api_key = get_config().groq_api_key
            if not api_key:
                return None
            
            client = openai.AsyncOpenAI(
                api_key=api_key,
                base_url="https://api.groq.com/openai/v1",
            )
            
            prompt = self.build_llm_prompt(style, pattern, user_data, performance_data, stress_indicators)
            
            response = await client.chat.completions.create(
                model=self.llm_config.get("model", "llama-3.3-70b-versatile"),
                messages=[
                    {"role": "system", "content": "You are a supportive learning accountability assistant. Generate encouraging, non-judgmental responses. Avoid phrases like 'should have', 'failed to', 'why didn't you'. IMPORTANT: Never include the user's name in your response - it's already in the email greeting."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=self.llm_config.get("max_tokens", 500),
                temperature=self.llm_config.get("temperature", 0.7),
            )
            
            content = response.choices[0].message.content
            if content:
                parts = content.strip().split("\n\n")
                if len(parts) >= 3:
                    return MessageTemplate(
                        opening=parts[0].replace("Opening: ", "").replace("**Opening:** ", ""),
                        body=parts[1].replace("Body: ", "").replace("**Body:** ", ""),
                        closing=parts[2].replace("Closing: ", "").replace("**Closing:** ", ""),
                    )
            
            return None
            
        except Exception:
            return None
    
    def build_llm_prompt(
        self,
        style: str,
        pattern: str,
        user_data: dict,
        performance_data: dict,
        stress_indicators: dict,
    ) -> str:
        name = user_data.get("name", "there")
        completion = performance_data.get("completion_rate", 0)
        hours = performance_data.get("actual_hours", 0)
        stress = stress_indicators.get("current_stress", 5)
        what_worked = stress_indicators.get("what_worked", "Not specified")
        what_didnt = stress_indicators.get("what_didnt_work", "Not specified")
        
        return f"""Generate a supportive check-in message for a learning accountability system.

Style: {style}
Pattern: {pattern}

Performance this week:
- Completion rate: {completion:.0f}%
- Hours logged: {hours}
- Stress level (1-10): {stress}

What worked: {what_worked}
What didn't work: {what_didnt}

IMPORTANT RULES:
- Do NOT include the user's name anywhere in the message. The greeting is handled elsewhere.
- Do NOT use phrases like "Hi", "Hello", or any greeting at the start.

Generate three parts:
1. Opening: A warm opening line (without name or greeting) appropriate to the {style} style
2. Body: Acknowledge their week, celebrate wins, address challenges with empathy
3. Closing: A supportive question or suggestion

Format your response as:
Opening: [message]

Body: [message]

Closing: [message]"""
