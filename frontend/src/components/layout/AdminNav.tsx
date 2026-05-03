import { NavLink } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Upload, FileText, MessageSquare, ArrowLeft } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { adminGetPendingCount } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'

export function AdminNav() {
  const { data } = useQuery({
    queryKey: queryKeys.pendingCount(),
    queryFn: adminGetPendingCount,
    refetchInterval: 30_000,
  })

  const pendingCount = data?.count ?? 0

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
    </nav>
  )
}
