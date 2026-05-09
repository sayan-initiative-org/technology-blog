import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { ContributorNav } from '@/components/layout/ContributorNav'
import { AdminHeader } from '@/components/layout/AdminHeader'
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

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <AdminHeader />
      <div className="flex flex-1 min-h-0">
        <ContributorNav />
        <div className="flex-1 overflow-auto">
          <Outlet />
        </div>
      </div>
    </div>
  )
}
