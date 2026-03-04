export interface User {
  id: string
  name: string
  email: string
  profile_type: string
  is_admin: boolean
}

export interface Plan {
  id: string
  skills: string[]
  weekly_hours: number
  daily_hours: number
  learning_days: string[]
  validation_status: ValidationStatus
  is_active: boolean
  created_at: string
}

export interface ValidationStatus {
  is_overambitious: boolean
  flag: string
  approved_hours: number | null
  suggested_hours: [number, number] | null
  message: string | null
}

export interface DailyLog {
  id: string
  user_id: string
  log_date: string
  hours_logged: number
  notes: string | null
  created_at: string
}

export interface LogSummary {
  total_hours: number
  days_logged: number
  average_hours: number
  logs: DailyLog[]
}

export interface CheckinData {
  week_number: number
  stress_level: number
  what_worked: string | null
  what_didnt_work: string | null
}

export interface CheckinResponse {
  id: string
  week_number: number
  stress_level: number
  what_worked: string | null
  what_didnt_work: string | null
  responded_at: string
  message: MessageTemplate
}

export interface MessageTemplate {
  opening: string
  body: string
  closing: string
}

export interface DashboardData {
  has_plan: boolean
  message?: string
  current_week?: {
    week_number: number
    total_hours: number
    planned_hours: number
    completion_rate: number
    days_active: number
    planned_days: number
  }
  plan?: {
    skills: string[]
    weekly_hours: number
    daily_hours: number
    learning_days: string[]
  }
  trend?: Array<{
    week: number
    completion_rate: number
    pattern: string
  }>
  last_checkin?: {
    week_number: number
    stress_level: number
    pattern: string
  } | null
}

export interface PendingCheckin {
  pending: boolean
  week_number: number
  submitted: boolean
  questions?: string[]
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export const SKILL_OPTIONS = [
  'Python',
  'JavaScript',
  'TypeScript',
  'React',
  'Node.js',
  'SQL',
  'Data Science',
  'Machine Learning',
  'DevOps',
  'Cloud Computing',
  'UI/UX Design',
  'Product Management',
  'Digital Marketing',
  'Copywriting',
  'Public Speaking',
  'Finance',
  'Photography',
  'Music Production',
  'Language Learning',
  'Others',
] as const

export const HOURS_OPTIONS = [5, 7.5, 10, 15, 20, 30] as const

export const DAYS_OF_WEEK = [
  'Monday',
  'Tuesday',
  'Wednesday',
  'Thursday',
  'Friday',
  'Saturday',
  'Sunday',
] as const

export const PROFILE_TYPES = [
  { value: 'student', label: 'Student' },
  { value: 'employee', label: 'Working Professional' },
  { value: 'other', label: 'Other' },
] as const
