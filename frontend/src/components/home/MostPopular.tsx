import { ArticleCard } from '@/components/article/ArticleCard'
import type { ArticleCard as ArticleCardType } from '@/types/api'

interface MostPopularProps {
  articles: ArticleCardType[]
}

export function MostPopular({ articles }: MostPopularProps) {
  return (
    <section aria-labelledby="popular-heading">
      <h2 id="popular-heading" className="text-2xl font-bold text-foreground mb-6">
        Most Popular
      </h2>
      {articles.length === 0 ? (
        <p className="text-muted-foreground">No articles yet.</p>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {articles.slice(0, 5).map((article) => (
            <ArticleCard key={article.id} article={article} />
          ))}
        </div>
      )}
    </section>
  )
}
