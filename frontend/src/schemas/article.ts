import { z } from 'zod'

export const articleMetadataSchema = z.object({
  title: z.string().min(1, 'Title is required').max(200),
  summary: z.string().min(1, 'Summary is required').max(300),
  tags: z.array(z.string().max(50)).max(5),
  related_ids: z.array(z.string()).max(3),
  quarter_theme_title: z.string().max(200).optional(),
})

export type ArticleMetadataFormValues = z.infer<typeof articleMetadataSchema>
