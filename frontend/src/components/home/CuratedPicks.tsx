import { ArticleCard } from '@/components/article/ArticleCard'
import type { ArticleCard as ArticleCardType } from '@/types/api'

interface CuratedPicksProps {
  articles: ArticleCardType[]
}

export function CuratedPicks({ articles }: CuratedPicksProps) {
  if (articles.length === 0) return null

  return (
    <section aria-labelledby="curated-heading">
      <h2 id="curated-heading" className="text-xl sm:text-2xl font-bold text-foreground mb-4 sm:mb-6">
        Sayan's Picks
      </h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {articles.map((article) => (
          <ArticleCard key={article.id} article={article} />
        ))}
      </div>
    </section>
  )
}
