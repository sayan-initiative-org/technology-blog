import { Link } from 'react-router-dom'
import { UserMenu } from './UserMenu'
import { ThemeToggle } from './ThemeToggle'

export function AdminHeader() {
  return (
    <header
      role="banner"
      className="sticky top-0 z-40 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60"
    >
      <div className="flex h-16 items-center justify-between gap-4 px-6">
        <Link to="/" className="text-lg font-bold text-foreground shrink-0 leading-none">
          Banerjee Speaks<sup className="text-[0.55em] font-normal text-muted-foreground align-super ml-0.5">India</sup>
        </Link>
        <div className="ml-auto flex items-center gap-1">
          <ThemeToggle />
          <UserMenu />
        </div>
      </div>
    </header>
  )
}
