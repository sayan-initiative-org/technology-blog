import { useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { toast } from 'sonner'
import { adminGetHomepageConfig, adminUpdateHomepageConfig } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { Button } from '@/components/ui/button'

const schema = z.object({
  threshold: z.coerce.number().int().min(1, 'Must be at least 1'),
  window_days: z.coerce.number().int().min(1, 'Must be at least 1'),
  max_articles: z.coerce.number().int().min(1).max(6, 'Must be between 1 and 6'),
})

type FormValues = z.infer<typeof schema>

export function AdminSiteSettingsPage() {
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: queryKeys.adminHomepageConfig(),
    queryFn: adminGetHomepageConfig,
  })

  const { register, handleSubmit, reset, formState: { errors, isDirty } } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { threshold: 5, window_days: 60, max_articles: 6 },
  })

  useEffect(() => {
    document.title = 'Site Settings — Admin'
  }, [])

  useEffect(() => {
    if (data) reset(data)
  }, [data, reset])

  const mutation = useMutation({
    mutationFn: adminUpdateHomepageConfig,
    onSuccess: (updated) => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminHomepageConfig() })
      reset(updated)
      toast.success('Settings saved')
    },
    onError: () => {
      toast.error('Failed to save settings')
    },
  })

  const onSubmit = (values: FormValues) => mutation.mutate(values)

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-lg">
      <h1 className="text-xl sm:text-2xl font-bold text-foreground mb-1">Site Settings</h1>
      <p className="text-sm text-muted-foreground mb-8">Homepage — Most Popular section</p>

      {isLoading ? (
        <div className="space-y-6">
          {[1, 2, 3].map((i) => (
            <div key={i} className="space-y-2">
              <div className="h-4 w-32 rounded bg-muted animate-pulse" />
              <div className="h-9 w-full rounded bg-muted animate-pulse" />
            </div>
          ))}
        </div>
      ) : (
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6" noValidate>
          <div className="space-y-2">
            <label htmlFor="threshold" className="text-sm font-medium text-foreground">
              Minimum reactions to appear
            </label>
            <p className="text-xs text-muted-foreground">
              Articles need more than this many reactions (within the window) to show in Most Popular.
            </p>
            <input
              id="threshold"
              type="number"
              min={1}
              {...register('threshold')}
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
            />
            {errors.threshold && (
              <p className="text-xs text-destructive">{errors.threshold.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <label htmlFor="window_days" className="text-sm font-medium text-foreground">
              Reaction window (days)
            </label>
            <p className="text-xs text-muted-foreground">
              Only reactions within this many days are counted.
            </p>
            <input
              id="window_days"
              type="number"
              min={1}
              {...register('window_days')}
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
            />
            {errors.window_days && (
              <p className="text-xs text-destructive">{errors.window_days.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <label htmlFor="max_articles" className="text-sm font-medium text-foreground">
              Max articles shown (1–6)
            </label>
            <p className="text-xs text-muted-foreground">
              Maximum number of articles displayed in the Most Popular section.
            </p>
            <input
              id="max_articles"
              type="number"
              min={1}
              max={6}
              {...register('max_articles')}
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
            />
            {errors.max_articles && (
              <p className="text-xs text-destructive">{errors.max_articles.message}</p>
            )}
          </div>

          <Button type="submit" disabled={!isDirty || mutation.isPending}>
            {mutation.isPending ? 'Saving…' : 'Save settings'}
          </Button>
        </form>
      )}
    </div>
  )
}
