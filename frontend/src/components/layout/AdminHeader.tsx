import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { UserMenu } from './UserMenu'
import { ThemeToggle } from './ThemeToggle'

interface AdminHeaderProps {
  /** Phone-only toggle for the section nav, rendered at the right edge. */
  menuButton?: ReactNode
}

export function AdminHeader({ menuButton }: AdminHeaderProps) {
  return (
    <header
      role="banner"
      className="sticky top-0 z-40 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60"
    >
      {/* h-14 below md, h-16 from md: DashboardShell offsets its sticky nav by these heights. */}
      <div className="flex h-14 md:h-16 items-center justify-between gap-2 px-4 sm:px-6">
        <Link to="/" className="text-base sm:text-lg font-bold text-foreground shrink-0 leading-none">
          Banerjee Speaks<sup className="text-[0.55em] font-normal text-muted-foreground align-super ml-0.5">India</sup>
        </Link>
        <div className="ml-auto flex items-center gap-0.5 sm:gap-1">
          <ThemeToggle />
          <UserMenu />
          {menuButton}
        </div>
      </div>
    </header>
  )
}
