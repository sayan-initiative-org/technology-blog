import { cn } from '@/lib/utils'
import { ArticleBody } from './ArticleBody'

interface ArticlePreviewProps {
  title: string
  bodyJson: unknown
}

/** Renders a draft exactly as the published article page does (title + body). */
export function ArticlePreview({ title, bodyJson }: ArticlePreviewProps) {
  return (
    <section aria-label="Article preview" className="rounded-lg border bg-background p-6 sm:p-8">
      <p className="mb-4 inline-block rounded-full bg-muted px-2.5 py-0.5 text-xs font-medium text-muted-foreground">
        Preview — not published
      </p>
      <h1 className="text-3xl font-bold text-foreground leading-tight mb-8">
        {title || 'Untitled'}
      </h1>
      {bodyJson ? (
        <ArticleBody bodyJson={bodyJson} />
      ) : (
        <p className="text-sm text-muted-foreground">Nothing to preview yet — add some content in Edit mode.</p>
      )}
    </section>
  )
}

interface EditPreviewToggleProps {
  mode: 'edit' | 'preview'
  onChange: (mode: 'edit' | 'preview') => void
}

export function EditPreviewToggle({ mode, onChange }: EditPreviewToggleProps) {
  return (
    <div role="group" aria-label="Editor mode" className="inline-flex rounded-md border border-border p-0.5">
      {(['edit', 'preview'] as const).map((value) => (
        <button
          key={value}
          type="button"
          aria-pressed={mode === value}
          onClick={() => onChange(value)}
          className={cn(
            'rounded px-3 py-1 text-sm font-medium capitalize transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
            mode === value ? 'bg-accent text-accent-foreground' : 'text-muted-foreground hover:text-foreground',
          )}
        >
          {value}
        </button>
      ))}
    </div>
  )
}
