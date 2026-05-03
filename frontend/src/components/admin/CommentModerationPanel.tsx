import { useQuery } from '@tanstack/react-query'
import { adminGetComments } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { CommentModerationItem } from '@/components/admin/CommentModerationItem'
import type { Comment } from '@/types/api'

export function CommentModerationPanel() {
  const { data, isLoading, error } = useQuery({
    queryKey: queryKeys.adminComments(),
    queryFn: () => adminGetComments(),
  })

  if (isLoading) {
    return (
      <div className="space-y-3" aria-busy="true" aria-label="Loading comments">
        {[1, 2, 3].map((n) => (
          <div key={n} className="h-28 animate-pulse rounded-lg bg-muted" />
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <p role="alert" className="text-sm text-destructive">
        Failed to load comments. Please refresh the page.
      </p>
    )
  }

  const comments = data ?? []

  const pending = comments
    .filter((c: Comment) => c.status === 'pending')
    .sort((a: Comment, b: Comment) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime())

  const approved = comments
    .filter((c: Comment) => c.status === 'approved')
    .sort((a: Comment, b: Comment) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())

  const sorted = [...pending, ...approved]

  if (sorted.length === 0) {
    return <p className="text-sm text-muted-foreground">No comments to moderate.</p>
  }

  return (
    <div className="space-y-4">
      {pending.length > 0 && (
        <p className="text-sm font-medium text-muted-foreground">
          {pending.length} comment{pending.length !== 1 ? 's' : ''} awaiting approval
        </p>
      )}
      {sorted.map((comment: Comment) => (
        <CommentModerationItem key={comment.id} comment={comment} />
      ))}
    </div>
  )
}
