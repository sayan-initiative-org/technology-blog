import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getComments, postComment } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import type { CommentSubmission } from '@/types/api'

export function useComments(articleId: string) {
  return useQuery({
    queryKey: queryKeys.comments(articleId),
    queryFn: () => getComments(articleId),
    enabled: articleId !== '',
  })
}

export function useSubmitComment(articleId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: CommentSubmission) => postComment(articleId, body),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.comments(articleId) })
    },
  })
}
