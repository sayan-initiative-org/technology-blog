import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { FilePlus, Pencil, Send, RotateCcw, Trash2, ChevronDown, ChevronRight, Upload } from 'lucide-react'
import {
  contributorListArticles,
  contributorSubmitArticle,
  contributorWithdrawArticle,
  contributorDeleteArticle,
  type ContributorArticle,
  ApiError,
} from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { Button } from '@/components/ui/button'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { formatRelativeTime } from '@/lib/utils'

const STATUS_LABELS: Record<string, string> = {
  draft: 'Draft',
  submitted: 'Under review',
  revisions_requested: 'Revisions requested',
  published: 'Published',
}

const STATUS_COLORS: Record<string, string> = {
  draft: 'text-muted-foreground',
  submitted: 'text-blue-600 dark:text-blue-400',
  revisions_requested: 'text-amber-600 dark:text-amber-400',
  published: 'text-green-600 dark:text-green-400',
}

function SkeletonCard() {
  return (
    <div className="rounded-lg border border-border p-4 animate-pulse">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
        <div className="min-w-0 flex-1 space-y-2">
          <div className="h-4 w-3/5 rounded bg-muted" />
          <div className="h-3 w-1/4 rounded bg-muted" />
        </div>
        <div className="flex gap-2 shrink-0">
          <div className="h-8 w-16 rounded bg-muted" />
        </div>
      </div>
    </div>
  )
}

