import { useState, useRef, useEffect } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { formatRelativeTime, cn } from '@/lib/utils'
import {
  adminApproveComment,
  adminHideComment,
  adminDeleteComment,
  adminReplyToComment,
} from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import type { Comment } from '@/types/api'

interface ConfirmDialogProps {
  open: boolean
  onConfirm: () => void
  onCancel: () => void
  commentAuthor: string
}

function ConfirmDialog({ open, onConfirm, onCancel, commentAuthor }: ConfirmDialogProps) {
  const confirmRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (open) {
      requestAnimationFrame(() => confirmRef.current?.focus())
    }
  }, [open])

  if (!open) return null

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-foreground/20 backdrop-blur-sm"
      onKeyDown={(e) => e.key === 'Escape' && onCancel()}
    >
      <div className="rounded-lg border bg-card shadow-lg p-6 max-w-sm w-full mx-4">
        <h2 id="delete-dialog-title" className="text-base font-semibold text-card-foreground mb-2">
          Delete Comment
        </h2>
        <p className="text-sm text-muted-foreground mb-6">
          Permanently delete the comment by <strong>{commentAuthor}</strong>? This action cannot be undone.
        </p>
        <div className="flex justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-md border border-border px-4 py-2 text-sm text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            Cancel
          </button>
          <button
            ref={confirmRef}
            type="button"
            onClick={onConfirm}
            className="rounded-md bg-destructive px-4 py-2 text-sm font-medium text-destructive-foreground hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            Delete
          </button>
        </div>
      </div>
    </div>
  )
}

const STATUS_BADGE: Record<Comment['status'], string> = {
  pending: 'bg-yellow-100 text-yellow-800 border-yellow-200',
  approved: 'bg-green-100 text-green-800 border-green-200',
  hidden: 'bg-muted text-muted-foreground border-border',
  deleted: 'bg-muted text-muted-foreground border-border',
}

interface CommentModerationItemProps {
  comment: Comment
  articleTitle?: string
}

export function CommentModerationItem({ comment, articleTitle }: CommentModerationItemProps) {
  const queryClient = useQueryClient()
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [replyText, setReplyText] = useState('')
  const [showReplyBox, setShowReplyBox] = useState(false)

  function invalidate() {
    void queryClient.invalidateQueries({ queryKey: queryKeys.adminComments() })
    void queryClient.invalidateQueries({ queryKey: queryKeys.pendingCount() })
  }

  const approve = useMutation({ mutationFn: () => adminApproveComment(comment.id), onSuccess: invalidate })
  const hide = useMutation({ mutationFn: () => adminHideComment(comment.id), onSuccess: invalidate })
  const del = useMutation({ mutationFn: () => adminDeleteComment(comment.id), onSuccess: invalidate })
  const reply = useMutation({
    mutationFn: () => adminReplyToComment(comment.id, replyText),
    onSuccess: () => { invalidate(); setReplyText(''); setShowReplyBox(false) },
  })

  const isLoading = approve.isPending || hide.isPending || del.isPending || reply.isPending

  return (
    <>
      <ConfirmDialog
        open={showDeleteDialog}
        onConfirm={() => { setShowDeleteDialog(false); del.mutate() }}
        onCancel={() => setShowDeleteDialog(false)}
        commentAuthor={comment.author_name}
      />

      <article
        aria-label={`Comment by ${comment.author_name}`}
        className="rounded-lg border bg-card p-4 space-y-3"
      >
        <div className="flex flex-wrap items-start gap-2">
          <div className="flex-1 min-w-0">
            {articleTitle && (
              <p className="text-xs text-muted-foreground mb-0.5 truncate">
                Article: {articleTitle}
              </p>
            )}
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-sm font-medium text-card-foreground">{comment.author_name}</span>
              <time dateTime={comment.created_at} className="text-xs text-muted-foreground">
                {formatRelativeTime(comment.created_at)}
              </time>
              <span className={cn(
                'rounded-full border px-2 py-0.5 text-xs font-medium',
                STATUS_BADGE[comment.status],
              )}>
                {comment.status}
              </span>
            </div>
          </div>
        </div>

        <p className="text-sm text-card-foreground whitespace-pre-wrap">{comment.body}</p>

        <div className="flex flex-wrap gap-2">
          {(comment.status === 'pending' || comment.status === 'hidden') && (
            <button
              type="button"
              disabled={isLoading}
              onClick={() => approve.mutate()}
              aria-label={`Approve comment by ${comment.author_name}`}
              className="rounded-md border border-border px-3 py-1.5 text-xs font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
            >
              Approve
            </button>
          )}
          {comment.status === 'approved' && (
            <>
              <button
                type="button"
                disabled={isLoading}
                onClick={() => hide.mutate()}
                aria-label={`Hide comment by ${comment.author_name}`}
                className="rounded-md border border-border px-3 py-1.5 text-xs font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
              >
                Hide
              </button>
              <button
                type="button"
                disabled={isLoading}
                onClick={() => setShowReplyBox((p) => !p)}
                aria-label={`Reply to comment by ${comment.author_name}`}
                className="rounded-md border border-border px-3 py-1.5 text-xs font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
              >
                Reply
              </button>
            </>
          )}
          {comment.status !== 'deleted' && (
            <button
              type="button"
              disabled={isLoading}
              onClick={() => setShowDeleteDialog(true)}
              aria-label={`Delete comment by ${comment.author_name}`}
              className="rounded-md border border-destructive/50 px-3 py-1.5 text-xs font-medium text-destructive hover:bg-destructive/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
            >
              Delete
            </button>
          )}
        </div>

        {showReplyBox && (
          <div className="space-y-2">
            <textarea
              rows={3}
              value={replyText}
              onChange={(e) => setReplyText(e.target.value)}
              placeholder="Write your reply as the author..."
              aria-label="Reply text"
              className="w-full rounded-md border border-input px-3 py-2 text-sm bg-background text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring resize-y"
            />
            <div className="flex gap-2">
              <button
                type="button"
                disabled={isLoading || replyText.trim().length === 0}
                onClick={() => reply.mutate()}
                className="rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
              >
                {reply.isPending ? 'Sending...' : 'Send Reply'}
              </button>
              <button
                type="button"
                onClick={() => { setShowReplyBox(false); setReplyText('') }}
                className="rounded-md border border-border px-3 py-1.5 text-xs text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </article>
    </>
  )
}
