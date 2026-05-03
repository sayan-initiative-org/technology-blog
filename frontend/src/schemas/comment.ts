import { z } from 'zod'

export const commentSchema = z.object({
  author_name: z.string().min(1, 'Display name is required').max(100),
  email: z.string().email('Invalid email').optional().or(z.literal('')),
  body: z.string().min(1, 'Comment is required').max(2000, 'Comment must be under 2,000 characters'),
})

export type CommentFormValues = z.infer<typeof commentSchema>
