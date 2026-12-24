import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { contributorChangePassword, ApiError } from '@/lib/api'
import { useAuth } from '@/hooks/useAuth'
import { Button } from '@/components/ui/button'

const RULES = [
  { label: 'At least 8 characters', test: (v: string) => v.length >= 8 },
  { label: 'At least one uppercase letter', test: (v: string) => /[A-Z]/.test(v) },
  { label: 'At least one digit', test: (v: string) => /\d/.test(v) },
  { label: 'At least one special character', test: (v: string) => /[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>/?]/.test(v) },
]

export function ContributorChangePasswordPage() {
  const { token, user, setSession } = useAuth()
  const navigate = useNavigate()
  const [newPassword, setNewPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    document.title = 'Set your password'
  }, [])

  const mutation = useMutation({
    mutationFn: (pw: string) => contributorChangePassword(pw, token ?? ''),
    onSuccess: (data) => {
      setSession(data.token, data.user, data.must_change_password ?? false)
      navigate('/contributor', { replace: true })
    },
    onError: (err) => {
      setError(err instanceof ApiError ? err.message : 'Something went wrong.')
    },
  })

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    if (newPassword !== confirm) {
      setError('Passwords do not match.')
      return
    }
    const failing = RULES.find((r) => !r.test(newPassword))
    if (failing) {
      setError(failing.label)
      return
    }
    mutation.mutate(newPassword)
  }

  const allRulesMet = RULES.every((r) => r.test(newPassword))

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground mb-2">
            Welcome, {user?.name ?? 'contributor'}
          </p>
          <h1 className="text-xl sm:text-2xl font-bold text-foreground mb-2">Set your password</h1>
          <p className="text-sm text-muted-foreground">
            This is a one-time step before you can access your dashboard. Choose a password
            you'll use to sign in from now on.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5" noValidate>
          <div>
            <label htmlFor="new-password" className="block text-sm font-medium text-foreground mb-1">
              New password
            </label>
            <input
              id="new-password"
              type="password"
              required
              autoComplete="new-password"
              className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-ring"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
            />
            <ul className="mt-2 space-y-1" aria-label="Password requirements">
              {RULES.map((rule) => (
                <li
                  key={rule.label}
                  className={`flex items-center gap-2 text-xs ${
                    rule.test(newPassword) ? 'text-green-600 dark:text-green-400' : 'text-muted-foreground'
                  }`}
                >
                  <span aria-hidden="true">{rule.test(newPassword) ? '✓' : '○'}</span>
                  {rule.label}
                </li>
              ))}
            </ul>
          </div>

          <div>
            <label htmlFor="confirm-password" className="block text-sm font-medium text-foreground mb-1">
              Confirm password
            </label>
            <input
              id="confirm-password"
              type="password"
              required
              autoComplete="new-password"
              className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-ring"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
            />
          </div>

          {error && (
            <div role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
              {error}
            </div>
          )}

          <Button
            type="submit"
            className="w-full"
            disabled={mutation.isPending || !allRulesMet}
          >
            {mutation.isPending ? 'Saving…' : 'Set password & continue'}
          </Button>
        </form>
      </div>
    </main>
  )
}
