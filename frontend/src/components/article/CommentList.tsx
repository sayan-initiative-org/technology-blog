import { formatRelativeTime } from '@/lib/utils'
import type { Comment } from '@/types/api'

interface CommentItemProps {
  comment: Comment
  isReply?: boolean
}

function CommentItem({ comment, isReply = false }: CommentItemProps) {
  const isDeleted = comment.status === 'deleted'

  return (
    <div className={isReply ? 'ml-4 sm:ml-8 mt-3' : ''}>
      <article
        aria-label={isDeleted ? 'Removed comment' : `Comment by ${comment.author_name}`}
        className="rounded-md border bg-card p-4"
      >
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1 mb-2">
          <span className="text-sm font-medium text-card-foreground">
            {isDeleted ? '[comment removed]' : comment.author_name}
          </span>
          {comment.is_author && !isDeleted && (
            <span className="rounded-full bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary">
              Sayan (Author)
            </span>
          )}
          <time
            dateTime={comment.created_at}
            className="ml-auto text-xs text-muted-foreground"
          >
            {formatRelativeTime(comment.created_at)}
          </time>
        </div>
        {!isDeleted && (
          <p className="text-sm text-card-foreground whitespace-pre-wrap break-words">{comment.body}</p>
        )}
      </article>

      {comment.replies.map((reply) => (
        <CommentItem key={reply.id} comment={reply} isReply />
      ))}
    </div>
  )
}

interface CommentListProps {
  comments: Comment[]
}

export function CommentList({ comments }: CommentListProps) {
  const approved = comments
    .filter((c) => c.status === 'approved' || c.status === 'deleted')
    .sort((a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime())

  if (approved.length === 0) {
    return (
      <p className="text-sm text-muted-foreground py-4">
        No comments yet. Be the first to leave a comment!
      </p>
    )
  }

  return (
    <section aria-label="Comments" className="space-y-4">
      {approved.map((comment) => (
        <CommentItem key={comment.id} comment={comment} />
      ))}
    </section>
  )
}
