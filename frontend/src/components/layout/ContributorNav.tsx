import { NavLink } from 'react-router-dom'
import { FileText, LayoutDashboard, ArrowLeft, Settings, Upload } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'

export function ContributorNav() {
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    cn(
      'flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors',
      isActive
        ? 'bg-accent text-accent-foreground'
        : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
    )

  return (
    <nav aria-label="Contributor navigation" className="flex flex-col gap-1 p-4 w-56 shrink-0 border-r min-h-screen">
      <NavLink to="/">
        <Button variant="ghost" className="w-full justify-start gap-2 mb-2">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back to Site
        </Button>
      </NavLink>
      <p className="px-3 py-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-2">
        My Work
      </p>
      <NavLink to="/contributor" end className={linkClass}>
        <LayoutDashboard className="h-4 w-4" aria-hidden="true" />
        Dashboard
      </NavLink>
      <NavLink to="/contributor/articles/new" className={linkClass}>
        <FileText className="h-4 w-4" aria-hidden="true" />
        New Draft
      </NavLink>
      <NavLink to="/contributor/upload" className={linkClass}>
        <Upload className="h-4 w-4" aria-hidden="true" />
        Upload Article
      </NavLink>
      <div className="mt-auto pt-4">
        <NavLink to="/contributor/settings" className={linkClass}>
          <Settings className="h-4 w-4" aria-hidden="true" />
          Settings
        </NavLink>
      </div>
    </nav>
  )
}
