import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Target, ChevronRight, AlertTriangle } from 'lucide-react'
import { useOnboarding } from '@/hooks/useApi'
import { useAuthStore } from '@/stores/authStore'
import { SKILL_OPTIONS, HOURS_OPTIONS, DAYS_OF_WEEK } from '@/types'

const OVERAMBITIOUS_THRESHOLDS: Record<string, number> = {
  student: 20,
  employee: 15,
  other: 15,
}

export default function Onboarding() {
  const [step, setStep] = useState(1)
  const [rawGoals, setRawGoals] = useState('')
  const [selectedSkills, setSelectedSkills] = useState<string[]>([])
  const [hoursPerWeek, setHoursPerWeek] = useState<number | null>(null)
  const [availableDays, setAvailableDays] = useState<string[]>(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'])
  const [error, setError] = useState('')
  const [validationResult, setValidationResult] = useState<{
    is_overambitious: boolean
    message?: string
    suggested_hours?: [number, number]
  } | null>(null)
  
  const navigate = useNavigate()
  const onboardingMutation = useOnboarding()
  const { user } = useAuthStore()
  
  const profileType = user?.profile_type || 'other'
  const threshold = OVERAMBITIOUS_THRESHOLDS[profileType] || 15
  const isOverambitious = hoursPerWeek !== null && hoursPerWeek > threshold
  
  const toggleSkill = (skill: string) => {
    setSelectedSkills((prev) =>
      prev.includes(skill)
        ? prev.filter((s) => s !== skill)
        : [...prev, skill]
    )
  }
  
  const toggleDay = (day: string) => {
    setAvailableDays((prev) =>
      prev.includes(day)
        ? prev.filter((d) => d !== day)
        : [...prev, day]
    )
  }
  
  const handleSubmit = async () => {
    setError('')
    
    if (selectedSkills.length === 0) {
      setError('Please select at least one skill to learn')
      return
    }
    
    if (availableDays.length === 0) {
      setError('Please select at least one learning day')
      return
    }
    
    try {
      const response = await onboardingMutation.mutateAsync({
        raw_goals: rawGoals || null,
        selected_skills: selectedSkills,
        hours_per_week: hoursPerWeek,
        available_days: availableDays,
        confirm_overambitious: false,
      })
      
      if (response?.baseline_plan?.validation_status?.is_overambitious) {
        setValidationResult({
          is_overambitious: true,
          message: response.baseline_plan.validation_status.message,
          suggested_hours: response.baseline_plan.validation_status.suggested_hours,
        })
      } else {
        navigate('/')
      }
    } catch (err: unknown) {
      let errorMessage = 'Failed to create plan'
      if (err && typeof err === 'object' && 'response' in err) {
        const axiosError = err as { response?: { data?: { detail?: string }; status?: number } }
        if (axiosError.response?.status === 400 && axiosError.response?.data?.detail?.includes('already has an active plan')) {
          navigate('/')
          return
        }
        if (axiosError.response?.data?.detail) {
          errorMessage = axiosError.response.data.detail
        }
      } else if (err instanceof Error) {
        errorMessage = err.message
      }
      setError(errorMessage)
    }
  }
  
  const handleAcceptSuggestion = async () => {
    const suggestedHours = validationResult?.suggested_hours?.[1] || threshold
    setHoursPerWeek(suggestedHours)
    setValidationResult(null)
    
    try {
      await onboardingMutation.mutateAsync({
        raw_goals: rawGoals || null,
        selected_skills: selectedSkills,
        hours_per_week: suggestedHours,
        available_days: availableDays,
        confirm_overambitious: true,
      })
      navigate('/')
    } catch (err: unknown) {
      let errorMessage = 'Failed to create plan'
      if (err && typeof err === 'object' && 'response' in err) {
        const axiosError = err as { response?: { data?: { detail?: string }; status?: number } }
        if (axiosError.response?.status === 400 && axiosError.response?.data?.detail?.includes('already has an active plan')) {
          navigate('/')
          return
        }
        if (axiosError.response?.data?.detail) {
          errorMessage = axiosError.response.data.detail
        }
      }
      setError(errorMessage)
    }
  }
  
  const handleProceedAnyway = async () => {
    setValidationResult(null)
    try {
      await onboardingMutation.mutateAsync({
        raw_goals: rawGoals || null,
        selected_skills: selectedSkills,
        hours_per_week: hoursPerWeek,
        available_days: availableDays,
        confirm_overambitious: true,
      })
      navigate('/')
    } catch (err: unknown) {
      let errorMessage = 'Failed to create plan'
      if (err && typeof err === 'object' && 'response' in err) {
        const axiosError = err as { response?: { data?: { detail?: string }; status?: number } }
        if (axiosError.response?.status === 400 && axiosError.response?.data?.detail?.includes('already has an active plan')) {
          navigate('/')
          return
        }
        if (axiosError.response?.data?.detail) {
          errorMessage = axiosError.response.data.detail
        }
      }
      setError(errorMessage)
    }
  }
  
  if (validationResult) {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="card">
          <div className="text-center py-6">
            <div className="w-20 h-20 bg-amber-100 dark:bg-amber-900/40 rounded-full flex items-center justify-center mx-auto mb-6">
              <AlertTriangle className="w-10 h-10 text-amber-600 dark:text-amber-400" />
            </div>
            <h2 className="text-2xl font-bold text-surface-900 dark:text-surface-100 mb-4">
              Hold on! That's ambitious
            </h2>
            <div className="bg-amber-50 dark:bg-amber-900/30 border-2 border-amber-300 dark:border-amber-700 rounded-xl p-5 mb-6">
              <p className="text-lg text-amber-900 dark:text-amber-100 leading-relaxed">
                {validationResult.message}
              </p>
            </div>
            
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <button
                onClick={handleAcceptSuggestion}
                className="btn btn-primary px-8"
              >
                Accept Suggestion ({validationResult.suggested_hours?.[1]}h/week)
              </button>
              <button
                onClick={handleProceedAnyway}
                className="btn btn-secondary"
              >
                Proceed with {hoursPerWeek}h anyway
              </button>
            </div>
          </div>
        </div>
      </div>
    )
  }
  
  const renderStep = () => {
    switch (step) {
      case 1:
        return (
          <div className="space-y-6">
            <div className="text-center">
              <div className="w-16 h-16 bg-primary-100 dark:bg-primary-900/30 rounded-2xl flex items-center justify-center mx-auto mb-4">
                <Target className="w-8 h-8 text-primary-600 dark:text-primary-400" />
              </div>
              <h2 className="text-2xl font-bold text-surface-900 dark:text-surface-100 mb-2">
                What do you want to learn?
              </h2>
              <p className="text-surface-600 dark:text-surface-400">
                Tell us your learning goals in your own words
              </p>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-2">
                Describe your learning goal (optional)
              </label>
              <textarea
                value={rawGoals}
                onChange={(e) => setRawGoals(e.target.value)}
                placeholder="e.g., I want to learn Python for data analysis..."
                className="input min-h-[100px]"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-2">
                Select skills to learn
              </label>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {SKILL_OPTIONS.map((skill) => (
                  <button
                    key={skill}
                    type="button"
                    onClick={() => toggleSkill(skill)}
                    className={`px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 ${
                      selectedSkills.includes(skill)
                        ? 'bg-primary-600 text-white shadow-sm'
                        : 'bg-surface-100 dark:bg-surface-800 text-surface-700 dark:text-surface-300 hover:bg-surface-200 dark:hover:bg-surface-700'
                    }`}
                  >
                    {skill}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )
      
      case 2:
        return (
          <div className="space-y-6">
            <div className="text-center">
              <h2 className="text-2xl font-bold text-surface-900 dark:text-surface-100 mb-2">
                How much time can you commit?
              </h2>
              <p className="text-surface-600 dark:text-surface-400">
                Choose a realistic weekly commitment to avoid burnout
              </p>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-2">
                Hours per week
              </label>
              <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
                {HOURS_OPTIONS.map((hours) => {
                  const isHigh = hours > threshold
                  return (
                    <button
                      key={hours}
                      type="button"
                      onClick={() => setHoursPerWeek(hours)}
                      className={`px-3 py-3 rounded-xl text-sm font-medium transition-all duration-200 relative ${
                        hoursPerWeek === hours
                          ? isHigh
                            ? 'bg-amber-500 text-white shadow-md ring-2 ring-amber-300'
                            : 'bg-primary-600 text-white shadow-md ring-2 ring-primary-300'
                          : isHigh
                            ? 'bg-amber-100 dark:bg-amber-900/50 text-amber-800 dark:text-amber-200 hover:bg-amber-200 dark:hover:bg-amber-900/70 border-2 border-amber-300 dark:border-amber-700'
                            : 'bg-surface-100 dark:bg-surface-800 text-surface-700 dark:text-surface-300 hover:bg-surface-200 dark:hover:bg-surface-700 border-2 border-transparent'
                      }`}
                    >
                      {hours}h
                      {isHigh && hoursPerWeek !== hours && (
                        <span className="absolute -top-1 -right-1 w-3 h-3 bg-amber-500 rounded-full border-2 border-white dark:border-surface-900"></span>
                      )}
                    </button>
                  )
                })}
              </div>
              
              {hoursPerWeek === null && (
                <p className="text-sm text-surface-500 dark:text-surface-400 mt-2">
                  Default: 7.5 hours/week (1.5h per weekday)
                </p>
              )}
            </div>
            
            {isOverambitious && (
              <div className="bg-amber-100 dark:bg-amber-900/40 border-2 border-amber-400 dark:border-amber-600 p-5 rounded-xl">
                <div className="flex items-start gap-4">
                  <div className="w-10 h-10 bg-amber-400 dark:bg-amber-600 rounded-full flex items-center justify-center flex-shrink-0">
                    <AlertTriangle className="w-5 h-5 text-white" />
                  </div>
                  <div>
                    <p className="font-bold text-lg text-amber-900 dark:text-amber-100">
                      That's quite ambitious!
                    </p>
                    <p className="text-base text-amber-800 dark:text-amber-200 mt-2 leading-relaxed">
                      For your profile (<span className="font-semibold">{profileType}</span>), we recommend <span className="font-bold">{(threshold * 0.8).toFixed(1)}-{threshold} hours/week</span> to maintain consistency and prevent burnout.
                    </p>
                  </div>
                </div>
              </div>
            )}
            
            <div>
              <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-2">
                Which days work best for you?
              </label>
              <div className="grid grid-cols-4 sm:grid-cols-7 gap-2">
                {DAYS_OF_WEEK.map((day) => (
                  <button
                    key={day}
                    type="button"
                    onClick={() => toggleDay(day)}
                    className={`px-2 py-3 rounded-xl text-xs sm:text-sm font-medium transition-all duration-200 ${
                      availableDays.includes(day)
                        ? 'bg-primary-600 text-white shadow-sm'
                        : 'bg-surface-100 dark:bg-surface-800 text-surface-700 dark:text-surface-300 hover:bg-surface-200 dark:hover:bg-surface-700'
                    }`}
                  >
                    {day.slice(0, 3)}
                  </button>
                ))}
              </div>
            </div>
            
            {hoursPerWeek && availableDays.length > 0 && (
              <div className={`p-5 rounded-xl ${
                isOverambitious 
                  ? 'bg-amber-100 dark:bg-amber-900/40 border-2 border-amber-400 dark:border-amber-600'
                  : 'bg-primary-100 dark:bg-primary-900/30 border-2 border-primary-300 dark:border-primary-700'
              }`}>
                <p className={`text-base font-bold ${
                  isOverambitious 
                    ? 'text-amber-900 dark:text-amber-100'
                    : 'text-primary-900 dark:text-primary-100'
                }`}>
                  Your plan: {hoursPerWeek} hours/week = {(hoursPerWeek / availableDays.length).toFixed(1)} hours/session
                </p>
                <p className={`text-sm mt-2 font-medium ${
                  isOverambitious 
                    ? 'text-amber-700 dark:text-amber-300'
                    : 'text-primary-700 dark:text-primary-300'
                }`}>
                  On: {availableDays.join(', ')}
                </p>
              </div>
            )}
          </div>
        )
      
      default:
        return null
    }
  }
  
  return (
    <div className="max-w-2xl mx-auto">
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          {[1, 2].map((s) => (
            <div
              key={s}
              className={`flex-1 h-2 mx-1 rounded-full transition-colors duration-300 ${
                s <= step ? 'bg-primary-600' : 'bg-surface-200 dark:bg-surface-700'
              }`}
            />
          ))}
        </div>
        <p className="text-sm text-surface-500 dark:text-surface-400 text-center">Step {step} of 2</p>
      </div>
      
      <div className="card">
        {error && (
          <div className="bg-error-50 dark:bg-error-900/20 text-error-600 dark:text-error-400 px-4 py-3 rounded-lg mb-4 text-sm">
            {error}
          </div>
        )}
        
        {renderStep()}
        
        <div className="flex justify-between mt-8">
          {step > 1 ? (
            <button
              type="button"
              onClick={() => setStep(step - 1)}
              className="btn btn-secondary"
            >
              Back
            </button>
          ) : (
            <div />
          )}
          
          {step < 2 ? (
            <button
              type="button"
              onClick={() => setStep(step + 1)}
              disabled={selectedSkills.length === 0}
              className="btn btn-primary flex items-center gap-2"
            >
              Next
              <ChevronRight className="w-4 h-4" />
            </button>
          ) : (
            <button
              type="button"
              onClick={handleSubmit}
              disabled={onboardingMutation.isPending}
              className={`btn flex items-center gap-2 ${
                isOverambitious ? 'btn-accent' : 'btn-primary'
              }`}
            >
              {onboardingMutation.isPending ? 'Creating Plan...' : 
                isOverambitious ? 'Create Plan (Ambitious)' : 'Create My Plan'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
