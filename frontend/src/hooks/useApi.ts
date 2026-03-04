import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import api from '@/lib/api'
import type {
  AuthResponse,
  DashboardData,
  Plan,
  LogSummary,
  DailyLog,
  PendingCheckin,
  CheckinResponse,
  CheckinData,
} from '@/types'

export function useLogin() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: async (credentials: { email: string; password: string }) => {
      const { data } = await api.post<AuthResponse>('/auth/signin', credentials)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['user'] })
    },
  })
}

export function useSignup() {
  return useMutation({
    mutationFn: async (userData: { email: string; password: string; name: string; profile_type: string }) => {
      const { data } = await api.post<AuthResponse>('/auth/signup', userData)
      return data
    },
  })
}

export function useDashboard() {
  return useQuery({
    queryKey: ['dashboard'],
    queryFn: async () => {
      const { data } = await api.get<DashboardData>('/insights/dashboard')
      return data
    },
  })
}

export function usePlan() {
  return useQuery({
    queryKey: ['plan'],
    queryFn: async () => {
      const { data } = await api.get<Plan>('/plans/current')
      return data
    },
  })
}

export function useOnboarding() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: async (onboardingData: {
      raw_goals: string | null
      selected_skills: string[]
      hours_per_week: number | null
      available_days: string[]
      confirm_overambitious?: boolean
    }) => {
      const { data } = await api.post('/plans/onboard', onboardingData)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      queryClient.invalidateQueries({ queryKey: ['plan'] })
    },
  })
}

export function useLogs(startDate?: string, endDate?: string) {
  return useQuery({
    queryKey: ['logs', startDate, endDate],
    queryFn: async () => {
      const params = new URLSearchParams()
      if (startDate) params.append('start_date', startDate)
      if (endDate) params.append('end_date', endDate)
      const { data } = await api.get<LogSummary>(`/logs?${params.toString()}`)
      return data
    },
  })
}

export function useCreateLog() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: async (logData: { log_date: string; hours_logged: number; notes?: string }) => {
      const { data } = await api.post<DailyLog>('/logs', logData)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['logs'], refetchType: 'active' })
      queryClient.invalidateQueries({ queryKey: ['dashboard'], refetchType: 'active' })
    },
  })
}

export function usePendingCheckin() {
  return useQuery({
    queryKey: ['pending-checkin'],
    queryFn: async () => {
      const { data } = await api.get<PendingCheckin>('/checkins/pending')
      return data
    },
  })
}

export function useSubmitCheckin() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: async (checkinData: CheckinData) => {
      const { data } = await api.post<CheckinResponse>('/checkins', checkinData)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pending-checkin'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })
}

export function useCheckinHistory(limit = 10) {
  return useQuery({
    queryKey: ['checkin-history', limit],
    queryFn: async () => {
      const { data } = await api.get<{ checkins: CheckinResponse[] }>(`/checkins/history?limit=${limit}`)
      return data.checkins
    },
  })
}