export function ContributorDashboardPage() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [deleteConfirm, setDeleteConfirm] = useState<{ id: string; title: string } | null>(null)
  const [withdrawConfirm, setWithdrawConfirm] = useState<{ id: string; title: string } | null>(null)
  const [expandedFeedback, setExpandedFeedback] = useState<Set<string>>(new Set())

  useEffect(() => {
    document.title = 'My Dashboard — Contributor'
  }, [])

  const { data: articles, isLoading, isError, refetch } = useQuery({
    queryKey: queryKeys.contributorArticles(),
    queryFn: contributorListArticles,
  })

  const submitMutation = useMutation({
    mutationFn: contributorSubmitArticle,
    onSuccess: () => {
      toast.success('Article submitted for review')
      void queryClient.invalidateQueries({ queryKey: queryKeys.contributorArticles() })
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : 'Could not submit article.'),
  })

  const withdrawMutation = useMutation({
    mutationFn: contributorWithdrawArticle,
    onMutate: async (id) => {
      setWithdrawConfirm(null)
      await queryClient.cancelQueries({ queryKey: queryKeys.contributorArticles() })
      const prev = queryClient.getQueryData<ContributorArticle[]>(queryKeys.contributorArticles())
      queryClient.setQueryData<ContributorArticle[]>(queryKeys.contributorArticles(), (old) =>
        old?.map((a) => (a.id === id ? { ...a, status: 'draft' as const } : a)) ?? []
      )
      return { prev }
    },
    onSuccess: () => {
      toast.success('Submission withdrawn')
      void queryClient.invalidateQueries({ queryKey: queryKeys.contributorArticles() })
    },
    onError: (err, _id, ctx) => {
      if (ctx?.prev) queryClient.setQueryData(queryKeys.contributorArticles(), ctx.prev)
      toast.error(err instanceof ApiError ? err.message : 'Could not withdraw article.')
    },
  })

  const deleteMutation = useMutation({
    mutationFn: contributorDeleteArticle,
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.contributorArticles() })
      setDeleteConfirm(null)
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : 'Could not delete article.'),
  })

  function toggleFeedback(id: string) {
    setExpandedFeedback((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  if (isLoading) {
    return (
      <div className="mx-auto max-w-4xl px-4 sm:px-6 py-6 sm:py-10">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-6 sm:mb-8">
          <h1 className="text-xl sm:text-2xl font-bold text-foreground">My Dashboard</h1>
        </div>
        <div aria-busy="true" aria-label="Loading articles" className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => <SkeletonCard key={i} />)}
        </div>
      </div>
    )
  }

  if (isError) {
    return (
      <div className="mx-auto max-w-4xl px-4 sm:px-6 py-6 sm:py-10">
        <h1 className="text-xl sm:text-2xl font-bold text-foreground mb-6 sm:mb-8">My Dashboard</h1>
        <div className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-4 text-sm text-destructive flex items-center justify-between gap-3">
          <span>Failed to load your articles.</span>
          <Button size="sm" variant="outline" onClick={() => void refetch()}>Retry</Button>
        </div>
      </div>
    )
  }

  const allArticles = articles ?? []
  const drafts = allArticles.filter((a) => a.status === 'draft')
  const active = allArticles.filter((a) => ['submitted', 'revisions_requested'].includes(a.status))
  const published = allArticles.filter((a) => a.status === 'published')

  return (
    <div className="mx-auto max-w-4xl px-4 sm:px-6 py-6 sm:py-10">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6 sm:mb-8">
        <h1 className="text-xl sm:text-2xl font-bold text-foreground">My Dashboard</h1>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => navigate('/contributor/upload')}>
            <Upload className="h-4 w-4 mr-2" aria-hidden="true" /> Upload
          </Button>
          <Button onClick={() => navigate('/contributor/articles/new')} size="sm">
            <FilePlus className="h-4 w-4 mr-2" aria-hidden="true" /> New draft
          </Button>
        </div>
      </div>

      {allArticles.length === 0 && (
        <div className="rounded-lg border border-dashed border-border py-10 sm:py-16 text-center">
          <p className="text-muted-foreground mb-4">You haven't written anything yet.</p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-3 px-4">
            <Button onClick={() => navigate('/contributor/articles/new')}>
              <FilePlus className="h-4 w-4 mr-2" aria-hidden="true" /> Write your first article
            </Button>
            <Button variant="outline" onClick={() => navigate('/contributor/upload')}>
              <Upload className="h-4 w-4 mr-2" aria-hidden="true" /> Upload a file
            </Button>
          </div>
        </div>
      )}

      {active.length > 0 && (
        <section className="mb-8">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground mb-3">Active</h2>
          <div className="space-y-3">
            {active.map((article) => {
              const feedbackOpen = expandedFeedback.has(article.id)
              return (
                <div key={article.id} className="rounded-lg border border-border p-4">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
                    <div className="min-w-0 flex-1">
                      <p className="font-medium text-foreground truncate">{article.title}</p>
                      <p className={`text-xs mt-1 ${STATUS_COLORS[article.status]}`}>
                        {STATUS_LABELS[article.status]}
                        <span className="text-muted-foreground ml-2">· {formatRelativeTime(article.updated_at)}</span>
                      </p>
                      {article.status === 'revisions_requested' && article.revision_notes && (
                        <div className="mt-2">
                          <button
                            onClick={() => toggleFeedback(article.id)}
                            aria-expanded={feedbackOpen}
                            className="flex items-center gap-1 text-xs font-medium text-amber-700 dark:text-amber-300 hover:underline"
                          >
                            {feedbackOpen
                              ? <ChevronDown className="h-3 w-3" aria-hidden="true" />
                              : <ChevronRight className="h-3 w-3" aria-hidden="true" />
                            }
                            View feedback
                          </button>
                          {feedbackOpen && (
                            <div
                              aria-live="polite"
                              className="mt-2 rounded-md border border-amber-200 bg-amber-50 dark:border-amber-800 dark:bg-amber-950 px-3 py-2"
                            >
                              <p className="text-xs font-semibold text-amber-700 dark:text-amber-300 mb-1">Editor notes</p>
                              <p className="text-xs text-amber-800 dark:text-amber-200 whitespace-pre-wrap">{article.revision_notes}</p>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                    <div className="flex flex-wrap items-center gap-2 shrink-0">
                      {article.status === 'revisions_requested' && (
                        <Link to={`/contributor/articles/${article.id}/edit`}>
                          <Button size="sm" variant="outline">
                            <Pencil className="h-3 w-3 mr-1" aria-hidden="true" /> Edit
                          </Button>
                        </Link>
                      )}
                      {article.status === 'submitted' && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => setWithdrawConfirm({ id: article.id, title: article.title })}
                          disabled={withdrawMutation.isPending}
                        >
                          <RotateCcw className="h-3 w-3 mr-1" aria-hidden="true" /> Withdraw
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </section>
      )}

      {drafts.length > 0 && (
        <section className="mb-8">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground mb-3">Drafts</h2>
          <div className="space-y-3">
            {drafts.map((article) => (
              <div key={article.id} className="rounded-lg border border-border p-4">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <div className="min-w-0">
                    <p className="font-medium text-foreground truncate">{article.title}</p>
                    <p className="text-xs text-muted-foreground mt-1">
                      Updated {formatRelativeTime(article.updated_at)}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <Link to={`/contributor/articles/${article.id}/edit`}>
                      <Button size="sm" variant="outline">
                        <Pencil className="h-3 w-3 mr-1" aria-hidden="true" /> Edit
                      </Button>
                    </Link>
                    <Button
                      size="sm"
                      onClick={() => submitMutation.mutate(article.id)}
                      disabled={submitMutation.isPending}
                    >
                      <Send className="h-3 w-3 mr-1" aria-hidden="true" /> Submit
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-destructive hover:text-destructive"
                      onClick={() => setDeleteConfirm({ id: article.id, title: article.title })}
                    >
                      <Trash2 className="h-3 w-3" aria-hidden="true" />
                      <span className="sr-only">Delete</span>
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {published.length > 0 && (
        <section>
          <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground mb-3">Published</h2>
          <div className="space-y-3">
            {published.map((article) => (
              <div key={article.id} className="rounded-lg border border-border p-4">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <div className="min-w-0">
                    <p className="font-medium text-foreground truncate">{article.title}</p>
                    <p className="text-xs text-green-600 dark:text-green-400 mt-1">Published</p>
                  </div>
                  <Link
                    to={`/articles/${article.slug}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={`View published article: ${article.title}`}
                  >
                    <Button size="sm" variant="outline">View</Button>
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Withdraw confirmation */}
      <AlertDialog open={!!withdrawConfirm} onOpenChange={(open) => !open && setWithdrawConfirm(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Withdraw submission?</AlertDialogTitle>
            <AlertDialogDescription>
              "{withdrawConfirm?.title}" will be returned to draft. You can resubmit it after making changes.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            onClick={() => withdrawConfirm && withdrawMutation.mutate(withdrawConfirm.id)}
          >
            Withdraw
          </AlertDialogAction>
        </AlertDialogContent>
      </AlertDialog>

      {/* Delete confirmation */}
      <AlertDialog open={!!deleteConfirm} onOpenChange={(open) => !open && setDeleteConfirm(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete draft?</AlertDialogTitle>
            <AlertDialogDescription>
              "{deleteConfirm?.title}" will be permanently deleted. This cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            onClick={() => deleteConfirm && deleteMutation.mutate(deleteConfirm.id)}
          >
            Delete
          </AlertDialogAction>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
