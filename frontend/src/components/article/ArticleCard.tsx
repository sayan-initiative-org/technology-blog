import { Link } from 'react-router-dom'
import { Clock } from 'lucide-react'
import { formatRelativeTime, formatQuarterLabel } from '@/lib/utils'
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip'
import type { ArticleCard as ArticleCardType } from '@/types/api'

interface ArticleCardProps {
  article: ArticleCardType
}

export function ArticleCard({ article }: ArticleCardProps) {
  return (
    <article className="group rounded-lg border bg-card p-4 sm:p-5 transition-shadow hover:shadow-md">
      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground mb-2">
        {article.quarter && (
          <span className="rounded-full bg-secondary px-2 py-0.5 font-medium text-secondary-foreground">
            {formatQuarterLabel(article.quarter.year, article.quarter.quarter_number)}
            {article.quarter.theme_title ? ` — ${article.quarter.theme_title}` : ''}
          </span>
        )}
        {article.published_at && (
          <time dateTime={article.published_at}>{formatRelativeTime(article.published_at)}</time>
        )}
        <span className="flex items-center gap-1">
          <Clock className="h-3 w-3" aria-hidden="true" />
          {article.reading_time_minutes} min read
        </span>
      </div>

      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <h3 className="line-clamp-2 text-lg font-semibold text-card-foreground group-hover:text-primary mb-2 leading-snug">
              <Link
                to={`/articles/${article.slug}`}
                className="focus-visible:outline-none focus-visible:underline"
              >
                {article.title}
              </Link>
            </h3>
          </TooltipTrigger>
          <TooltipContent side="top">
            {article.title}
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>

      <p className="text-sm text-muted-foreground line-clamp-3">{article.summary}</p>
    </article>
  )
}
