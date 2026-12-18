import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { commentSchema, type CommentFormValues } from '@/schemas/comment'
import { useSubmitComment } from '@/hooks/useComments'
import { ApiError } from '@/lib/api'
import { cn } from '@/lib/utils'

interface CommentFormProps {
  articleId: string
}

export function CommentForm({ articleId }: CommentFormProps) {
  const [submitted, setSubmitted] = useState(false)
  const { mutate, isPending, error } = useSubmitComment(articleId)

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<CommentFormValues>({
    resolver: zodResolver(commentSchema),
    defaultValues: { author_name: '', email: '', body: '' },
  })

  const bodyValue = watch('body')
  const remaining = 2000 - (bodyValue?.length ?? 0)

  function onSubmit(values: CommentFormValues) {
    mutate(
      { author_name: values.author_name, email: values.email ?? undefined, body: values.body },
      {
        onSuccess: () => {
          setSubmitted(true)
          reset()
        },
      },
    )
  }

  const apiError = error instanceof ApiError ? error : null
  const isRateLimited = apiError?.status === 429

  return (
    <section aria-labelledby="comment-form-heading" className="mt-6">
      <h3 id="comment-form-heading" className="text-lg font-semibold text-foreground mb-4">
        Leave a Comment
      </h3>

      <div aria-live="polite" aria-atomic="true">
        {submitted && (
          <p className="rounded-md border border-border bg-muted px-4 py-3 text-sm text-foreground mb-4">
            Your comment has been submitted and is awaiting approval.
          </p>
        )}
      </div>

      <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
        <div>
          <label htmlFor="author_name" className="block text-sm font-medium text-foreground mb-1">
            Display Name <span aria-hidden="true" className="text-destructive">*</span>
          </label>
          <input
            id="author_name"
            type="text"
            autoComplete="name"
            aria-required="true"
            aria-describedby={errors.author_name ? 'author_name_error' : undefined}
            className={cn(
              'w-full rounded-md border px-3 py-2 text-base sm:text-sm bg-background text-foreground placeholder:text-muted-foreground',
              'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
              errors.author_name ? 'border-destructive' : 'border-input',
            )}
            {...register('author_name')}
          />
          {errors.author_name && (
            <p id="author_name_error" role="alert" className="mt-1 text-xs text-destructive">
              {errors.author_name.message}
            </p>
          )}
        </div>

        <div>
          <label htmlFor="email" className="block text-sm font-medium text-foreground mb-1">
            Email
          </label>
          <input
            id="email"
            type="email"
            autoComplete="email"
            placeholder="Optional — never shown publicly"
            aria-describedby={errors.email ? 'email_error' : undefined}
            className={cn(
              'w-full rounded-md border px-3 py-2 text-base sm:text-sm bg-background text-foreground placeholder:text-muted-foreground',
              'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
              errors.email ? 'border-destructive' : 'border-input',
            )}
            {...register('email')}
          />
          {errors.email && (
            <p id="email_error" role="alert" className="mt-1 text-xs text-destructive">
              {errors.email.message}
            </p>
          )}
        </div>

        <div>
          <div className="flex items-center justify-between mb-1">
            <label htmlFor="body" className="block text-sm font-medium text-foreground">
              Comment <span aria-hidden="true" className="text-destructive">*</span>
            </label>
            <span
              className={cn('text-xs', remaining < 100 ? 'text-destructive' : 'text-muted-foreground')}
              aria-live="polite"
              aria-label={`${remaining} characters remaining`}
            >
              {remaining} remaining
            </span>
          </div>
          <textarea
            id="body"
            rows={5}
            aria-required="true"
            aria-describedby={errors.body ? 'body_error' : undefined}
            className={cn(
              'w-full rounded-md border px-3 py-2 text-base sm:text-sm bg-background text-foreground placeholder:text-muted-foreground resize-y',
              'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
              errors.body ? 'border-destructive' : 'border-input',
            )}
            {...register('body')}
          />
          {errors.body && (
            <p id="body_error" role="alert" className="mt-1 text-xs text-destructive">
              {errors.body.message}
            </p>
          )}
        </div>

        <p className="text-xs text-muted-foreground rounded-md border border-border bg-muted px-3 py-2">
          Your display name and optional email are collected for comment display and author communication only.
          You may request deletion at any time.
        </p>

        {isRateLimited && (
          <p role="alert" className="text-sm text-destructive">
            You've reached the comment limit for today on this article.
          </p>
        )}
        {!isRateLimited && apiError && (
          <p role="alert" className="text-sm text-destructive">
            {apiError.message}
          </p>
        )}

        <button
          type="submit"
          disabled={isPending}
          className={cn(
            'w-full sm:w-auto rounded-md bg-primary px-4 py-2.5 sm:py-2 text-sm font-medium text-primary-foreground',
            'hover:opacity-90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
            'disabled:opacity-50 disabled:cursor-not-allowed',
          )}
        >
          {isPending ? 'Submitting...' : 'Submit Comment'}
        </button>
      </form>
    </section>
  )
}
