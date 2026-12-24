import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'
import { contributorUpdatePassword, ApiError } from '@/lib/api'
import { useAuth } from '@/hooks/useAuth'
import { Button } from '@/components/ui/button'
import { ArrowLeft } from 'lucide-react'

const RULES = [
  { label: 'At least 8 characters', test: (v: string) => v.length >= 8 },
  { label: 'At least one uppercase letter', test: (v: string) => /[A-Z]/.test(v) },
  { label: 'At least one digit', test: (v: string) => /\d/.test(v) },
  { label: 'At least one special character', test: (v: string) => /[!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?]/.test(v) },
]

export function ContributorSettingsPage() {
  const { token, user, setSession } = useAuth()
  const navigate = useNavigate()
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState<string | null>(null)

  const mutation = useMutation({
    mutationFn: () => contributorUpdatePassword(currentPassword, newPassword, token ?? ''),
    onSuccess: (data) => {
      setSession(data.token, data.user, data.must_change_password ?? false)
      toast.success('Password updated successfully')
      navigate('/contributor')
    },
    onError: (err) => {
      setError(err instanceof ApiError ? err.message : 'Something went wrong.')
    },
  })

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)

    if (!currentPassword) {
      setError('Please enter your current password.')
      return
    }
    if (newPassword !== confirm) {
      setError('Passwords do not match.')
      return
    }
    const failing = RULES.find((r) => !r.test(newPassword))
    if (failing) {
      setError(`New password: ${failing.label.toLowerCase()}.`)
      return
    }
    mutation.mutate()
  }

  const allRulesMet = RULES.every((r) => r.test(newPassword))

  return (
    <main className="p-4 sm:p-6 lg:p-8">
      <div className="mb-6">
        <button
          onClick={() => navigate('/contributor')}
          className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Dashboard
        </button>
      </div>

      <div className="mx-auto max-w-md">
        <h1 className="text-xl sm:text-2xl font-bold text-foreground mb-2">Account settings</h1>
        <p className="text-sm text-muted-foreground mb-8">
          Logged in as <span className="font-medium text-foreground">{user?.name}</span>
        </p>

        <section aria-labelledby="change-password-heading">
          <h2 id="change-password-heading" className="text-base font-semibold text-foreground mb-4">
            Change password
          </h2>

          <form onSubmit={handleSubmit} className="space-y-5" noValidate>
            <div>
              <label htmlFor="current-password" className="block text-sm font-medium text-foreground mb-1">
                Current password
              </label>
              <input
                id="current-password"
                type="password"
                required
                autoComplete="current-password"
                className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-ring"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
              />
            </div>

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
                Confirm new password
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
              disabled={mutation.isPending || !allRulesMet || !currentPassword}
            >
              {mutation.isPending ? 'Updating…' : 'Update password'}
            </Button>
          </form>
        </section>
      </div>
    </main>
  )
}
