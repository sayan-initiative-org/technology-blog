import { NavLink } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Upload, FileText, MessageSquare, ArrowLeft, Users, Inbox, UserCog, Settings } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { adminGetPendingCount, adminGetPendingApplicationsCount, adminGetSubmissionsCount } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { useAuth } from '@/hooks/useAuth'

export function AdminNav() {
  const { user } = useAuth()
  const isSuperAdmin = user?.role === 'super_admin'

  const { data: commentsData } = useQuery({
    queryKey: queryKeys.pendingCount(),
    queryFn: adminGetPendingCount,
    refetchInterval: 30_000,
  })

  const { data: applicationsData } = useQuery({
    queryKey: queryKeys.adminApplicationsCount(),
    queryFn: adminGetPendingApplicationsCount,
    refetchInterval: 60_000,
    enabled: isSuperAdmin,
  })

  const { data: submissionsData } = useQuery({
    queryKey: queryKeys.adminSubmissionsCount(),
    queryFn: adminGetSubmissionsCount,
    refetchInterval: 60_000,
    enabled: isSuperAdmin,
  })

  const pendingCount = commentsData?.count ?? 0
  const applicationsCount = applicationsData?.count ?? 0
  const submissionsCount = submissionsData?.count ?? 0

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    cn(
      'flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors',
      isActive
        ? 'bg-accent text-accent-foreground'
        : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
    )

  return (
    <nav aria-label="Admin navigation" className="flex flex-col gap-1 p-4 w-56 shrink-0 border-r min-h-screen">
      <NavLink to="/">
        <Button variant="ghost" className="w-full justify-start gap-2 mb-2">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back to Site
        </Button>
      </NavLink>
      <p className="px-3 py-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-2">
        Admin
      </p>
      <NavLink to="/admin/upload" className={linkClass}>
        <Upload className="h-4 w-4" aria-hidden="true" />
        Upload
      </NavLink>
      <NavLink to="/admin/articles" className={linkClass}>
        <FileText className="h-4 w-4" aria-hidden="true" />
        Articles
      </NavLink>
      <NavLink to="/admin/moderation" className={linkClass}>
        <MessageSquare className="h-4 w-4" aria-hidden="true" />
        Moderation
        {pendingCount > 0 && (
          <span
            className="ml-auto flex h-5 min-w-5 items-center justify-center rounded-full bg-destructive px-1 text-xs font-medium text-destructive-foreground"
            aria-label={`${pendingCount} comments pending moderation`}
          >
            {pendingCount}
          </span>
        )}
      </NavLink>
      <NavLink to="/admin/settings" className={linkClass}>
        <Settings className="h-4 w-4" aria-hidden="true" />
        Site Settings
      </NavLink>
      {isSuperAdmin && (
        <>
          <p className="px-3 pt-4 pb-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Contributors
          </p>
          <NavLink to="/admin/applicants" className={linkClass}>
            <Users className="h-4 w-4" aria-hidden="true" />
            Applicants
            {applicationsCount > 0 && (
              <span
                className="ml-auto flex h-5 min-w-5 items-center justify-center rounded-full bg-amber-500 px-1 text-xs font-medium text-white"
                aria-label={`${applicationsCount} pending applications`}
              >
                {applicationsCount}
              </span>
            )}
          </NavLink>
          <NavLink to="/admin/submissions" className={linkClass}>
            <Inbox className="h-4 w-4" aria-hidden="true" />
            Submissions
            {submissionsCount > 0 && (
              <span
                className="ml-auto flex h-5 min-w-5 items-center justify-center rounded-full bg-amber-500 px-1 text-xs font-medium text-white"
                aria-label={`${submissionsCount} submissions awaiting review`}
              >
                {submissionsCount}
              </span>
            )}
          </NavLink>
          <p className="px-3 pt-4 pb-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            System
          </p>
          <NavLink to="/admin/users" className={linkClass}>
            <UserCog className="h-4 w-4" aria-hidden="true" />
            Users
          </NavLink>
        </>
      )}
    </nav>
  )
}
