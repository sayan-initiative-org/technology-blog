import { useQuery } from '@tanstack/react-query'
import { getHomePage } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { LatestArticles } from '@/components/home/LatestArticles'
import { CuratedPicks } from '@/components/home/CuratedPicks'
import { MostPopular } from '@/components/home/MostPopular'
import { Seo } from '@/components/seo/Seo'
import { DEFAULT_DESCRIPTION } from '@/lib/seo'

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

  if (isLoading) {
    return (
      <main className="container py-8 sm:py-12">
        <Seo title="Banerjee Speaks — Sayan Banerjee" description={DEFAULT_DESCRIPTION} path="/" />
        <HomePageSkeleton />
      </main>
    )
  }

  if (error) {
    return (
      <main className="container py-8 sm:py-12">
        <Seo title="Banerjee Speaks — Sayan Banerjee" description={DEFAULT_DESCRIPTION} path="/" />
        <p role="alert" className="text-destructive">Failed to load home page. Please try refreshing.</p>
      </main>
    )
  }

  return (
    <main className="container py-8 sm:py-12 space-y-12 sm:space-y-16">
      <Seo title="Banerjee Speaks — Sayan Banerjee" description={DEFAULT_DESCRIPTION} path="/" />
      <LatestArticles articles={data?.latest ?? []} />
      <MostPopular articles={data?.most_popular ?? []} />
      <CuratedPicks articles={data?.curated_picks ?? []} />
    </main>
  )
}
