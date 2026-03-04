from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class OnboardingInput(BaseModel):
    name: str
    profile_type: str = "other"
    raw_goals: str | None = None
    selected_skills: list[str] = Field(default_factory=list)
    hours_per_week: float | None = None
    available_days: list[str] = Field(default_factory=list)


class ValidationStatus(BaseModel):
    is_overambitious: bool = False
    flag: str = "realistic"
    approved_hours: float | None = None
    suggested_hours: tuple[float, float] | None = None
    message: str | None = None


class BaselinePlan(BaseModel):
    skills_to_learn: list[str]
    daily_hours: float
    learning_days: list[str]
    total_weekly_hours: float
    validation_status: ValidationStatus


class UserProfile(BaseModel):
    user_id: UUID | None = None
    name: str
    profile_type: str
    onboarding_date: datetime | None = None


class OnboardingOutput(BaseModel):
    user_profile: UserProfile
    baseline_plan: BaselinePlan
    next_action: str = "schedule_first_checkin"


class DailyLogInput(BaseModel):
    user_id: UUID
    log_date: date
    hours_logged: float = Field(ge=0, le=24)
    notes: str | None = None


class DailyLogOutput(BaseModel):
    id: UUID
    user_id: UUID
    log_date: date
    hours_logged: float
    notes: str | None
    created_at: datetime


class CheckinInput(BaseModel):
    user_id: UUID
    week_number: int
    stress_level: int = Field(ge=1, le=10)
    what_worked: str | None = None
    what_didnt_work: str | None = None


class CheckinOutput(BaseModel):
    id: UUID
    user_id: UUID
    week_number: int
    sent_at: datetime
    responded_at: datetime | None
    delay_hours: float | None
    delay_category: str | None
    stress_level: int | None
    what_worked: str | None
    what_didnt_work: str | None


class TrackingSummary(BaseModel):
    week_number: int
    total_actual_hours: float
    total_planned_hours: float
    completion_rate: float
    consistency_score: float
    days_active: int


class CheckinTracking(BaseModel):
    checkin_sent_at: datetime
    response_received_at: datetime | None
    delay_hours: float | None
    delay_category: str | None
    status: str


class TrackingOutput(BaseModel):
    tracking_summary: TrackingSummary
    checkin_tracking: CheckinTracking
    response_data: dict[str, Any] | None
    next_action: str = "send_to_pattern_recognition"


class ResponseStyle(BaseModel):
    style: str
    tone_modifiers: list[str]
    rationale: str


class MessageTemplate(BaseModel):
    opening: str
    body: str
    closing: str


class PatternRecognitionOutput(BaseModel):
    pattern_recognized: str
    response_style: ResponseStyle
    message_template: MessageTemplate
    next_action: str = "send_to_adaptation_agent"


class BurnoutAssessment(BaseModel):
    score: int
    risk_level: str
    breakdown: dict[str, int]


class PerformanceOutput(BaseModel):
    performance_trend: str
    burnout_assessment: BurnoutAssessment
    intervention: dict[str, Any] | None
    recommendation: dict[str, Any]
    next_action: str = "send_to_adaptation_agent"


class PlanChanges(BaseModel):
    removed_days: list[str] = Field(default_factory=list)
    added_days: list[str] = Field(default_factory=list)
    reason: str | None = None


class AdjustmentSummary(BaseModel):
    adjustment_type: str
    rationale: str
    requires_confirmation: bool = False


class LearnedCapacity(BaseModel):
    capacity: float | None
    confidence: str
    weeks_analyzed: int


class LearnedPatterns(BaseModel):
    time_preferences: dict[str, Any] = Field(default_factory=dict)
    day_energy_patterns: dict[str, Any] = Field(default_factory=dict)
    session_preferences: dict[str, Any] = Field(default_factory=dict)
    learning_velocity: dict[str, Any] = Field(default_factory=dict)
    stress_triggers: list[str] = Field(default_factory=list)
    recovery_patterns: dict[str, Any] = Field(default_factory=dict)
    preferred_days: list[str] = Field(default_factory=list)
    avoided_days: list[str] = Field(default_factory=list)
    optimal_session_length: float | None = None


class AgentGuidance(BaseModel):
    pattern_agent_hints: dict[str, Any] = Field(default_factory=dict)
    performance_agent_adjustments: dict[str, Any] = Field(default_factory=dict)
    response_tone_recommendation: str = "neutral"
    focus_areas: list[str] = Field(default_factory=list)
    avoid_topics: list[str] = Field(default_factory=list)


class ReasoningTrace(BaseModel):
    observation: str
    analysis: str
    decision: str
    confidence: float
    alternative_options: list[str] = Field(default_factory=list)


class NextWeekPlan(BaseModel):
    weekly_hours: float
    daily_hours: float
    learning_days: list[str]
    changes_from_current: PlanChanges | None = None


class AdaptationOutput(BaseModel):
    next_week_plan: NextWeekPlan
    adjustment_summary: AdjustmentSummary
    learned_capacity: LearnedCapacity
    learned_patterns: LearnedPatterns | None = None
    agent_guidance: AgentGuidance | None = None
    reasoning_trace: ReasoningTrace | None = None
    next_action: str = "send_to_response_styling"
