import { useNavigate } from 'react-router-dom'
import { TrendingUp, Clock, Target, Calendar, Zap } from 'lucide-react'
import { useDashboard } from '@/hooks/useApi'
import { formatTime } from '@/lib/utils'

export default function Dashboard() {
  const navigate = useNavigate()
  const { data: dashboard, isLoading } = useDashboard()
  
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500"></div>
      </div>
    )
  }
  
  if (!dashboard?.has_plan) {
    return (
      <div className="text-center py-16">
        <div className="max-w-md mx-auto">
          <div className="w-20 h-20 bg-primary-100 dark:bg-primary-900/30 rounded-2xl flex items-center justify-center mx-auto mb-6">
            <Target className="w-10 h-10 text-primary-600 dark:text-primary-400" />
          </div>
          <h2 className="text-2xl font-bold text-surface-900 dark:text-surface-100 mb-3">
            Welcome to ILAS
          </h2>
          <p className="text-surface-600 dark:text-surface-400 mb-8 leading-relaxed">
            Let's set up your learning plan. Tell us what you want to learn and how much time you can commit.
          </p>
          <button
            onClick={() => navigate('/onboarding')}
            className="btn btn-primary"
          >
            Get Started
          </button>
        </div>
      </div>
    )
  }
  
  const { current_week, plan, trend, last_checkin } = dashboard
  
  const completionColor = 
    current_week?.completion_rate >= 100 ? 'bg-success-500' :
    current_week?.completion_rate >= 70 ? 'bg-primary-500' :
    current_week?.completion_rate >= 40 ? 'bg-warning-500' : 'bg-error-500'
  
  const patternColors: Record<string, string> = {
    stable: 'text-success-600 dark:text-success-400 bg-success-50 dark:bg-success-900/20',
    ambitious: 'text-primary-600 dark:text-primary-400 bg-primary-50 dark:bg-primary-900/20',
    overworking: 'text-warning-600 dark:text-warning-400 bg-warning-50 dark:bg-warning-900/20',
    struggling: 'text-error-600 dark:text-error-400 bg-error-50 dark:bg-error-900/20',
    moderate: 'text-surface-600 dark:text-surface-400 bg-surface-100 dark:bg-surface-800',
  }
  
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-surface-500 dark:text-surface-400 mt-1">
            Week {current_week?.week_number || 1} Progress
          </p>
        </div>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="stat-card">
          <div className="stat-icon bg-primary-100 dark:bg-primary-900/30">
            <Clock className="w-6 h-6 text-primary-600 dark:text-primary-400" />
          </div>
          <div>
            <p className="text-sm text-surface-500 dark:text-surface-400">Hours Logged</p>
            <p className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {formatTime(current_week?.total_hours || 0)}
            </p>
          </div>
        </div>
        
        <div className="stat-card">
          <div className="stat-icon bg-success-100 dark:bg-success-600/20">
            <Target className="w-6 h-6 text-success-600 dark:text-success-400" />
          </div>
          <div>
            <p className="text-sm text-surface-500 dark:text-surface-400">Completion</p>
            <p className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {Math.round(current_week?.completion_rate || 0)}%
            </p>
          </div>
        </div>
        
        <div className="stat-card">
          <div className="stat-icon bg-accent-100 dark:bg-accent-900/30">
            <Calendar className="w-6 h-6 text-accent-600 dark:text-accent-400" />
          </div>
          <div>
            <p className="text-sm text-surface-500 dark:text-surface-400">Days Active</p>
            <p className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {current_week?.days_active || 0} / {current_week?.planned_days || 5}
            </p>
          </div>
        </div>
        
        <div className="stat-card">
          <div className={`stat-icon ${patternColors[last_checkin?.pattern || 'moderate'].split(' ').slice(2).join(' ')}`}>
            <TrendingUp className="w-6 h-6" />
          </div>
          <div>
            <p className="text-sm text-surface-500 dark:text-surface-400">Pattern</p>
            <p className={`text-lg font-bold capitalize ${patternColors[last_checkin?.pattern || 'moderate'].split(' ').slice(0, 2).join(' ')}`}>
              {last_checkin?.pattern || 'Starting'}
            </p>
          </div>
        </div>
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="text-lg font-semibold text-surface-900 dark:text-surface-100 mb-4">Your Plan</h3>
          <div className="space-y-4">
            <div>
              <p className="text-sm text-surface-500 dark:text-surface-400 mb-2">Skills</p>
              <div className="flex flex-wrap gap-2">
                {plan?.skills.map((skill) => (
                  <span
                    key={skill}
                    className="badge badge-primary"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="p-3 bg-surface-50 dark:bg-surface-800 rounded-lg">
                <p className="text-sm text-surface-500 dark:text-surface-400">Weekly Hours</p>
                <p className="font-semibold text-surface-900 dark:text-surface-100">{plan?.weekly_hours} hours</p>
              </div>
              <div className="p-3 bg-surface-50 dark:bg-surface-800 rounded-lg">
                <p className="text-sm text-surface-500 dark:text-surface-400">Daily Commitment</p>
                <p className="font-semibold text-surface-900 dark:text-surface-100">{plan?.daily_hours} hours</p>
              </div>
            </div>
            <div className="p-3 bg-surface-50 dark:bg-surface-800 rounded-lg">
              <p className="text-sm text-surface-500 dark:text-surface-400 mb-1">Learning Days</p>
              <p className="font-medium text-surface-900 dark:text-surface-100">{plan?.learning_days.join(', ')}</p>
            </div>
          </div>
        </div>
        
        <div className="card">
          <h3 className="text-lg font-semibold text-surface-900 dark:text-surface-100 mb-4">Progress Trend</h3>
          {trend && trend.length > 0 ? (
            <div className="space-y-3">
              {trend.map((week) => (
                <div
                  key={week.week}
                  className="flex items-center justify-between py-2 border-b border-surface-100 dark:border-surface-800 last:border-0"
                >
                  <span className="text-sm text-surface-600 dark:text-surface-400">Week {week.week}</span>
                  <div className="flex items-center gap-3">
                    <div className="w-32 progress-bar">
                      <div
                        className={`progress-bar-fill ${completionColor}`}
                        style={{ width: `${Math.min(week.completion_rate || 0, 100)}%` }}
                      />
                    </div>
                    <span className="text-sm font-medium w-12 text-right text-surface-900 dark:text-surface-100">
                      {Math.round(week.completion_rate || 0)}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <p className="text-surface-500 dark:text-surface-400">
                Complete your first week to see trends
              </p>
            </div>
          )}
        </div>
      </div>
      
      <div className="card bg-gradient-to-r from-primary-600 to-primary-700 dark:from-primary-700 dark:to-primary-800 border-0">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-white mb-1">Ready to log today's progress?</h3>
            <p className="text-primary-100 text-sm">Stay consistent and keep building momentum</p>
          </div>
          <button
            onClick={() => navigate('/log')}
            className="btn bg-white text-primary-700 hover:bg-primary-50 shadow-sm"
          >
            <Zap className="w-4 h-4" />
            Log Time
          </button>
        </div>
      </div>
    </div>
  )
}
