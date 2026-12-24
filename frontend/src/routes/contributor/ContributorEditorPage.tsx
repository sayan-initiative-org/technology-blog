import { useEffect, useRef, useState, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import {
  contributorGetArticle,
  contributorCreateArticle,
  contributorUpdateArticle,
  contributorSubmitArticle,
  contributorListArticles,
  ApiError,
} from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { RichEditor } from '@/components/admin/RichEditor'
import { ArticlePreview, EditPreviewToggle } from '@/components/article/ArticlePreview'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { Send, ArrowLeft } from 'lucide-react'

const AUTO_SAVE_MS = 30_000

export function ContributorEditorPage() {
  const { id } = useParams<{ id: string }>()
  const isNew = !id || id === 'new'
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const [articleId, setArticleId] = useState<string | null>(isNew ? null : (id ?? null))
  const [title, setTitle] = useState('Untitled')
  const [mode, setMode] = useState<'edit' | 'preview'>('edit')
  const [summary, setSummary] = useState('')
  const [bodyJson, setBodyJson] = useState<unknown>(null)
  const [saveMsg, setSaveMsg] = useState<string | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const isDirty = useRef(false)

  useEffect(() => {
    document.title = isNew ? 'New Draft — Contributor' : 'Edit Draft — Contributor'
  }, [isNew])

  const { data: article, isLoading } = useQuery({
    queryKey: queryKeys.contributorArticle(articleId ?? ''),
    queryFn: () => contributorGetArticle(articleId!),
    enabled: !!articleId,
  })

  // Used to check 1-active-submission cap before enabling Submit button
  const { data: allArticles } = useQuery({
    queryKey: queryKeys.contributorArticles(),
    queryFn: contributorListArticles,
  })

  const hasActiveSubmission = (allArticles ?? []).some(
    (a) =>
      (a.status === 'submitted' || a.status === 'revisions_requested') &&
      a.id !== articleId,
  )

  useEffect(() => {
    if (article) {
      setTitle(article.title)
      setSummary(article.summary ?? '')
      if (bodyJson === null) setBodyJson(article.body_json)
    }
  }, [article, bodyJson])

  function showSaveMsg(msg: string) {
    setSaveMsg(msg)
    setTimeout(() => setSaveMsg(null), 3000)
  }

  const createMutation = useMutation({
    mutationFn: (t: string) => contributorCreateArticle(t),
    onSuccess: (created) => {
      setArticleId(created.id)
      void navigate(`/contributor/articles/${created.id}/edit`, { replace: true })
    },
  })

  const saveMutation = useMutation({
    mutationFn: () =>
      contributorUpdateArticle(articleId!, {
        title,
        summary,
        body_json: bodyJson ? JSON.stringify(bodyJson) : undefined,
      }),
    onSuccess: () => {
      isDirty.current = false
      void queryClient.invalidateQueries({ queryKey: queryKeys.contributorArticles() })
      showSaveMsg('Saved')
    },
    onError: (err) => showSaveMsg(err instanceof ApiError ? err.message : 'Save failed.'),
  })

  const submitMutation = useMutation({
    mutationFn: async () => {
      if (isDirty.current && articleId) {
        await contributorUpdateArticle(articleId, {
          title,
          summary,
          body_json: bodyJson ? JSON.stringify(bodyJson) : undefined,
        })
      }
      return contributorSubmitArticle(articleId!)
    },
    onSuccess: () => {
      toast.success('Article submitted for review')
      void queryClient.invalidateQueries({ queryKey: queryKeys.contributorArticles() })
      navigate('/contributor')
    },
    onError: (err) => setSubmitError(err instanceof ApiError ? err.message : 'Could not submit.'),
  })

  // Auto-save: create or save on interval when dirty
  const autoSave = useCallback(async () => {
    if (!isDirty.current) return
    if (!articleId) {
      createMutation.mutate(title)
    } else {
      saveMutation.mutate()
    }
  }, [articleId, title, createMutation, saveMutation])

  useEffect(() => {
    const interval = setInterval(() => { void autoSave() }, AUTO_SAVE_MS)
    return () => clearInterval(interval)
  }, [autoSave])

  // Unsaved changes guard
  useEffect(() => {
    function handleBeforeUnload(e: BeforeUnloadEvent) {
      if (isDirty.current) {
        e.preventDefault()
        e.returnValue = ''
      }
    }
    window.addEventListener('beforeunload', handleBeforeUnload)
    return () => window.removeEventListener('beforeunload', handleBeforeUnload)
  }, [])

  function handleSaveNow() {
    if (!articleId) {
      createMutation.mutate(title)
    } else {
      saveMutation.mutate()
    }
  }

  const isReadOnly = article?.status === 'submitted' || article?.status === 'published'

  if (!isNew && isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-muted-foreground border-t-foreground" aria-label="Loading" />
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full">
      {/* Sticky header */}
      <div className="sticky top-14 md:top-16 z-20 flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-border bg-background/95 backdrop-blur px-4 sm:px-6 py-3">
        <button
          onClick={() => navigate('/contributor')}
          className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Dashboard
        </button>
        <div className="flex flex-wrap items-center justify-end gap-2">
          {saveMsg && (
            <span className="text-xs text-muted-foreground" aria-live="polite">{saveMsg}</span>
          )}
          {!isReadOnly && (
            <>
              <Button
                size="sm"
                variant="outline"
                onClick={handleSaveNow}
                disabled={saveMutation.isPending || createMutation.isPending}
              >
                {saveMutation.isPending ? 'Saving…' : 'Save'}
              </Button>
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span tabIndex={hasActiveSubmission ? 0 : -1} className="inline-flex">
                      <Button
                        size="sm"
                        onClick={() => submitMutation.mutate()}
                        disabled={submitMutation.isPending || !articleId || hasActiveSubmission}
                        aria-disabled={hasActiveSubmission || undefined}
                      >
                        <Send className="h-3 w-3 mr-1" aria-hidden="true" />
                        {submitMutation.isPending ? 'Submitting…' : 'Submit for review'}
                      </Button>
                    </span>
                  </TooltipTrigger>
                  {hasActiveSubmission && (
                    <TooltipContent>
                      You already have a submission under review
                    </TooltipContent>
                  )}
                </Tooltip>
              </TooltipProvider>
            </>
          )}
          {isReadOnly && (
            <span className="text-xs text-muted-foreground px-2 py-1 rounded bg-muted">
              {article?.status === 'submitted' ? 'Under review — editing locked' : 'Published'}
            </span>
          )}
        </div>
      </div>

      <div className="mx-auto w-full max-w-4xl px-4 sm:px-6 py-6 sm:py-8 space-y-6">
        {submitError && (
          <div role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
            {submitError}
            <button className="ml-2 underline" onClick={() => setSubmitError(null)}>Dismiss</button>
          </div>
        )}

        {article?.status === 'revisions_requested' && article.revision_notes && (
          <div className="rounded-md border border-amber-200 bg-amber-50 dark:border-amber-800 dark:bg-amber-950 px-4 py-3">
            <p className="text-sm font-semibold text-amber-700 dark:text-amber-300 mb-1">Editor revision notes</p>
            <p className="text-sm text-amber-800 dark:text-amber-200 whitespace-pre-wrap">{article.revision_notes}</p>
          </div>
        )}

        <div>
          <label htmlFor="article-title" className="sr-only">Title</label>
          <input
            id="article-title"
            type="text"
            placeholder="Article title"
            value={title}
            disabled={isReadOnly}
            onChange={(e) => { setTitle(e.target.value); isDirty.current = true }}
            className="w-full text-2xl sm:text-3xl font-bold bg-transparent border-none outline-none text-foreground placeholder:text-muted-foreground disabled:opacity-60"
          />
        </div>

        <div>
          <label htmlFor="article-summary" className="text-sm font-medium text-muted-foreground block mb-1">
            Summary
          </label>
          <Textarea
            id="article-summary"
            placeholder="A short description shown in article cards (optional)"
            value={summary}
            disabled={isReadOnly}
            maxLength={500}
            rows={2}
            className="resize-none"
            onChange={(e) => { setSummary(e.target.value); isDirty.current = true }}
          />
        </div>

        <EditPreviewToggle mode={mode} onChange={setMode} />
        {/* Keep the editor mounted while previewing so cursor and undo history survive. */}
        <div className={mode === 'preview' ? 'hidden' : undefined}>
          <RichEditor
            value={bodyJson}
            editable={!isReadOnly}
            onChange={(json) => { setBodyJson(json); isDirty.current = true }}
          />
        </div>
        {mode === 'preview' && <ArticlePreview title={title} bodyJson={bodyJson} />}
      </div>
    </div>
  )
}
