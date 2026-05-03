import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getReactions, postReaction } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { useSessionToken } from '@/hooks/useSessionToken'
import type { ReactionCounts, ReactionType } from '@/types/api'

export function useReactions(articleId: string) {
  const sessionToken = useSessionToken()
  return useQuery({
    queryKey: queryKeys.reactions(articleId),
    queryFn: () => getReactions(articleId, sessionToken),
    enabled: articleId !== '',
  })
}

export function useToggleReaction(articleId: string) {
  const sessionToken = useSessionToken()
  const queryClient = useQueryClient()
  const key = queryKeys.reactions(articleId)

  return useMutation({
    mutationFn: (reactionType: ReactionType | null) =>
      postReaction(articleId, sessionToken, reactionType),

    onMutate: async (reactionType) => {
      await queryClient.cancelQueries({ queryKey: key })
      const previous = queryClient.getQueryData<ReactionCounts>(key)

      if (previous) {
        const currentReaction = previous.user_reaction
        const isToggleOff = currentReaction === reactionType

        const updated: ReactionCounts = {
          ...previous,
          user_reaction: isToggleOff ? null : reactionType,
        }

        if (currentReaction !== null) {
          updated[currentReaction] = Math.max(0, previous[currentReaction] - 1)
        }
        if (!isToggleOff && reactionType !== null) {
          updated[reactionType] = previous[reactionType] + 1
        }

        queryClient.setQueryData<ReactionCounts>(key, updated)
      }

      return { previous }
    },

    onError: (_err, _vars, context) => {
      if (context?.previous) {
        queryClient.setQueryData<ReactionCounts>(key, context.previous)
      }
    },

    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: key })
    },
  })
}
