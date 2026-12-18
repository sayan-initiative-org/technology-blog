import { useComments } from '@/hooks/useComments'
import { CommentList } from '@/components/article/CommentList'
import { CommentForm } from '@/components/article/CommentForm'

interface CommentSectionProps {
  articleId: string
}

export function CommentSection({ articleId }: CommentSectionProps) {
  const { data, isLoading } = useComments(articleId)

  return (
    <section aria-labelledby="comments-heading" className="mt-10 sm:mt-12 border-t pt-8 sm:pt-10">
      <h2 id="comments-heading" className="text-xl sm:text-2xl font-bold text-foreground mb-6">
        Comments {data && <span className="text-muted-foreground text-base font-normal">({data.length})</span>}
      </h2>

      {isLoading ? (
        <div className="space-y-3" aria-busy="true" aria-label="Loading comments">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-20 animate-pulse rounded-md bg-muted" />
          ))}
        </div>
      ) : (
        <CommentList comments={data ?? []} />
      )}

      <CommentForm articleId={articleId} />
    </section>
  )
}
