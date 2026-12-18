import { useState, type FormEvent } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { Menu, X, Search } from 'lucide-react'
import { cn } from '@/lib/utils'
import { UserMenu } from './UserMenu'
import { ThemeToggle } from './ThemeToggle'

export function SiteHeader() {
  const [menuOpen, setMenuOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const navigate = useNavigate()

  function handleSearch(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const q = searchQuery.trim()
    if (q.length > 0) {
      void navigate(`/search?q=${encodeURIComponent(q)}`)
      setSearchQuery('')
      setMenuOpen(false)
    }
  }

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    cn(
      'text-sm font-medium transition-colors hover:text-foreground',
      isActive ? 'text-foreground' : 'text-muted-foreground',
    )

  // Full-width rows with a comfortable tap height for the phone menu.
  const mobileNavLinkClass = (state: { isActive: boolean }) =>
    cn(navLinkClass(state), 'block rounded-md px-2 py-2.5 text-base hover:bg-accent')

  return (
    <header role="banner" className="sticky top-0 z-40 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container flex h-14 sm:h-16 items-center justify-between gap-2 sm:gap-4">
        <Link to="/" className="text-base sm:text-lg font-bold text-foreground shrink-0 leading-none">
          Banerjee Speaks<sup className="text-[0.55em] font-normal text-muted-foreground align-super ml-0.5">India</sup>
        </Link>

        <nav aria-label="Main navigation" className="hidden md:flex items-center gap-6">
          <NavLink to="/" end className={navLinkClass}>Home</NavLink>
          <NavLink to="/archive" className={navLinkClass}>Archive</NavLink>
          <NavLink to="/search" className={navLinkClass}>Search</NavLink>
        </nav>

        <form onSubmit={handleSearch} role="search" className="hidden md:flex items-center gap-2" aria-label="Site search">
          <div className="relative">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground pointer-events-none" aria-hidden="true" />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search articles..."
              className="h-9 w-48 rounded-md border border-input bg-background pl-8 pr-3 text-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              aria-label="Search articles"
            />
          </div>
        </form>

        <div className="hidden md:flex items-center gap-1">
          <ThemeToggle />
          <UserMenu />
        </div>

        <div className="flex items-center gap-0.5 md:hidden">
          <ThemeToggle />
          <UserMenu />
          <button
            type="button"
            className="p-2.5 rounded-md text-muted-foreground hover:text-foreground hover:bg-accent"
            onClick={() => setMenuOpen((prev) => !prev)}
            aria-expanded={menuOpen}
            aria-controls="mobile-menu"
            aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          >
            {menuOpen ? <X className="h-5 w-5" aria-hidden="true" /> : <Menu className="h-5 w-5" aria-hidden="true" />}
          </button>
        </div>
      </div>

      {menuOpen && (
        <div id="mobile-menu" className="md:hidden border-t bg-background">
          <nav aria-label="Mobile navigation" className="container flex flex-col py-2">
            <NavLink to="/" end className={mobileNavLinkClass} onClick={() => setMenuOpen(false)}>Home</NavLink>
            <NavLink to="/archive" className={mobileNavLinkClass} onClick={() => setMenuOpen(false)}>Archive</NavLink>
            <NavLink to="/search" className={mobileNavLinkClass} onClick={() => setMenuOpen(false)}>Search</NavLink>
          </nav>
          <form onSubmit={handleSearch} role="search" aria-label="Site search" className="container pb-3">
            <div className="relative">
              <Search className="absolute left-2.5 top-3 h-4 w-4 text-muted-foreground pointer-events-none" aria-hidden="true" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search articles..."
                className="h-10 w-full rounded-md border border-input bg-background pl-8 pr-3 text-base placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                aria-label="Search articles"
              />
            </div>
          </form>
        </div>
      )}
    </header>
  )
}
