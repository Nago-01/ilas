import { useState } from 'react'
import { format } from 'date-fns'
import { Clock, Plus } from 'lucide-react'
import { useLogs, useCreateLog } from '@/hooks/useApi'
import { formatTime } from '@/lib/utils'

export default function LogTime() {
  const [logDate, setLogDate] = useState(format(new Date(), 'yyyy-MM-dd'))
  const [hoursLogged, setHoursLogged] = useState('')
  const [notes, setNotes] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  
  const { data: logsData, isLoading } = useLogs()
  const createLogMutation = useCreateLog()
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    
    const hours = parseFloat(hoursLogged)
    if (isNaN(hours) || hours < 0 || hours > 24) {
      setError('Please enter a valid number of hours (0-24)')
      return
    }
    
    try {
      await createLogMutation.mutateAsync({
        log_date: logDate,
        hours_logged: hours,
        notes: notes || undefined,
      })
      setSuccess(`Logged ${formatTime(hours)} for ${format(new Date(logDate), 'MMM d, yyyy')}`)
      setHoursLogged('')
      setNotes('')
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to log time'
      setError(errorMessage)
    }
  }
  
  const quickLog = (hours: number) => {
    setHoursLogged(hours.toString())
  }
  
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500"></div>
      </div>
    )
  }
  
  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-surface-100">Log Time</h1>
        <p className="text-surface-500 dark:text-surface-400 mt-1">Track your learning progress</p>
      </div>
      
      <div className="card">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 bg-primary-100 dark:bg-primary-900/30 rounded-xl flex items-center justify-center">
            <Clock className="w-5 h-5 text-primary-600 dark:text-primary-400" />
          </div>
          <div>
            <h2 className="font-semibold text-surface-900 dark:text-surface-100">Log Today's Session</h2>
            <p className="text-sm text-surface-500 dark:text-surface-400">Record how much time you spent learning</p>
          </div>
        </div>
        
        {error && (
          <div className="bg-error-50 dark:bg-error-900/20 text-error-600 dark:text-error-400 px-4 py-3 rounded-lg mb-4 text-sm">
            {error}
          </div>
        )}
        
        {success && (
          <div className="bg-success-50 dark:bg-success-600/20 text-success-600 dark:text-success-400 px-4 py-3 rounded-lg mb-4 text-sm">
            {success}
          </div>
        )}
        
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1.5">
              Date
            </label>
            <input
              type="date"
              value={logDate}
              onChange={(e) => setLogDate(e.target.value)}
              max={format(new Date(), 'yyyy-MM-dd')}
              className="input"
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1.5">
              Hours
            </label>
            <input
              type="number"
              value={hoursLogged}
              onChange={(e) => setHoursLogged(e.target.value)}
              placeholder="e.g., 1.5"
              step="0.25"
              min="0"
              max="24"
              className="input"
            />
            <div className="flex gap-2 mt-2">
              {[0.5, 1, 1.5, 2, 3].map((h) => (
                <button
                  key={h}
                  type="button"
                  onClick={() => quickLog(h)}
                  className="px-3 py-1.5 text-sm bg-surface-100 dark:bg-surface-800 hover:bg-surface-200 dark:hover:bg-surface-700 text-surface-700 dark:text-surface-300 rounded-full transition-colors"
                >
                  {formatTime(h)}
                </button>
              ))}
            </div>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1.5">
              Notes (optional)
            </label>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="What did you work on?"
              className="input"
            />
          </div>
          
          <button
            type="submit"
            disabled={createLogMutation.isPending || !hoursLogged}
            className="btn btn-primary w-full"
          >
            <Plus className="w-4 h-4" />
            {createLogMutation.isPending ? 'Logging...' : 'Log Time'}
          </button>
        </form>
      </div>
      
      {logsData && logsData.logs.length > 0 && (
        <div className="card">
          <h3 className="font-semibold text-surface-900 dark:text-surface-100 mb-4">Recent Logs</h3>
          <div className="space-y-3">
            {logsData.logs.slice(0, 7).map((log) => (
              <div
                key={log.id}
                className="flex items-center justify-between py-2.5 border-b border-surface-100 dark:border-surface-800 last:border-0"
              >
                <div>
                  <p className="font-medium text-surface-900 dark:text-surface-100">
                    {format(new Date(log.log_date), 'EEEE, MMM d')}
                  </p>
                  {log.notes && (
                    <p className="text-sm text-surface-500 dark:text-surface-400 mt-0.5">{log.notes}</p>
                  )}
                </div>
                <span className="font-semibold text-primary-600 dark:text-primary-400">
                  {formatTime(log.hours_logged)}
                </span>
              </div>
            ))}
          </div>
          
          <div className="mt-4 pt-4 border-t border-surface-200 dark:border-surface-700">
            <div className="flex justify-between text-sm">
              <span className="text-surface-500 dark:text-surface-400">Total this week:</span>
              <span className="font-semibold text-surface-900 dark:text-surface-100">{formatTime(logsData.total_hours)}</span>
            </div>
            <div className="flex justify-between text-sm mt-1">
              <span className="text-surface-500 dark:text-surface-400">Days active:</span>
              <span className="font-semibold text-surface-900 dark:text-surface-100">{logsData.days_logged}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
