from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.agents.onboarding import OnboardingAgent
from app.api.dependencies import CurrentUser, Session
from app.models.models import Plan
from app.schemas.schemas import OnboardingOutput
from app.services.email import email_service

router = APIRouter(prefix="/plans", tags=["Plans"])


class CreatePlanRequest(BaseModel):
    raw_goals: str | None = None
    selected_skills: list[str] = Field(default_factory=list)
    hours_per_week: float | None = None
    available_days: list[str] = Field(default_factory=list)
    confirm_overambitious: bool = False


class PlanResponse(BaseModel):
    id: UUID
    skills: list[str]
    weekly_hours: float
    daily_hours: float
    learning_days: list[str]
    validation_status: dict
    is_active: bool
    created_at: datetime


@router.post("/onboard", response_model=OnboardingOutput)
async def onboard_user(
    request: CreatePlanRequest,
    current_user: CurrentUser,
    session: Session,
):
    result = await session.execute(
        select(Plan).where(Plan.user_id == current_user.id, Plan.is_active == True)
    )
    existing_plan = result.scalar_one_or_none()
    
    if existing_plan:
        raise HTTPException(
            status_code=400,
            detail="User already has an active plan. Use PUT /plans to update.",
        )
    
    agent = OnboardingAgent()
    
    agent_input = {
        "user_id": current_user.id,
        "name": current_user.name,
        "user_info": {
            "name": current_user.name,
            "profile_type": current_user.profile_type or "other",
        },
        "user_input": {
            "raw_goals": request.raw_goals,
            "selected_skills": request.selected_skills,
            "hours_per_week": request.hours_per_week,
            "available_days": request.available_days,
        },
        "onboarding_date": datetime.utcnow(),
    }
    
    output = await agent.execute(agent_input)

    output["user_profile"]["user_id"] = str(current_user.id)
    output["user_profile"]["onboarding_date"] = datetime.utcnow()

    validation_status = output["baseline_plan"]["validation_status"]
    if validation_status.get("is_overambitious") and not request.confirm_overambitious:
        return output

    plan = Plan(
        user_id=current_user.id,
        skills=output["baseline_plan"]["skills_to_learn"],
        weekly_hours=output["baseline_plan"]["total_weekly_hours"],
        daily_hours=output["baseline_plan"]["daily_hours"],
        learning_days=output["baseline_plan"]["learning_days"],
        validation_status=output["baseline_plan"]["validation_status"],
        is_active=True,
    )
    
    session.add(plan)
    await session.commit()
    await session.refresh(plan)

    if current_user.email:
        await email_service.send_welcome_email(
            to_email=current_user.email,
            user_name=current_user.name,
            plan_summary=output["baseline_plan"],
        )
    
    return output


@router.get("/current", response_model=PlanResponse)
async def get_current_plan(
    current_user: CurrentUser,
    session: Session,
):
    result = await session.execute(
        select(Plan).where(Plan.user_id == current_user.id, Plan.is_active == True)
    )
    plan = result.scalar_one_or_none()
    
    if not plan:
        raise HTTPException(status_code=404, detail="No active plan found")
    
    return PlanResponse(
        id=plan.id,
        skills=plan.skills,
        weekly_hours=plan.weekly_hours,
        daily_hours=plan.daily_hours,
        learning_days=plan.learning_days,
        validation_status=plan.validation_status,
        is_active=plan.is_active,
        created_at=plan.created_at,
    )


@router.put("/current", response_model=PlanResponse)
async def update_current_plan(
    request: CreatePlanRequest,
    current_user: CurrentUser,
    session: Session,
):
    result = await session.execute(
        select(Plan).where(Plan.user_id == current_user.id, Plan.is_active == True)
    )
    plan = result.scalar_one_or_none()
    
    if not plan:
        raise HTTPException(status_code=404, detail="No active plan found")
    
    if request.selected_skills:
        plan.skills = request.selected_skills
    
    if request.hours_per_week:
        plan.weekly_hours = request.hours_per_week
        plan.daily_hours = round(request.hours_per_week / len(plan.learning_days), 2)
    
    if request.available_days:
        plan.learning_days = request.available_days
        plan.daily_hours = round(plan.weekly_hours / len(request.available_days), 2)
    
    await session.commit()
    await session.refresh(plan)
    
    return PlanResponse(
        id=plan.id,
        skills=plan.skills,
        weekly_hours=plan.weekly_hours,
        daily_hours=plan.daily_hours,
        learning_days=plan.learning_days,
        validation_status=plan.validation_status,
        is_active=plan.is_active,
        created_at=plan.created_at,
    )
