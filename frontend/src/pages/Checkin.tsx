import { useState } from 'react'
import { MessageCircle, Send, CheckCircle } from 'lucide-react'
import { usePendingCheckin, useSubmitCheckin } from '@/hooks/useApi'

export default function Checkin() {
  const [stressLevel, setStressLevel] = useState(5)
  const [whatWorked, setWhatWorked] = useState('')
  const [whatDidntWork, setWhatDidntWork] = useState('')
  const [error, setError] = useState('')
  const [submitted, setSubmitted] = useState(false)
  const [message, setMessage] = useState<{ opening: string; body: string; closing: string } | null>(null)
  
  const { data: pendingCheckin, isLoading } = usePendingCheckin()
  const submitCheckinMutation = useSubmitCheckin()
  
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    
    if (!pendingCheckin?.week_number) {
      setError('No check-in available')
      return
    }
    
    try {
      const response = await submitCheckinMutation.mutateAsync({
        week_number: pendingCheckin.week_number,
        stress_level: stressLevel,
        what_worked: whatWorked || null,
        what_didnt_work: whatDidntWork || null,
      })
      setMessage(response.message)
      setSubmitted(true)
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to submit check-in'
      setError(errorMessage)
    }
  }
  
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
      </div>
    )
  }
  
  if (submitted && message) {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="card text-center">
          <CheckCircle className="w-16 h-16 text-green-500 mx-auto mb-4" />
          <h2 className="text-2xl font-bold mb-2">Check-in Complete!</h2>
          
          <div className="bg-gray-50 rounded-lg p-6 my-6 text-left">
            <p className="text-lg mb-4">{message.opening}</p>
            <p className="text-gray-700 mb-4">{message.body}</p>
            <p className="text-gray-600 italic">{message.closing}</p>
          </div>
          
          <p className="text-sm text-gray-500">
            Your plan has been adjusted based on your feedback. See you next week!
          </p>
        </div>
      </div>
    )
  }
  
  if (!pendingCheckin?.pending || pendingCheckin.submitted) {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="card text-center">
          <MessageCircle className="w-16 h-16 text-gray-400 mx-auto mb-4" />
          <h2 className="text-2xl font-bold mb-2">No Check-in Needed</h2>
          <p className="text-gray-600">
            {pendingCheckin?.submitted
              ? `You've already submitted your check-in for week ${pendingCheckin.week_number}.`
              : 'Check back on Sunday evening for your weekly check-in.'}
          </p>
        </div>
      </div>
    )
  }
  
  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Weekly Check-in</h1>
        <p className="text-gray-600">Week {pendingCheckin.week_number} Reflection</p>
      </div>
      
      <div className="card">
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2 bg-primary-100 rounded-lg">
            <MessageCircle className="w-5 h-5 text-primary-600" />
          </div>
          <div>
            <h2 className="font-semibold">How was your week?</h2>
            <p className="text-sm text-gray-500">Take a moment to reflect on your learning journey</p>
          </div>
        </div>
        
        {error && (
          <div className="bg-red-50 text-red-600 px-4 py-3 rounded-lg mb-4 text-sm">
            {error}
          </div>
        )}
        
        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              How stressed did you feel this week?
            </label>
            <div className="space-y-2">
              <input
                type="range"
                min="1"
                max="10"
                value={stressLevel}
                onChange={(e) => setStressLevel(parseInt(e.target.value))}
                className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
              />
              <div className="flex justify-between text-sm text-gray-500">
                <span>Very relaxed (1)</span>
                <span className="font-semibold text-primary-600">{stressLevel}</span>
                <span>Very stressed (10)</span>
              </div>
            </div>
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              What worked well this week?
            </label>
            <textarea
              value={whatWorked}
              onChange={(e) => setWhatWorked(e.target.value)}
              placeholder="e.g., Morning sessions before work, shorter focused sessions..."
              className="input min-h-[80px]"
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              What didn't work or felt challenging?
            </label>
            <textarea
              value={whatDidntWork}
              onChange={(e) => setWhatDidntWork(e.target.value)}
              placeholder="e.g., Too tired on Thursday evenings, got distracted easily..."
              className="input min-h-[80px]"
            />
          </div>
          
          <button
            type="submit"
            disabled={submitCheckinMutation.isPending}
            className="btn btn-primary w-full flex items-center justify-center gap-2"
          >
            <Send className="w-4 h-4" />
            {submitCheckinMutation.isPending ? 'Submitting...' : 'Submit Check-in'}
          </button>
        </form>
      </div>
    </div>
  )
}
