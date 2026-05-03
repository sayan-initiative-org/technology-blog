import { z } from 'zod'

export const reactionTypeSchema = z.enum(['like', 'clap', 'celebrate'])

export type ReactionTypeValue = z.infer<typeof reactionTypeSchema>
