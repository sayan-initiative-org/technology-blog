import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { useForm, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useQuery } from '@tanstack/react-query'
import { X } from 'lucide-react'
import { articleMetadataSchema, type ArticleMetadataFormValues } from '@/schemas/article'
import { adminGetPublishedArticles } from '@/lib/api'
import { cn } from '@/lib/utils'
import type { ArticleCard } from '@/types/api'

interface ArticleMetadataFormProps {
  defaultValues?: Partial<ArticleMetadataFormValues>
  articleId: string
  onSubmit: (values: ArticleMetadataFormValues) => void
  isPending?: boolean
  onFormReady?: (getValues: () => ArticleMetadataFormValues) => void
}

export function ArticleMetadataForm({
  defaultValues,
  articleId,
  onSubmit,
  isPending = false,
  onFormReady,
}: ArticleMetadataFormProps) {
  const {
    register,
    handleSubmit,
    control,
    watch,
    setValue,
    reset,
    getValues,
    formState: { errors },
  } = useForm<ArticleMetadataFormValues>({
    resolver: zodResolver(articleMetadataSchema),
    defaultValues: {
      title: '',
      summary: '',
      tags: [],
      related_ids: [],
      quarter_theme_title: '',
    },
  })

  const summaryValue = watch('summary')
  const summaryRemaining = 300 - (summaryValue?.length ?? 0)

  const tags = watch('tags')
  const relatedIds = watch('related_ids')
  const [tagInput, setTagInput] = useState('')

  const { data: publishedArticles = [] } = useQuery<ArticleCard[]>({
    queryKey: ['admin', 'published-articles'],
    queryFn: adminGetPublishedArticles,
  })

  const availableArticles = publishedArticles.filter((a) => a.id !== articleId)

  // Only reset once when defaultValues first becomes available (e.g. after fetch).
  // Re-running on every render would wipe user edits because defaultValues is
  // an inline object literal with a new reference each render.
  const initialized = useRef(false)
  useEffect(() => {
    if (defaultValues && !initialized.current) {
      initialized.current = true
      reset({
        title: '',
        summary: '',
        tags: [],
        related_ids: [],
        quarter_theme_title: '',
        ...defaultValues,
      })
    }
  }, [defaultValues, reset])

  useEffect(() => {
    onFormReady?.(getValues)
  }, [onFormReady, getValues])

  function addTag(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key !== 'Enter') return
    e.preventDefault()
    const tag = tagInput.trim()
    if (!tag || tags.length >= 5 || tags.includes(tag)) return
    setValue('tags', [...tags, tag])
    setTagInput('')
  }

  function removeTag(tag: string) {
    setValue('tags', tags.filter((t) => t !== tag))
  }

  function toggleRelated(id: string) {
    if (relatedIds.includes(id)) {
      setValue('related_ids', relatedIds.filter((r) => r !== id))
    } else if (relatedIds.length < 3) {
      setValue('related_ids', [...relatedIds, id])
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-5">
      <div>
        <label htmlFor="meta-title" className="block text-sm font-medium text-foreground mb-1">
          Title <span aria-hidden="true" className="text-destructive">*</span>
        </label>
        <input
          id="meta-title"
          type="text"
          aria-required="true"
          aria-describedby={errors.title ? 'meta-title-error' : undefined}
          className={cn(
            'w-full rounded-md border px-3 py-2 text-sm bg-background text-foreground',
            'placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
            errors.title ? 'border-destructive' : 'border-input',
          )}
          {...register('title')}
        />
        {errors.title && (
          <p id="meta-title-error" role="alert" className="mt-1 text-xs text-destructive">
            {errors.title.message}
          </p>
        )}
      </div>

      <div>
        <div className="flex items-center justify-between mb-1">
          <label htmlFor="meta-summary" className="block text-sm font-medium text-foreground">
            Summary <span aria-hidden="true" className="text-destructive">*</span>
          </label>
          <span
            className={cn('text-xs', summaryRemaining < 50 ? 'text-destructive' : 'text-muted-foreground')}
            aria-live="polite"
            aria-label={`${summaryRemaining} summary characters remaining`}
          >
            {summaryRemaining} remaining
          </span>
        </div>
        <textarea
          id="meta-summary"
          rows={3}
          aria-required="true"
          aria-describedby={errors.summary ? 'meta-summary-error' : undefined}
          className={cn(
            'w-full rounded-md border px-3 py-2 text-sm bg-background text-foreground resize-y',
            'placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
            errors.summary ? 'border-destructive' : 'border-input',
          )}
          {...register('summary')}
        />
        {errors.summary && (
          <p id="meta-summary-error" role="alert" className="mt-1 text-xs text-destructive">
            {errors.summary.message}
          </p>
        )}
      </div>

      <div>
        <label htmlFor="meta-tags" className="block text-sm font-medium text-foreground mb-1">
          Tags <span className="text-xs text-muted-foreground">(max 5, press Enter to add)</span>
        </label>
        <div className={cn(
          'flex flex-wrap gap-1.5 rounded-md border p-2 bg-background',
          errors.tags ? 'border-destructive' : 'border-input',
        )}>
          {tags.map((tag) => (
            <span
              key={tag}
              className="flex items-center gap-1 rounded-full bg-secondary px-2 py-0.5 text-xs font-medium text-secondary-foreground"
            >
              {tag}
              <button
                type="button"
                onClick={() => removeTag(tag)}
                aria-label={`Remove tag ${tag}`}
                className="rounded-full hover:opacity-70 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
              >
                <X className="h-3 w-3" aria-hidden="true" />
              </button>
            </span>
          ))}
          {tags.length < 5 && (
            <input
              id="meta-tags"
              type="text"
              value={tagInput}
              onChange={(e) => setTagInput(e.target.value)}
              onKeyDown={addTag}
              placeholder="Add a tag..."
              aria-label="Add tag"
              className="flex-1 min-w-24 bg-transparent text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none"
            />
          )}
        </div>
        {errors.tags && (
          <p role="alert" className="mt-1 text-xs text-destructive">
            {Array.isArray(errors.tags) ? errors.tags[0]?.message : (errors.tags as { message?: string }).message}
          </p>
        )}
      </div>

      <div>
        <fieldset>
          <legend className="text-sm font-medium text-foreground mb-1">
            Related Articles <span className="text-xs text-muted-foreground">(max 3)</span>
          </legend>
          {availableArticles.length === 0 ? (
            <p className="text-xs text-muted-foreground">No published articles available.</p>
          ) : (
            <div className="space-y-1 max-h-40 overflow-y-auto rounded-md border border-input bg-background p-2">
              {availableArticles.map((a) => (
                <label key={a.id} className="flex items-center gap-2 cursor-pointer rounded px-2 py-1 hover:bg-accent">
                  <Controller
                    control={control}
                    name="related_ids"
                    render={() => (
                      <input
                        type="checkbox"
                        checked={relatedIds.includes(a.id)}
                        onChange={() => toggleRelated(a.id)}
                        disabled={!relatedIds.includes(a.id) && relatedIds.length >= 3}
                        className="accent-primary"
                        aria-label={`Select related article: ${a.title}`}
                      />
                    )}
                  />
                  <span className="text-sm text-foreground truncate">{a.title}</span>
                </label>
              ))}
            </div>
          )}
        </fieldset>
      </div>

      <div>
        <label htmlFor="meta-quarter-theme" className="block text-sm font-medium text-foreground mb-1">
          Quarter Theme Title <span className="text-xs text-muted-foreground">(optional)</span>
        </label>
        <input
          id="meta-quarter-theme"
          type="text"
          placeholder="e.g. Scaling Distributed Systems"
          className={cn(
            'w-full rounded-md border px-3 py-2 text-sm bg-background text-foreground',
            'placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
            errors.quarter_theme_title ? 'border-destructive' : 'border-input',
          )}
          {...register('quarter_theme_title')}
        />
        {errors.quarter_theme_title && (
          <p role="alert" className="mt-1 text-xs text-destructive">
            {errors.quarter_theme_title.message}
          </p>
        )}
      </div>

      <button
        type="submit"
        disabled={isPending}
        className={cn(
          'w-full rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground',
          'hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
          'disabled:opacity-50 disabled:cursor-not-allowed',
        )}
      >
        {isPending ? 'Saving...' : 'Save Metadata'}
      </button>
    </form>
  )
}
