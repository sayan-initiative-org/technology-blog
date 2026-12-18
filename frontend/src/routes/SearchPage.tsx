import { type FormEvent } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import { useSearch } from '@/hooks/useSearch'
import { formatRelativeTime, formatQuarterLabel } from '@/lib/utils'
import { Seo } from '@/components/seo/Seo'

function highlight(html: string) {
  return { __html: html }
}

export function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const q = searchParams.get('q') ?? ''

  const { data: results, isLoading, isFetching } = useSearch(q)

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = e.currentTarget
    const input = form.elements.namedItem('q') as HTMLInputElement
    const value = input.value.trim()
    setSearchParams(value ? { q: value } : {})
  }

  const showTooShort = q.length > 0 && q.length < 2
  const showNoResults = q.length >= 2 && !isLoading && !isFetching && results?.length === 0

  return (
    <main className="container py-8 sm:py-12">
      <Seo title={q ? `Search: ${q}` : 'Search'} path="/search" noIndex />
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl sm:text-3xl font-bold text-foreground mb-6 sm:mb-8">Search</h1>

        <form onSubmit={handleSubmit} role="search" aria-label="Search articles" className="mb-8">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-5 w-5 text-muted-foreground pointer-events-none" aria-hidden="true" />
            <input
              name="q"
              type="search"
              defaultValue={q}
              placeholder="Search by title or summary..."
              className="w-full rounded-lg border border-input bg-background pl-10 pr-4 py-2.5 text-base sm:text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              aria-label="Search query"
              autoFocus
            />
          </div>
        </form>

        {showTooShort && (
          <p className="text-sm text-muted-foreground">Please enter at least 2 characters to search.</p>
        )}

        {(isLoading || isFetching) && q.length >= 2 && (
          <div className="space-y-3" aria-busy="true" aria-label="Searching...">
            {[1, 2, 3].map((n) => (
              <div key={n} className="h-24 animate-pulse rounded-lg bg-muted" />
            ))}
          </div>
        )}

        {showNoResults && (
          <p className="text-muted-foreground">
            No results found for <strong>&ldquo;{q}&rdquo;</strong>. Try different keywords.
          </p>
        )}

        {results && results.length > 0 && !isFetching && (
          <section aria-label="Search results" aria-live="polite">
            <p className="text-sm text-muted-foreground mb-4">
              {results.length} result{results.length !== 1 ? 's' : ''} for &ldquo;{q}&rdquo;
            </p>
            <ul className="space-y-4">
              {results.map((result) => (
                <li key={result.id}>
                  <article className="rounded-lg border bg-card p-4 sm:p-5">
                    <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground mb-2">
                      {result.quarter && (
                        <span className="rounded-full bg-secondary px-2 py-0.5 font-medium text-secondary-foreground">
                          {formatQuarterLabel(result.quarter.year, result.quarter.quarter_number)}
                        </span>
                      )}
                      <time dateTime={result.published_at}>{formatRelativeTime(result.published_at)}</time>
                    </div>
                    <h2 className="text-lg font-semibold text-card-foreground mb-2">
                      <Link to={`/articles/${result.slug}`} className="hover:text-primary focus-visible:outline-none focus-visible:underline">
                        {result._formatted?.title ? (
                          <span dangerouslySetInnerHTML={highlight(result._formatted.title)} />
                        ) : (
                          result.title
                        )}
                      </Link>
                    </h2>
                    <p className="text-sm text-muted-foreground">
                      {result._formatted?.summary ? (
                        <span dangerouslySetInnerHTML={highlight(result._formatted.summary)} />
                      ) : (
                        result.summary
                      )}
                    </p>
                  </article>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </main>
  )
}
