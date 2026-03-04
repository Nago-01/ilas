import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Users, Activity, CheckCircle, Clock, TrendingUp, AlertTriangle, Search, ChevronRight } from 'lucide-react'
import api from '@/lib/api'

interface SystemStats {
  total_users: number
  active_users_7d: number
  total_plans: number
  total_logs: number
  total_checkins: number
  avg_completion_rate: number
  avg_stress_level: number
}

interface UserSummary {
  id: string
  name: string
  email: string | null
  profile_type: string | null
  has_plan: boolean
  total_hours: number
  checkins_count: number
  created_at: string
}

interface RecentActivity {
  type: string
  user_name: string
  user_email: string | null
  details: string
  timestamp: string
}

interface PatternsDistribution {
  counts: Record<string, number>
  percentages: Record<string, number>
  total_snapshots: number
}

export default function AdminDashboard() {
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedUserId, setSelectedUserId] = useState<string | null>(null)

  const { data: stats, isLoading: statsLoading } = useQuery<SystemStats>({
    queryKey: ['admin-stats'],
    queryFn: async () => {
      const response = await api.get('/admin/stats')
      return response.data
    },
  })

  const { data: users, isLoading: usersLoading } = useQuery<UserSummary[]>({
    queryKey: ['admin-users', searchQuery],
    queryFn: async () => {
      const params = new URLSearchParams()
      if (searchQuery) params.append('search', searchQuery)
      const response = await api.get(`/admin/users?${params.toString()}`)
      return response.data
    },
  })

  const { data: activity } = useQuery<RecentActivity[]>({
    queryKey: ['admin-activity'],
    queryFn: async () => {
      const response = await api.get('/admin/activity?limit=10')
      return response.data
    },
  })

  const { data: patterns } = useQuery<PatternsDistribution>({
    queryKey: ['admin-patterns'],
    queryFn: async () => {
      const response = await api.get('/admin/patterns-distribution')
      return response.data
    },
  })

  const { data: userDetail } = useQuery({
    queryKey: ['admin-user-detail', selectedUserId],
    queryFn: async () => {
      if (!selectedUserId) return null
      const response = await api.get(`/admin/users/${selectedUserId}`)
      return response.data
    },
    enabled: !!selectedUserId,
  })

  if (statsLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500"></div>
      </div>
    )
  }

  const patternColors: Record<string, string> = {
    stable: 'bg-success-500',
    ambitious: 'bg-primary-500',
    overworking: 'bg-warning-500',
    struggling: 'bg-error-500',
    moderate: 'bg-surface-400',
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-surface-900 dark:text-surface-100">Admin Dashboard</h1>
          <p className="text-surface-500 dark:text-surface-400 mt-1">Monitor system health and user activity</p>
        </div>
        <a
          href="http://localhost:8000/admin"
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-primary"
        >
          Open SQLAdmin
        </a>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="stat-card">
          <div className="stat-icon bg-primary-100 dark:bg-primary-900/30">
            <Users className="w-6 h-6 text-primary-600 dark:text-primary-400" />
          </div>
          <div>
            <p className="text-sm text-surface-500 dark:text-surface-400">Total Users</p>
            <p className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {stats?.total_users || 0}
            </p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon bg-success-100 dark:bg-success-600/20">
            <Activity className="w-6 h-6 text-success-600 dark:text-success-400" />
          </div>
          <div>
            <p className="text-sm text-surface-500 dark:text-surface-400">Active (7 days)</p>
            <p className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {stats?.active_users_7d || 0}
            </p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon bg-accent-100 dark:bg-accent-900/30">
            <TrendingUp className="w-6 h-6 text-accent-600 dark:text-accent-400" />
          </div>
          <div>
            <p className="text-sm text-surface-500 dark:text-surface-400">Avg Completion</p>
            <p className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {stats?.avg_completion_rate?.toFixed(0) || 0}%
            </p>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon bg-warning-100 dark:bg-warning-900/30">
            <AlertTriangle className="w-6 h-6 text-warning-600 dark:text-warning-400" />
          </div>
          <div>
            <p className="text-sm text-surface-500 dark:text-surface-400">Avg Stress Level</p>
            <p className="text-2xl font-bold text-surface-900 dark:text-surface-100">
              {stats?.avg_stress_level?.toFixed(1) || 0}/10
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-surface-900 dark:text-surface-100">Users</h3>
            <div className="relative">
              <Search className="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-surface-400" />
              <input
                type="text"
                placeholder="Search users..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10 pr-4 py-2 border border-surface-200 dark:border-surface-700 rounded-lg bg-white dark:bg-surface-800 text-surface-900 dark:text-surface-100 text-sm"
              />
            </div>
          </div>

          {usersLoading ? (
            <div className="text-center py-8 text-surface-500">Loading...</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-surface-200 dark:border-surface-700">
                    <th className="text-left py-3 px-4 text-sm font-medium text-surface-500 dark:text-surface-400">Name</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-surface-500 dark:text-surface-400">Email</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-surface-500 dark:text-surface-400">Plan</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-surface-500 dark:text-surface-400">Hours</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-surface-500 dark:text-surface-400">Check-ins</th>
                    <th className="text-left py-3 px-4 text-sm font-medium text-surface-500 dark:text-surface-400"></th>
                  </tr>
                </thead>
                <tbody>
                  {users?.map((user) => (
                    <tr
                      key={user.id}
                      className="border-b border-surface-100 dark:border-surface-800 hover:bg-surface-50 dark:hover:bg-surface-800/50 cursor-pointer"
                      onClick={() => setSelectedUserId(user.id)}
                    >
                      <td className="py-3 px-4">
                        <div>
                          <p className="font-medium text-surface-900 dark:text-surface-100">{user.name}</p>
                          <p className="text-xs text-surface-500 dark:text-surface-400 capitalize">{user.profile_type || 'N/A'}</p>
                        </div>
                      </td>
                      <td className="py-3 px-4 text-sm text-surface-600 dark:text-surface-400">{user.email || 'N/A'}</td>
                      <td className="py-3 px-4">
                        {user.has_plan ? (
                          <CheckCircle className="w-5 h-5 text-success-500" />
                        ) : (
                          <span className="text-surface-400">-</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-sm text-surface-600 dark:text-surface-400">{user.total_hours.toFixed(1)}</td>
                      <td className="py-3 px-4 text-sm text-surface-600 dark:text-surface-400">{user.checkins_count}</td>
                      <td className="py-3 px-4">
                        <ChevronRight className="w-4 h-4 text-surface-400" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="space-y-6">
          <div className="card">
            <h3 className="text-lg font-semibold text-surface-900 dark:text-surface-100 mb-4">Pattern Distribution</h3>
            {patterns && patterns.total_snapshots > 0 ? (
              <div className="space-y-3">
                {Object.entries(patterns.percentages).map(([pattern, percentage]) => (
                  <div key={pattern}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="capitalize text-surface-600 dark:text-surface-400">{pattern}</span>
                      <span className="text-surface-900 dark:text-surface-100">{percentage}%</span>
                    </div>
                    <div className="w-full bg-surface-200 dark:bg-surface-700 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full ${patternColors[pattern] || 'bg-surface-400'}`}
                        style={{ width: `${percentage}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-surface-500 dark:text-surface-400 text-sm">No pattern data yet</p>
            )}
          </div>

          <div className="card">
            <h3 className="text-lg font-semibold text-surface-900 dark:text-surface-100 mb-4">Recent Activity</h3>
            {activity && activity.length > 0 ? (
              <div className="space-y-3">
                {activity.slice(0, 8).map((item, index) => (
                  <div key={index} className="flex items-start gap-3 text-sm">
                    <div className={`mt-1 w-2 h-2 rounded-full ${item.type === 'log' ? 'bg-primary-500' : 'bg-success-500'}`} />
                    <div className="flex-1 min-w-0">
                      <p className="text-surface-900 dark:text-surface-100 font-medium truncate">{item.user_name}</p>
                      <p className="text-surface-500 dark:text-surface-400 truncate">{item.details}</p>
                      <p className="text-xs text-surface-400 dark:text-surface-500">
                        {new Date(item.timestamp).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-surface-500 dark:text-surface-400 text-sm">No recent activity</p>
            )}
          </div>
        </div>
      </div>

      {selectedUserId && userDetail && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50" onClick={() => setSelectedUserId(null)}>
          <div className="bg-white dark:bg-surface-900 rounded-xl shadow-xl max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-bold text-surface-900 dark:text-surface-100">User Details</h2>
                <button onClick={() => setSelectedUserId(null)} className="text-surface-500 hover:text-surface-700 dark:hover:text-surface-300">
                  &times;
                </button>
              </div>

              <div className="grid grid-cols-2 gap-4 mb-6">
                <div>
                  <p className="text-sm text-surface-500 dark:text-surface-400">Name</p>
                  <p className="font-medium text-surface-900 dark:text-surface-100">{userDetail.name}</p>
                </div>
                <div>
                  <p className="text-sm text-surface-500 dark:text-surface-400">Email</p>
                  <p className="font-medium text-surface-900 dark:text-surface-100">{userDetail.email || 'N/A'}</p>
                </div>
                <div>
                  <p className="text-sm text-surface-500 dark:text-surface-400">Profile Type</p>
                  <p className="font-medium text-surface-900 dark:text-surface-100 capitalize">{userDetail.profile_type || 'N/A'}</p>
                </div>
                <div>
                  <p className="text-sm text-surface-500 dark:text-surface-400">Joined</p>
                  <p className="font-medium text-surface-900 dark:text-surface-100">
                    {new Date(userDetail.created_at).toLocaleDateString()}
                  </p>
                </div>
              </div>

              {userDetail.plan && (
                <div className="mb-6">
                  <h3 className="font-semibold text-surface-900 dark:text-surface-100 mb-3">Current Plan</h3>
                  <div className="bg-surface-50 dark:bg-surface-800 rounded-lg p-4">
                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <p className="text-surface-500 dark:text-surface-400">Skills</p>
                        <p className="text-surface-900 dark:text-surface-100">{userDetail.plan.skills?.join(', ')}</p>
                      </div>
                      <div>
                        <p className="text-surface-500 dark:text-surface-400">Weekly Hours</p>
                        <p className="text-surface-900 dark:text-surface-100">{userDetail.plan.weekly_hours}h</p>
                      </div>
                      <div>
                        <p className="text-surface-500 dark:text-surface-400">Daily Hours</p>
                        <p className="text-surface-900 dark:text-surface-100">{userDetail.plan.daily_hours}h</p>
                      </div>
                      <div>
                        <p className="text-surface-500 dark:text-surface-400">Learning Days</p>
                        <p className="text-surface-900 dark:text-surface-100">{userDetail.plan.learning_days?.join(', ')}</p>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {userDetail.patterns && (
                <div className="mb-6">
                  <h3 className="font-semibold text-surface-900 dark:text-surface-100 mb-3">Learned Patterns</h3>
                  <div className="bg-surface-50 dark:bg-surface-800 rounded-lg p-4">
                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <p className="text-surface-500 dark:text-surface-400">Confidence Score</p>
                        <p className="text-surface-900 dark:text-surface-100">{(userDetail.patterns.confidence_score * 100).toFixed(0)}%</p>
                      </div>
                      <div>
                        <p className="text-surface-500 dark:text-surface-400">Weeks of Data</p>
                        <p className="text-surface-900 dark:text-surface-100">{userDetail.patterns.weeks_of_data}</p>
                      </div>
                      <div>
                        <p className="text-surface-500 dark:text-surface-400">Optimal Session</p>
                        <p className="text-surface-900 dark:text-surface-100">{userDetail.patterns.optimal_session_length}h</p>
                      </div>
                      <div>
                        <p className="text-surface-500 dark:text-surface-400">Preferred Days</p>
                        <p className="text-surface-900 dark:text-surface-100">{userDetail.patterns.preferred_days?.join(', ')}</p>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              <div className="grid grid-cols-2 gap-6">
                <div>
                  <h3 className="font-semibold text-surface-900 dark:text-surface-100 mb-3">Recent Logs</h3>
                  {userDetail.recent_logs?.length > 0 ? (
                    <div className="space-y-2">
                      {userDetail.recent_logs.slice(0, 5).map((log: any, i: number) => (
                        <div key={i} className="text-sm bg-surface-50 dark:bg-surface-800 rounded p-2">
                          <div className="flex justify-between">
                            <span className="text-surface-600 dark:text-surface-400">{log.date}</span>
                            <span className="font-medium text-surface-900 dark:text-surface-100">{log.hours}h</span>
                          </div>
                          {log.notes && <p className="text-xs text-surface-500 mt-1">{log.notes}</p>}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-surface-500 dark:text-surface-400">No logs yet</p>
                  )}
                </div>

                <div>
                  <h3 className="font-semibold text-surface-900 dark:text-surface-100 mb-3">Recent Check-ins</h3>
                  {userDetail.recent_checkins?.length > 0 ? (
                    <div className="space-y-2">
                      {userDetail.recent_checkins.slice(0, 5).map((checkin: any, i: number) => (
                        <div key={i} className="text-sm bg-surface-50 dark:bg-surface-800 rounded p-2">
                          <div className="flex justify-between">
                            <span className="text-surface-600 dark:text-surface-400">Week {checkin.week}</span>
                            <span className="font-medium text-surface-900 dark:text-surface-100">Stress: {checkin.stress_level}/10</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-surface-500 dark:text-surface-400">No check-ins yet</p>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="card bg-surface-50 dark:bg-surface-800/50">
        <div className="flex items-start gap-3">
          <Clock className="w-5 h-5 text-surface-400 mt-0.5" />
          <div>
            <h3 className="font-semibold text-surface-900 dark:text-surface-100">Quick Actions</h3>
            <p className="text-sm text-surface-600 dark:text-surface-400 mt-1">
              For advanced database operations, use{' '}
              <a href="http://localhost:8000/admin" target="_blank" rel="noopener noreferrer" className="text-primary-600 dark:text-primary-400 hover:underline">
                SQLAdmin Panel
              </a>
              {' '}- edit users, view raw data, manage records directly.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
