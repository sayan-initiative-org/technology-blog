import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Pencil, FilePlus, Trash2, RotateCcw, Flame } from 'lucide-react'
import { adminListArticles, adminCreateArticle, adminDeleteArticle, adminRestoreArticle, adminHardDeleteArticle } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { formatRelativeTime, formatQuarterLabel, cn } from '@/lib/utils'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'

type StatusFilter = 'all' | 'draft' | 'published' | 'deleted'

export function AdminArticlesPage() {
  const [filter, setFilter] = useState<StatusFilter>('all')
  const [deleteConfirm, setDeleteConfirm] = useState<{ articleId: string; title: string } | null>(null)
  const [restoreConfirm, setRestoreConfirm] = useState<{ articleId: string; title: string } | null>(null)
  const [hardDeleteConfirm, setHardDeleteConfirm] = useState<{ articleId: string; title: string } | null>(null)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  useEffect(() => {
    document.title = 'Articles — Admin'
  }, [])

  const createMutation = useMutation({
    mutationFn: adminCreateArticle,
    onSuccess: (article) => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminArticlesAll() })
      void navigate(`/admin/articles/${article.id}/edit`)
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (articleId: string) => adminDeleteArticle(articleId),
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminArticlesAll() })
      setDeleteConfirm(null)
    },
  })

  const restoreMutation = useMutation({
    mutationFn: (articleId: string) => adminRestoreArticle(articleId),
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminArticlesAll() })
      setRestoreConfirm(null)
    },
  })

  const hardDeleteMutation = useMutation({
    mutationFn: (articleId: string) => adminHardDeleteArticle(articleId),
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminArticlesAll() })
      setHardDeleteConfirm(null)
    },
  })

  const { data, isLoading, error } = useQuery({
    queryKey: queryKeys.adminArticles(filter),
    queryFn: () => {
      if (filter === 'deleted') {
        return adminListArticles('deleted' as any)
      }
      return adminListArticles(filter === 'all' ? undefined : filter)
    },
  })

  const articles = data ?? []

  const tabClass = (value: StatusFilter) =>
    cn(
      'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
      filter === value
        ? 'bg-accent text-accent-foreground'
        : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
    )

  return (
    <main className="p-4 sm:p-6 lg:p-8">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <h1 className="text-xl sm:text-2xl font-bold text-foreground">Articles</h1>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={createMutation.isPending}
            onClick={() => createMutation.mutate()}
            className="inline-flex items-center gap-1.5 rounded-md border border-border px-4 py-2 text-sm font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
          >
            <FilePlus className="h-4 w-4" aria-hidden="true" />
            New Article
          </button>
          <Link
            to="/admin/upload"
            className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            Upload new
          </Link>
        </div>
      </div>

      <div role="tablist" aria-label="Filter by status" className="flex items-center gap-1 mb-6 border-b pb-3 overflow-x-auto">
        <button type="button" role="tab" aria-selected={filter === 'all'} className={tabClass('all')} onClick={() => setFilter('all')}>
          All
        </button>
        <button type="button" role="tab" aria-selected={filter === 'draft'} className={tabClass('draft')} onClick={() => setFilter('draft')}>
          Drafts
        </button>
        <button type="button" role="tab" aria-selected={filter === 'published'} className={tabClass('published')} onClick={() => setFilter('published')}>
          Published
        </button>
        <button type="button" role="tab" aria-selected={filter === 'deleted'} className={tabClass('deleted')} onClick={() => setFilter('deleted')}>
          Deleted
        </button>
      </div>

      {isLoading ? (
        <div className="space-y-3" aria-busy="true" aria-label="Loading articles">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-20 animate-pulse rounded-lg bg-muted" />
          ))}
        </div>
      ) : error ? (
        <p role="alert" className="text-destructive">Failed to load articles.</p>
      ) : articles.length === 0 ? (
        <p className="text-muted-foreground">No articles yet. Upload a document to get started.</p>
      ) : (
        <ul className="divide-y rounded-lg border bg-card">
          {articles.map((article) => (
            <li key={article.id} className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <h2 className="text-base font-semibold text-card-foreground truncate">
                    {article.title || 'Untitled'}
                  </h2>
                </div>
                <div className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
                  {article.quarter && (
                    <span>{formatQuarterLabel(article.quarter.year, article.quarter.quarter_number)}</span>
                  )}
                  {article.deleted_at ? (
                    <span>Deleted {formatRelativeTime(article.deleted_at)}</span>
                  ) : article.published_at ? (
                    <span>Published {formatRelativeTime(article.published_at)}</span>
                  ) : (
                    <span>Draft</span>
                  )}
                  <span>{article.reading_time_minutes} min read</span>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2 shrink-0">
                {article.deleted_at ? (
                  <>
                    <button
                      type="button"
                      disabled={restoreMutation.isPending}
                      onClick={() => setRestoreConfirm({ articleId: article.id, title: article.title || 'Untitled' })}
                      className="inline-flex items-center gap-1.5 rounded-md border border-border px-3 py-1.5 text-sm font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
                      aria-label={`Restore ${article.title || 'untitled article'}`}
                    >
                      <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                      Restore
                    </button>
                    <button
                      type="button"
                      disabled={hardDeleteMutation.isPending}
                      onClick={() => setHardDeleteConfirm({ articleId: article.id, title: article.title || 'Untitled' })}
                      className="inline-flex items-center gap-1.5 rounded-md border border-destructive/30 bg-destructive/10 px-3 py-1.5 text-sm font-medium text-destructive hover:bg-destructive/20 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
                      aria-label={`Permanently delete ${article.title || 'untitled article'}`}
                    >
                      <Flame className="h-3.5 w-3.5" aria-hidden="true" />
                      Delete forever
                    </button>
                  </>
                ) : (
                  <>
                    <Link
                      to={`/admin/articles/${article.id}/edit`}
                      className="inline-flex items-center gap-1.5 rounded-md border border-border px-3 py-1.5 text-sm font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                      aria-label={`Edit ${article.title || 'untitled article'}`}
                    >
                      <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                      Edit
                    </Link>
                    <button
                      type="button"
                      disabled={deleteMutation.isPending}
                      onClick={() => setDeleteConfirm({ articleId: article.id, title: article.title || 'Untitled' })}
                      className="inline-flex items-center gap-1.5 rounded-md border border-destructive/30 px-3 py-1.5 text-sm font-medium text-destructive hover:bg-destructive/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
                      aria-label={`Delete ${article.title || 'untitled article'}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      Delete
                    </button>
                  </>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}

      <AlertDialog open={!!deleteConfirm} onOpenChange={(open) => !open && setDeleteConfirm(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete article?</AlertDialogTitle>
            <AlertDialogDescription>
              This will soft-delete "{deleteConfirm?.title}". You can restore it later from the Deleted tab.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <div className="flex gap-3 justify-end">
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              disabled={deleteMutation.isPending}
              onClick={() => {
                if (deleteConfirm) {
                  deleteMutation.mutate(deleteConfirm.articleId)
                }
              }}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              Delete
            </AlertDialogAction>
          </div>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog open={!!restoreConfirm} onOpenChange={(open) => !open && setRestoreConfirm(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Restore article?</AlertDialogTitle>
            <AlertDialogDescription>
              This will restore "{restoreConfirm?.title}" and it will appear in your articles list.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <div className="flex gap-3 justify-end">
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              disabled={restoreMutation.isPending}
              onClick={() => {
                if (restoreConfirm) {
                  restoreMutation.mutate(restoreConfirm.articleId)
                }
              }}
            >
              Restore
            </AlertDialogAction>
          </div>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog open={!!hardDeleteConfirm} onOpenChange={(open) => !open && setHardDeleteConfirm(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Permanently delete article?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently delete "{hardDeleteConfirm?.title}". This action cannot be undone — the article and all of its comments and reactions will be removed from the database.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <div className="flex gap-3 justify-end">
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              disabled={hardDeleteMutation.isPending}
              onClick={() => {
                if (hardDeleteConfirm) {
                  hardDeleteMutation.mutate(hardDeleteConfirm.articleId)
                }
              }}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              Delete forever
            </AlertDialogAction>
          </div>
        </AlertDialogContent>
      </AlertDialog>
    </main>
  )
}
