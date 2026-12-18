import { ArticleCard } from '@/components/article/ArticleCard'
import type { ArticleCard as ArticleCardType } from '@/types/api'

interface LatestArticlesProps {
  articles: ArticleCardType[]
}

export function LatestArticles({ articles }: LatestArticlesProps) {
  return (
    <section aria-labelledby="latest-heading">
      <h2 id="latest-heading" className="text-xl sm:text-2xl font-bold text-foreground mb-4 sm:mb-6">
        Latest Articles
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
