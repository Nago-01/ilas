from sqladmin import Admin, ModelView
from sqlalchemy import create_engine

from app.core.config import get_config
from app.models.models import (
    Base,
    Checkin,
    DailyLog,
    PerformanceSnapshot,
    Plan,
    PlanHistory,
    Profile,
    Skill,
    UserPattern,
)

config = get_config()

sync_db_url = config.database_url.replace("+asyncpg", "")
engine = create_engine(sync_db_url, pool_pre_ping=True)


class ProfileAdmin(ModelView, model=Profile):
    column_list = [Profile.id, Profile.name, Profile.email, Profile.profile_type, Profile.created_at]
    column_searchable_list = [Profile.name, Profile.email]
    column_default_sort = [("created_at", True)]
    name = "User"
    name_plural = "Users"
    icon = "fa-solid fa-user"


class PlanAdmin(ModelView, model=Plan):
    column_list = [
        Plan.id,
        Plan.user_id,
        Plan.skills,
        Plan.weekly_hours,
        Plan.daily_hours,
        Plan.learning_days,
        Plan.is_active,
        Plan.created_at,
    ]
    column_searchable_list = [Plan.user_id]
    column_default_sort = [("created_at", True)]
    name = "Learning Plan"
    name_plural = "Learning Plans"
    icon = "fa-solid fa-clipboard-list"


class DailyLogAdmin(ModelView, model=DailyLog):
    column_list = [
        DailyLog.id,
        DailyLog.user_id,
        DailyLog.log_date,
        DailyLog.hours_logged,
        DailyLog.notes,
        DailyLog.created_at,
    ]
    column_searchable_list = [DailyLog.user_id]
    column_default_sort = [("log_date", True)]
    name = "Daily Log"
    name_plural = "Daily Logs"
    icon = "fa-solid fa-clock"


class CheckinAdmin(ModelView, model=Checkin):
    column_list = [
        Checkin.id,
        Checkin.user_id,
        Checkin.week_number,
        Checkin.stress_level,
        Checkin.what_worked,
        Checkin.what_didnt_work,
        Checkin.delay_category,
        Checkin.responded_at,
    ]
    column_searchable_list = [Checkin.user_id]
    column_default_sort = [("responded_at", True)]
    name = "Check-in"
    name_plural = "Check-ins"
    icon = "fa-solid fa-clipboard-check"


class PerformanceSnapshotAdmin(ModelView, model=PerformanceSnapshot):
    column_list = [
        PerformanceSnapshot.id,
        PerformanceSnapshot.user_id,
        PerformanceSnapshot.week_number,
        PerformanceSnapshot.completion_rate,
        PerformanceSnapshot.consistency_score,
        PerformanceSnapshot.pattern,
        PerformanceSnapshot.burnout_score,
        PerformanceSnapshot.trend,
        PerformanceSnapshot.created_at,
    ]
    column_searchable_list = [PerformanceSnapshot.user_id]
    column_default_sort = [("created_at", True)]
    name = "Performance Snapshot"
    name_plural = "Performance Snapshots"
    icon = "fa-solid fa-chart-line"


class UserPatternAdmin(ModelView, model=UserPattern):
    column_list = [
        UserPattern.id,
        UserPattern.user_id,
        UserPattern.confidence_score,
        UserPattern.weeks_of_data,
        UserPattern.optimal_session_length,
        UserPattern.preferred_days,
        UserPattern.avoided_days,
        UserPattern.created_at,
    ]
    column_searchable_list = [UserPattern.user_id]
    name = "User Pattern"
    name_plural = "User Patterns"
    icon = "fa-solid fa-brain"


class PlanHistoryAdmin(ModelView, model=PlanHistory):
    column_list = [
        PlanHistory.id,
        PlanHistory.user_id,
        PlanHistory.adjustment_type,
        PlanHistory.previous_weekly_hours,
        PlanHistory.new_weekly_hours,
        PlanHistory.rationale,
        PlanHistory.created_at,
    ]
    column_searchable_list = [PlanHistory.user_id]
    column_default_sort = [("created_at", True)]
    name = "Plan History"
    name_plural = "Plan History"
    icon = "fa-solid fa-history"


class SkillAdmin(ModelView, model=Skill):
    column_list = [Skill.id, Skill.name, Skill.category]
    column_searchable_list = [Skill.name]
    name = "Skill"
    name_plural = "Skills"
    icon = "fa-solid fa-graduation-cap"


def mount_admin(app) -> Admin:
    admin = Admin(app, engine, title="ILAS Admin Panel")
    admin.add_view(ProfileAdmin)
    admin.add_view(PlanAdmin)
    admin.add_view(DailyLogAdmin)
    admin.add_view(CheckinAdmin)
    admin.add_view(PerformanceSnapshotAdmin)
    admin.add_view(UserPatternAdmin)
    admin.add_view(PlanHistoryAdmin)
    admin.add_view(SkillAdmin)
    return admin
