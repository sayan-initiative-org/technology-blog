import { useParams } from 'react-router-dom'
import { Clock } from 'lucide-react'
import { useArticle } from '@/hooks/useArticle'
import { ApiError } from '@/lib/api'
import { formatRelativeTime, formatQuarterLabel } from '@/lib/utils'
import { ArticleBody } from '@/components/article/ArticleBody'
import { TableOfContents } from '@/components/article/TableOfContents'
import { ReactionBar } from '@/components/article/ReactionBar'
import { CommentSection } from '@/components/article/CommentSection'
import { RelatedArticles } from '@/components/article/RelatedArticles'
import { NotFoundPage } from '@/routes/NotFoundPage'
import { Seo } from '@/components/seo/Seo'
import { DEFAULT_DESCRIPTION, truncateDescription } from '@/lib/seo'
import type { ArticleCard } from '@/types/api'

function ArticlePageSkeleton() {
  return (
    <main className="container py-6 sm:py-12">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="h-8 w-3/4 animate-pulse rounded bg-muted" />
        <div className="h-4 w-1/3 animate-pulse rounded bg-muted" />
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map((n) => (
            <div key={n} className="h-4 w-full animate-pulse rounded bg-muted" />
          ))}
        </div>
      </div>
    </main>
  )
}

export function ArticlePage() {
  const { slug = '' } = useParams<{ slug: string }>()
  const { data: article, isLoading, error } = useArticle(slug)

  if (isLoading) return <ArticlePageSkeleton />

  if (error instanceof ApiError && error.status === 404) {
    return <NotFoundPage />
  }

  if (error) {
    return (
      <main className="container py-12">
        <p role="alert" className="text-destructive">Failed to load article. Please try refreshing.</p>
      </main>
    )
  }

  if (!article) return null

  const relatedArticleCards: ArticleCard[] = article.related_articles ?? []
  const description = article.summary ? truncateDescription(article.summary) : DEFAULT_DESCRIPTION

  return (
    <main className="container py-6 sm:py-12">
      <Seo
        title={article.title}
        description={description}
        path={`/articles/${article.slug}`}
        article={{
          title: article.title,
          description,
          slug: article.slug,
          publishedAt: article.published_at,
          updatedAt: article.updated_at,
          tags: article.tags,
        }}
      />
      {/* Stack on small screens: the mobile "Contents" toggle sits above the
          article; only at lg does the TOC become a sidebar beside it. */}
      <div className="lg:flex lg:gap-10">
        <TableOfContents />

        <div className="flex-1 min-w-0">
          <header className="mb-6 sm:mb-8">
            {article.quarter && (
              <span className="inline-block rounded-full bg-secondary px-3 py-1 text-xs font-medium text-secondary-foreground mb-3">
                {formatQuarterLabel(article.quarter.year, article.quarter.quarter_number)}
                {article.quarter.theme_title ? ` — ${article.quarter.theme_title}` : ''}
              </span>
            )}

            <h1 className="text-2xl sm:text-3xl font-bold text-foreground leading-tight mb-3 break-words">
              {article.title}
            </h1>

            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted-foreground">
              <span>Sayan</span>
              {article.published_at && (
                <time dateTime={article.published_at}>
                  {formatRelativeTime(article.published_at)}
                </time>
              )}
              <span className="flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                {article.reading_time_minutes} min read
              </span>
            </div>

            {article.tags.length > 0 && (
              <div className="flex flex-wrap gap-2 mt-4" aria-label="Article tags">
                {article.tags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-full bg-muted px-2.5 py-0.5 text-xs font-medium text-muted-foreground"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}
          </header>

          <ArticleBody bodyJson={article.body_json} />

          <ReactionBar articleId={article.id} />

          <CommentSection articleId={article.id} />

          {relatedArticleCards.length > 0 && (
            <RelatedArticles relatedArticles={relatedArticleCards} />
          )}
        </div>
      </div>
    </main>
  )
}
