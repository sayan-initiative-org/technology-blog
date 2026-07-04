import { Link } from 'react-router-dom'
import { Seo } from '@/components/seo/Seo'

export function NotFoundPage() {
  return (
    <main className="container flex flex-col items-center justify-center min-h-[60vh] text-center py-12">
      <Seo title="Page Not Found" path="/404" noIndex />
      <p className="text-7xl font-bold text-muted-foreground mb-4" aria-hidden="true">404</p>
      <h1 className="text-2xl font-bold text-foreground mb-2">Page Not Found</h1>
      <p className="text-muted-foreground mb-8 max-w-sm">
        The page you're looking for doesn't exist or has been moved.
      </p>
      <Link
        to="/"
        className="rounded-md bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        Back to Home
      </Link>
    </main>
  )
}
