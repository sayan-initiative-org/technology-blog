import { useQuery } from '@tanstack/react-query'
import { getArchive } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { QuarterAccordion } from '@/components/archive/QuarterAccordion'
import { Seo } from '@/components/seo/Seo'

export function ArchivePage() {
  const { data, isLoading, error } = useQuery({
    queryKey: queryKeys.archive(),
    queryFn: getArchive,
  })

  if (isLoading) {
    return (
      <main className="container py-8 sm:py-12">
        <Seo title="Archive" path="/archive" />
        <div className="max-w-3xl mx-auto space-y-4" aria-busy="true" aria-label="Loading archive">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-16 animate-pulse rounded-lg bg-muted" />
          ))}
        </div>
      </main>
    )
  }

  if (error) {
    return (
      <main className="container py-8 sm:py-12">
        <Seo title="Archive" path="/archive" />
        <p role="alert" className="text-destructive">Failed to load archive. Please try refreshing.</p>
      </main>
    )
  }

  // Backend returns groups already sorted reverse-chronologically
  const groups = data?.quarters ?? []

  return (
    <main className="container py-8 sm:py-12">
      <Seo title="Archive" path="/archive" />
      <div className="max-w-3xl mx-auto">
        <h1 className="text-2xl sm:text-3xl font-bold text-foreground mb-6 sm:mb-8">Archive</h1>

        {groups.length === 0 ? (
          <p className="text-muted-foreground">No archived articles yet.</p>
        ) : (
          <div className="space-y-4">
            {groups.map(({ quarter, articles }) => (
              <QuarterAccordion
                key={quarter.id}
                quarter={quarter}
                articles={articles}
              />
            ))}
          </div>
        )}
      </div>
    </main>
  )
}
