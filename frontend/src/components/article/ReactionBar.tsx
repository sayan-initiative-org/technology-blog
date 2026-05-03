import { useState } from 'react'
import { cn } from '@/lib/utils'
import { useReactions, useToggleReaction } from '@/hooks/useReaction'
import { ApiError } from '@/lib/api'
import type { ReactionType } from '@/types/api'

interface ReactionButtonProps {
  emoji: string
  label: string
  count: number
  active: boolean
  disabled: boolean
  onClick: () => void
}

function ReactionButton({ emoji, label, count, active, disabled, onClick }: ReactionButtonProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      aria-label={label}
      aria-pressed={active}
      className={cn(
        'flex items-center gap-1.5 rounded-full border px-4 py-1.5 text-sm font-medium transition-all',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
        active
          ? 'border-primary bg-primary/10 text-primary scale-105'
          : 'border-border bg-background text-muted-foreground hover:border-primary/50 hover:text-foreground',
        disabled && 'opacity-50 cursor-not-allowed',
      )}
    >
      <span aria-hidden="true">{emoji}</span>
      <span>{count}</span>
    </button>
  )
}

interface ReactionBarProps {
  articleId: string
}

const REACTIONS: { type: ReactionType; emoji: string; labelActive: string; labelInactive: string }[] = [
  { type: 'like', emoji: '👍', labelActive: 'Unlike this article', labelInactive: 'Like this article' },
  { type: 'clap', emoji: '👏', labelActive: 'Remove clap from this article', labelInactive: 'Clap for this article' },
  { type: 'celebrate', emoji: '🎉', labelActive: 'Remove celebration from this article', labelInactive: 'Celebrate this article' },
]

export function ReactionBar({ articleId }: ReactionBarProps) {
  const { data: counts, isLoading } = useReactions(articleId)
  const { mutate: toggleReaction, isPending, error } = useToggleReaction(articleId)
  const [mutationError, setMutationError] = useState<string | null>(null)

  function handleReaction(type: ReactionType) {
    setMutationError(null)
    const next = counts?.user_reaction === type ? null : type
    toggleReaction(next, {
      onError: () => {
        setMutationError('Reaction could not be saved, please try again.')
      },
    })
  }

  if (isLoading || !counts) {
    return (
      <div className="flex gap-3 mt-8" aria-busy="true" aria-label="Loading reactions">
        {REACTIONS.map((r) => (
          <div key={r.type} className="h-9 w-20 animate-pulse rounded-full bg-muted" />
        ))}
      </div>
    )
  }

  const apiError = error instanceof ApiError ? error : null

  return (
    <div className="mt-8">
      <div className="flex flex-wrap gap-3" role="group" aria-label="Article reactions">
        {REACTIONS.map((r) => (
          <ReactionButton
            key={r.type}
            emoji={r.emoji}
            label={counts.user_reaction === r.type ? r.labelActive : r.labelInactive}
            count={counts[r.type]}
            active={counts.user_reaction === r.type}
            disabled={isPending}
            onClick={() => handleReaction(r.type)}
          />
        ))}
      </div>
      {(mutationError ?? (apiError?.message)) && (
        <p role="alert" className="mt-2 text-sm text-destructive">
          {mutationError ?? apiError?.message}
        </p>
      )}
    </div>
  )
}
