import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'

export function BecomeContributorSuccessPage() {
  const navigate = useNavigate()

  useEffect(() => {
    document.title = 'Application Received — Contributor'
  }, [])

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-16">
      <div className="mx-auto max-w-lg text-center space-y-6">
        <div
          className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-green-100 dark:bg-green-900/30"
          aria-hidden="true"
        >
          <svg
            className="h-8 w-8 text-green-600 dark:text-green-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            strokeWidth={2}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        </div>

        <div className="space-y-2">
          <h1 className="text-2xl font-bold text-foreground">Application received</h1>
          <p className="text-muted-foreground">
            Thank you for applying to write for us.
          </p>
        </div>

        <div className="rounded-lg border border-border bg-muted/30 px-6 py-5 text-left space-y-3">
          <h2 className="text-sm font-semibold text-foreground">What happens next</h2>
          <ol className="space-y-2 text-sm text-muted-foreground list-decimal list-inside">
            <li>Our editor reviews all applications weekly.</li>
            <li>If selected, you'll receive an email with your login credentials.</li>
            <li>You'll then set your own password and gain access to the contributor dashboard.</li>
            <li>From there you can write, save drafts, and submit articles for review.</li>
          </ol>
        </div>

        <p className="text-sm text-muted-foreground">
          We receive more applications than we can accept. If you don't hear back within
          two to three weeks, the application was not taken forward this round — you're
          welcome to reapply in the future.
        </p>

        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <Button onClick={() => navigate('/')}>
            Back to home
          </Button>
          <Button variant="ghost" onClick={() => navigate('/become-contributor')}>
            Submit another application
          </Button>
        </div>
      </div>
    </main>
  )
}
