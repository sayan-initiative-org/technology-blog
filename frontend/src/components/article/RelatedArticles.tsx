import { ArticleCard } from '@/components/article/ArticleCard'
import type { ArticleCard as ArticleCardType } from '@/types/api'

interface RelatedArticlesProps {
  relatedArticles: ArticleCardType[]
}

export function RelatedArticles({ relatedArticles }: RelatedArticlesProps) {
  if (relatedArticles.length === 0) return null

  return (
    <section aria-labelledby="related-articles-heading" className="mt-12">
      <h2 id="related-articles-heading" className="text-xl font-bold mb-4 text-foreground">
        Related Articles
      </h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {relatedArticles.slice(0, 3).map((article) => (
          <ArticleCard key={article.id} article={article} />
        ))}
      </div>
    </section>
  )
}
