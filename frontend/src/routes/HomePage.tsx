import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getHomePage } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { LatestArticles } from '@/components/home/LatestArticles'
import { CuratedPicks } from '@/components/home/CuratedPicks'
import { MostPopular } from '@/components/home/MostPopular'

function HomePageSkeleton() {
  return (
    <div className="space-y-12">
      {[1, 2, 3].map((section) => (
        <div key={section}>
          <div className="h-7 w-48 animate-pulse rounded bg-muted mb-6" />
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((card) => (
              <div key={card} className="h-40 animate-pulse rounded-lg bg-muted" />
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}

export function HomePage() {
  const { data, isLoading, error } = useQuery({
    queryKey: queryKeys.home(),
    queryFn: getHomePage,
  })

  useEffect(() => {
    document.title = "Tech Sangam — for India"
    const metaDesc = document.querySelector<HTMLMetaElement>('meta[name="description"]')
    if (metaDesc) {
      metaDesc.content = "Articles on software engineering, architecture, and developer tools — for India."
    }
  }, [])

  if (isLoading) {
    return (
      <main className="container py-12">
        <HomePageSkeleton />
      </main>
    )
  }

  if (error) {
    return (
      <main className="container py-12">
        <p role="alert" className="text-destructive">Failed to load home page. Please try refreshing.</p>
      </main>
    )
  }

  return (
    <main className="container py-12 space-y-16">
      <LatestArticles articles={data?.latest ?? []} />
      <CuratedPicks articles={data?.curated_picks ?? []} />
      <MostPopular articles={data?.most_popular ?? []} />
    </main>
  )
}
