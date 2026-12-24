import { useEffect, useRef, useState, useCallback } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  adminGetArticle,
  adminSaveArticle,
  adminPublishArticle,
  adminUnpublishArticle,
  ApiError,
} from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { RichEditor } from '@/components/admin/RichEditor'
import { ArticlePreview, EditPreviewToggle } from '@/components/article/ArticlePreview'
import { ArticleMetadataForm } from '@/components/admin/ArticleMetadataForm'
import { cn } from '@/lib/utils'
import type { ArticleMetadataFormValues } from '@/schemas/article'

const AUTO_SAVE_INTERVAL_MS = 30_000

export function AdminEditorPage() {
  const { id = '' } = useParams<{ id: string }>()
  const queryClient = useQueryClient()

  const [bodyJson, setBodyJson] = useState<unknown>(null)
  const [mode, setMode] = useState<'edit' | 'preview'>('edit')
  const [toast, setToast] = useState<string | null>(null)
  const [staleWarning, setStaleWarning] = useState(false)
  const lastSavedUpdatedAt = useRef<string | null>(null)
  const getMetadataValues = useRef<(() => ArticleMetadataFormValues) | null>(null)

  const { data: article, isLoading, error } = useQuery({
    queryKey: queryKeys.articleById(id),
    queryFn: () => adminGetArticle(id),
    enabled: id !== '',
  })

  useEffect(() => {
    if (article) {
      document.title = `Edit: ${article.title} — Admin`
      if (bodyJson === null) {
        setBodyJson(article.body_json)
      }
      lastSavedUpdatedAt.current = article.updated_at
    }
  }, [article, bodyJson])

  const saveMutation = useMutation({
    mutationFn: (data: Parameters<typeof adminSaveArticle>[1]) => adminSaveArticle(id, data),
    onSuccess: (updated) => {
      lastSavedUpdatedAt.current = updated.updated_at
      void queryClient.invalidateQueries({ queryKey: queryKeys.articleById(id) })
      showToast('Auto-saved')
    },
    onError: (err) => {
      console.error('[AdminEditorPage] save error:', err)
      showToast(err instanceof ApiError ? err.message : 'Save failed.')
    },
  })

  const publishMutation = useMutation({
    // Save current form values first, then publish — ensures DB is in sync before the publish check.
    mutationFn: async () => {
      const liveValues = getMetadataValues.current?.()
      if (liveValues && article) {
        await adminSaveArticle(id, {
          title: liveValues.title,
          summary: liveValues.summary,
          body_json: bodyJson ?? article.body_json,
          tags: liveValues.tags,
          quarter_theme_title: liveValues.quarter_theme_title,
        })
      }
      return adminPublishArticle(id)
    },
    onSuccess: (updated) => {
      lastSavedUpdatedAt.current = updated.updated_at
      void queryClient.invalidateQueries({ queryKey: queryKeys.articleById(id) })
      showToast('Published')
    },
    onError: (err) => {
      console.error('[AdminEditorPage] publish error:', err)
      showToast(err instanceof ApiError ? err.message : 'Publish failed.')
    },
  })

  const unpublishMutation = useMutation({
    mutationFn: () => adminUnpublishArticle(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.articleById(id) })
      showToast('Unpublished')
    },
    onError: (err) => {
      console.error('[AdminEditorPage] unpublish error:', err)
    },
  })

  function showToast(msg: string) {
    setToast(msg)
    setTimeout(() => setToast(null), 3000)
  }

  const doAutoSave = useCallback(() => {
    if (!article || !bodyJson) return
    if (article.updated_at !== lastSavedUpdatedAt.current && lastSavedUpdatedAt.current !== null) {
      setStaleWarning(true)
      return
    }
    saveMutation.mutate({
      title: article.title,
      summary: article.summary,
      body_json: bodyJson,
      tags: article.tags,
      updated_at: lastSavedUpdatedAt.current ?? undefined,
    })
  }, [article, bodyJson, saveMutation])

  useEffect(() => {
    const timer = setInterval(doAutoSave, AUTO_SAVE_INTERVAL_MS)
    return () => clearInterval(timer)
  }, [doAutoSave])

  const handleFormReady = useCallback((fn: () => ArticleMetadataFormValues) => {
    getMetadataValues.current = fn
  }, [])

  function handleMetadataSave(values: ArticleMetadataFormValues) {
    if (!article) return
    saveMutation.mutate({
      title: values.title,
      summary: values.summary,
      body_json: bodyJson ?? article.body_json,
      tags: values.tags,
      quarter_theme_title: values.quarter_theme_title,
    })
  }

  function handlePublish() {
    const liveValues = getMetadataValues.current?.()
    const title = liveValues?.title ?? article?.title
    const summary = liveValues?.summary ?? article?.summary
    if (!title?.trim() || !summary?.trim()) {
      showToast('Title and summary are required before publishing.')
      return
    }
    publishMutation.mutate()
  }

  const publishError =
    publishMutation.error instanceof ApiError ? publishMutation.error : null

  if (isLoading) {
    return (
      <main className="p-4 sm:p-6 lg:p-8">
        <div className="space-y-4">
          <div className="h-10 w-64 animate-pulse rounded bg-muted" />
          <div className="h-96 animate-pulse rounded-lg bg-muted" />
        </div>
      </main>
    )
  }

  if (error) {
    const message = error instanceof ApiError ? error.message : 'Failed to load article.'
    console.error('[AdminEditorPage] load error:', error)
    return (
      <main className="p-4 sm:p-6 lg:p-8">
        <p role="alert" className="text-destructive">{message}</p>
      </main>
    )
  }

  if (!article) return null

  return (
    <main className="p-4 sm:p-6 lg:p-8">
      <div
        aria-live="polite"
        aria-atomic="true"
        className="fixed top-4 right-4 left-4 sm:left-auto z-50 flex justify-end pointer-events-none"
      >
        {toast && (
          <div className="rounded-md border bg-card px-4 py-2 text-sm shadow-md text-foreground">
            {toast}
          </div>
        )}
      </div>

      {staleWarning && (
        <div role="alert" className="mb-4 rounded-md border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          Content was updated elsewhere — refresh to get the latest version before saving.
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 mb-6 sticky top-14 md:top-16 z-20 bg-background py-3 border-b">
        <div className="flex min-w-0 items-center gap-2">
          <h1 className="text-lg sm:text-xl font-bold text-foreground truncate sm:max-w-xs">{article.title || 'Untitled'}</h1>
          <span className={cn(
            'shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium',
            article.status === 'published'
              ? 'bg-green-100 text-green-800'
              : 'bg-yellow-100 text-yellow-800',
          )}>
            {article.status}
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={saveMutation.isPending}
            onClick={() => {
              const liveValues = getMetadataValues.current?.()
              handleMetadataSave(liveValues ?? {
                title: article.title,
                summary: article.summary ?? '',
                tags: article.tags,
                quarter_theme_title: article.quarter?.theme_title ?? undefined,
              })
            }}
            className="rounded-md border border-border px-4 py-2 text-sm font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
          >
            Save Draft
          </button>
          {article.status === 'published' ? (
            <button
              type="button"
              disabled={unpublishMutation.isPending}
              onClick={() => unpublishMutation.mutate()}
              className="rounded-md border border-border px-4 py-2 text-sm font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
            >
              Unpublish
            </button>
          ) : (
            <button
              type="button"
              disabled={publishMutation.isPending || saveMutation.isPending}
              onClick={handlePublish}
              className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
            >
              {publishMutation.isPending ? 'Publishing...' : 'Publish'}
            </button>
          )}
        </div>
      </div>

      {publishError && (
        <p role="alert" className="mb-4 text-sm text-destructive">{publishError.message}</p>
      )}

      <div className="flex flex-col lg:flex-row gap-8">
        <div className="flex-1 min-w-0 space-y-4">
          <EditPreviewToggle mode={mode} onChange={setMode} />
          {/* Keep the editor mounted while previewing so cursor and undo history survive. */}
          <div className={cn(mode === 'preview' && 'hidden')}>
            <RichEditor value={bodyJson ?? article.body_json} onChange={setBodyJson} />
          </div>
          {mode === 'preview' && (
            <ArticlePreview
              title={getMetadataValues.current?.().title || article.title}
              bodyJson={bodyJson ?? article.body_json}
            />
          )}
        </div>

        <aside className="w-full lg:w-80 shrink-0">
          <div className="rounded-lg border bg-card p-4 sm:p-5">
            <h2 className="text-base font-semibold text-card-foreground mb-4">Metadata</h2>
            <ArticleMetadataForm
              defaultValues={{
                title: article.title,
                summary: article.summary ?? '',
                tags: article.tags,
                quarter_theme_title: article.quarter?.theme_title ?? undefined,
              }}
              onSubmit={handleMetadataSave}
              isPending={saveMutation.isPending}
              onFormReady={handleFormReady}
            />
          </div>
        </aside>
      </div>
    </main>
  )
}
