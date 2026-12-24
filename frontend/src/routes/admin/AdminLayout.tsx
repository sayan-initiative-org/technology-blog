import { Navigate, useLocation } from 'react-router-dom'
import { AdminNav } from '@/components/layout/AdminNav'
import { DashboardShell } from '@/components/layout/DashboardShell'
import { useAuth } from '@/hooks/useAuth'

export function AdminLayout() {
  const { user, token, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-background">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-muted-foreground border-t-foreground" aria-label="Loading" />
      </main>
    )
  }

  if (!token || !user) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  if (user.role !== 'admin' && user.role !== 'super_admin') {
    return (
      <main className="flex min-h-screen items-center justify-center bg-background px-4">
        <div className="max-w-md text-center">
          <h1 className="text-xl font-bold text-foreground mb-2">Admin access required</h1>
          <p className="text-sm text-muted-foreground">Your account doesn't have permission to view this area.</p>
        </div>
      </main>
    )
  }

  return <DashboardShell renderNav={() => <AdminNav />} navName="admin navigation" />
}
