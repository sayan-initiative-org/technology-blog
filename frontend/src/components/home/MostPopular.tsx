import { ArticleCard } from '@/components/article/ArticleCard'
import type { ArticleCard as ArticleCardType } from '@/types/api'

interface MostPopularProps {
  articles: ArticleCardType[]
}

export function MostPopular({ articles }: MostPopularProps) {
  if (articles.length === 0) return null

  return (
    <section aria-labelledby="popular-heading">
      <h2 id="popular-heading" className="text-xl sm:text-2xl font-bold text-foreground mb-4 sm:mb-6">
        Most Popular
      </h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {articles.slice(0, 6).map((article) => (
          <div key={article.id} className="border-t-2 border-primary rounded-lg overflow-hidden">
            <ArticleCard article={article} />
          </div>
        ))}
      </div>
    </section>
  )
}
