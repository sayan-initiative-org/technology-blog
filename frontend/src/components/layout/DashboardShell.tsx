import { useEffect, useState, type ReactNode } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { Menu, X } from 'lucide-react'
import { AdminHeader } from './AdminHeader'

interface DashboardShellProps {
  /** Renders the section's nav links; used for both the sidebar and the phone menu. */
  renderNav: () => ReactNode
  /** Accessible name for the phone menu toggle, e.g. "admin navigation". */
  navName: string
}

/**
 * Layout for the admin and contributor areas.
 * From md up the nav is a fixed-width sidebar; below md it collapses into a
 * menu that opens under the header, so pages get the full screen width.
 */
export function DashboardShell({ renderNav, navName }: DashboardShellProps) {
  const [menuOpen, setMenuOpen] = useState(false)
  const { pathname } = useLocation()

  // Close the phone menu whenever a nav link takes the user to another page.
  useEffect(() => {
    setMenuOpen(false)
  }, [pathname])

  const menuButton = (
    <button
      type="button"
      className="md:hidden p-2.5 rounded-md text-muted-foreground hover:text-foreground hover:bg-accent"
      onClick={() => setMenuOpen((open) => !open)}
      aria-expanded={menuOpen}
      aria-controls="dashboard-mobile-nav"
      aria-label={menuOpen ? `Close ${navName}` : `Open ${navName}`}
    >
      {menuOpen ? <X className="h-5 w-5" aria-hidden="true" /> : <Menu className="h-5 w-5" aria-hidden="true" />}
    </button>
  )

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <AdminHeader menuButton={menuButton} />
      {menuOpen && (
        <div
          id="dashboard-mobile-nav"
          className="md:hidden sticky top-14 z-30 max-h-[calc(100vh-3.5rem)] overflow-y-auto border-b bg-background shadow-sm"
        >
          {renderNav()}
        </div>
      )}
      <div className="flex flex-1">
        <div className="hidden md:block w-56 shrink-0 border-r">
          <div className="sticky top-16 max-h-[calc(100vh-4rem)] overflow-y-auto">
            {renderNav()}
          </div>
        </div>
        <div className="flex-1 min-w-0">
          <Outlet />
        </div>
      </div>
    </div>
  )
}
