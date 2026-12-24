import { Navigate, useLocation } from 'react-router-dom'
import { ContributorNav } from '@/components/layout/ContributorNav'
import { DashboardShell } from '@/components/layout/DashboardShell'
import { useAuth } from '@/hooks/useAuth'

export function ContributorLayout() {
  const { user, token, isLoading, mustChangePassword } = useAuth()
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

  if (user.role !== 'contributor') {
    return (
      <main className="flex min-h-screen items-center justify-center bg-background px-4">
        <div className="max-w-md text-center">
          <h1 className="text-xl font-bold text-foreground mb-2">Contributor access required</h1>
          <p className="text-sm text-muted-foreground">This area is for approved contributors only.</p>
        </div>
      </main>
    )
  }

  // Redirect to change-password if this is the first login
  if (mustChangePassword && !location.pathname.startsWith('/contributor/change-password')) {
    return <Navigate to="/contributor/change-password" replace />
  }

  return <DashboardShell renderNav={() => <ContributorNav />} navName="contributor navigation" />
}
