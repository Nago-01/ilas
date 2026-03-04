import type { ReactNode } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from '@/stores/authStore'
import Layout from '@/components/Layout'
import AdminDashboard from '@/pages/AdminDashboard'
import Checkin from '@/pages/Checkin'
import Dashboard from '@/pages/Dashboard'
import LogTime from '@/pages/LogTime'
import Login from '@/pages/Login'
import Onboarding from '@/pages/Onboarding'
import Signup from '@/pages/Signup'

function PrivateRoute({ children }: { children: ReactNode }) {
  const { isAuthenticated } = useAuthStore()
  return isAuthenticated ? <>{children}</> : <Navigate to="/login" />
}

function AdminRoute({ children }: { children: ReactNode }) {
  const { user } = useAuthStore()
  return user?.is_admin ? <>{children}</> : <Navigate to="/" />
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route
          path="/"
          element={
            <PrivateRoute>
              <Layout />
            </PrivateRoute>
          }
        >
          <Route index element={<Dashboard />} />
          <Route path="onboarding" element={<Onboarding />} />
          <Route path="log" element={<LogTime />} />
          <Route path="checkin" element={<Checkin />} />
          <Route
            path="admin"
            element={
              <AdminRoute>
                <AdminDashboard />
              </AdminRoute>
            }
          />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
