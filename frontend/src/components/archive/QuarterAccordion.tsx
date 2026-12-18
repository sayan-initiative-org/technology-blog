import { useState } from 'react'
import { ChevronDown } from 'lucide-react'
import { cn, formatQuarterLabel } from '@/lib/utils'
import { ArticleCard } from '@/components/article/ArticleCard'
import type { Quarter, ArticleCard as ArticleCardType } from '@/types/api'

interface QuarterAccordionProps {
  quarter: Quarter
  articles: ArticleCardType[]
}

export function QuarterAccordion({ quarter, articles }: QuarterAccordionProps) {
  const [open, setOpen] = useState(false)
  const headingId = `quarter-heading-${quarter.id}`
  const panelId = `quarter-panel-${quarter.id}`
  const label = formatQuarterLabel(quarter.year, quarter.quarter_number)

  return (
    <div className="rounded-lg border bg-card">
      <h3>
        <button
          type="button"
          id={headingId}
          aria-expanded={open}
          aria-controls={panelId}
          onClick={() => setOpen((p) => !p)}
          className="flex w-full items-center justify-between gap-3 px-4 py-4 sm:px-5 text-left"
        >
          <span className="flex flex-col gap-0.5">
            <span className="text-base font-semibold text-card-foreground">{label}</span>
            {quarter.theme_title && (
              <span className="text-sm text-muted-foreground">{quarter.theme_title}</span>
            )}
          </span>
          <span className="flex items-center gap-3 shrink-0">
            <span className="text-sm text-muted-foreground">
              {articles.length} {articles.length === 1 ? 'article' : 'articles'}
            </span>
            <ChevronDown
              className={cn('h-4 w-4 text-muted-foreground transition-transform duration-200', open && 'rotate-180')}
              aria-hidden="true"
            />
          </span>
        </button>
      </h3>

      <div
        id={panelId}
        role="region"
        aria-labelledby={headingId}
        hidden={!open}
        className={cn('px-3 pb-3 sm:px-5 sm:pb-5', !open && 'hidden')}
      >
        {articles.length === 0 ? (
          <p className="text-sm text-muted-foreground">No articles in this quarter.</p>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2">
            {articles.map((article) => (
              <ArticleCard key={article.id} article={article} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
