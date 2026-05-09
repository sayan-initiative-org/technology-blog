import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { getCurrentUser, type AuthUser } from '@/lib/api'

interface AuthContextValue {
  user: AuthUser | null
  token: string | null
  isLoading: boolean
  mustChangePassword: boolean
  setSession: (token: string, user: AuthUser, mustChangePassword?: boolean) => void
  clearSession: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

const TOKEN_KEY = 'admin_token'
const USER_KEY = 'admin_user'
const MCP_KEY = 'must_change_password'

function readStoredUser(): AuthUser | null {
  const raw = localStorage.getItem(USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw) as AuthUser
  } catch {
    return null
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY))
  const [user, setUser] = useState<AuthUser | null>(() => readStoredUser())
  const [mustChangePassword, setMustChangePassword] = useState<boolean>(() => localStorage.getItem(MCP_KEY) === 'true')
  const [isLoading, setIsLoading] = useState<boolean>(() => Boolean(localStorage.getItem(TOKEN_KEY)) && !readStoredUser())

  useEffect(() => {
    if (!token || user) {
      setIsLoading(false)
      return
    }
    let cancelled = false
    setIsLoading(true)
    getCurrentUser(token)
      .then((u) => {
        if (cancelled) return
        setUser(u)
        localStorage.setItem(USER_KEY, JSON.stringify(u))
      })
      .catch(() => {
        if (cancelled) return
        setToken(null)
        setUser(null)
        localStorage.removeItem(TOKEN_KEY)
        localStorage.removeItem(USER_KEY)
        localStorage.removeItem(MCP_KEY)
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [token, user])

  function setSession(newToken: string, newUser: AuthUser, mcp = false) {
    localStorage.setItem(TOKEN_KEY, newToken)
    localStorage.setItem(USER_KEY, JSON.stringify(newUser))
    localStorage.setItem(MCP_KEY, String(mcp))
    setToken(newToken)
    setUser(newUser)
    setMustChangePassword(mcp)
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
    localStorage.removeItem(MCP_KEY)
    setToken(null)
    setUser(null)
    setMustChangePassword(false)
  }

  return (
    <AuthContext.Provider value={{ user, token, isLoading, mustChangePassword, setSession, clearSession }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
