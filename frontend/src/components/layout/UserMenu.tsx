import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ChevronDown, User as UserIcon } from 'lucide-react'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { buttonVariants } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuShortcut,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useAuth } from '@/hooks/useAuth'
import { logout as apiLogout } from '@/lib/api'

function initialsFromName(name: string): string {
  const tokens = name.trim().split(/\s+/).filter(Boolean)
  if (tokens.length === 0) return ''
  if (tokens.length === 1) return tokens[0]!.charAt(0).toUpperCase()
  return (tokens[0]!.charAt(0) + tokens[tokens.length - 1]!.charAt(0)).toUpperCase()
}

export function UserMenu() {
  const { user, token, clearSession } = useAuth()
  const navigate = useNavigate()
  const [signingOut, setSigningOut] = useState(false)

  async function handleSignOut(event: Event) {
    event.preventDefault()
    if (signingOut) return
    setSigningOut(true)
    if (token) {
      try {
        await apiLogout(token)
      } catch {
        // server-side logout failure shouldn't block client sign-out
      }
    }
    clearSession()
    setSigningOut(false)
    void navigate('/')
  }

  const isSignedIn = Boolean(user)
  const initials = user ? initialsFromName(user.name) : ''

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        className={cn(buttonVariants({ variant: 'ghost', size: 'sm' }), 'h-9 gap-2 px-2')}
        aria-label={isSignedIn ? undefined : 'Open account menu'}
      >
        <Avatar className="h-7 w-7" aria-hidden="true">
          <AvatarFallback>
            {isSignedIn ? (
              initials
            ) : (
              <UserIcon className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
            )}
          </AvatarFallback>
        </Avatar>
        {user && (
          <span className="hidden items-center gap-1.5 sm:inline-flex">
            <span className="text-sm font-medium">{user.name}</span>
          </span>
        )}
        <ChevronDown className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
      </DropdownMenuTrigger>

      <DropdownMenuContent align="end" className="w-56">
        {!user && (
          <>
            <DropdownMenuItem asChild>
              <Link to="/login">Sign in</Link>
            </DropdownMenuItem>
          </>
        )}

        {user && (
          <>
            <DropdownMenuLabel className="font-normal">
              <div className="flex flex-col">
                <span className="text-sm font-medium">{user.name}</span>
                <span className="truncate text-xs text-muted-foreground">{user.email}</span>
                {user.role === 'super_admin' && (
                  <span className="mt-1 inline-block w-fit rounded bg-primary/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-primary">
                    Super Admin
                  </span>
                )}
                {user.role === 'admin' && (
                  <span className="mt-1 inline-block w-fit rounded bg-muted px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
                    Admin
                  </span>
                )}
              </div>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />

            {(user.role === 'admin' || user.role === 'super_admin') && (
              <>
                <DropdownMenuItem asChild>
                  <Link to="/admin">
                    Admin dashboard
                    <DropdownMenuShortcut>⌘⇧A</DropdownMenuShortcut>
                  </Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild>
                  <Link to="/settings">Settings</Link>
                </DropdownMenuItem>
                <DropdownMenuSeparator />
              </>
            )}

            {user.role === 'contributor' && (
              <>
                <DropdownMenuItem asChild>
                  <Link to="/contributor">My dashboard</Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild>
                  <Link to="/contributor/articles/new">Write article</Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild>
                  <Link to="/contributor/upload">Upload article</Link>
                </DropdownMenuItem>
                <DropdownMenuItem asChild>
                  <Link to="/contributor/settings">Settings</Link>
                </DropdownMenuItem>
                <DropdownMenuSeparator />
              </>
            )}

            <DropdownMenuItem
              disabled={signingOut}
              onSelect={(e) => void handleSignOut(e)}
            >
              {signingOut ? 'Signing out…' : 'Sign out'}
            </DropdownMenuItem>
          </>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
