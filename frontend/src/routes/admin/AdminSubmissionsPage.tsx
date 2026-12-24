import { useEffect, useId, useState } from 'react'
import { useQueryClient, useQuery, useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'
import { ChevronDown, ChevronRight } from 'lucide-react'
import {
  adminListSubmissions,
  adminApproveSubmission,
  adminRequestRevisions,
  type Submission,
  ApiError,
} from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { formatRelativeTime } from '@/lib/utils'

const MAX_NOTES = 2000
const CHAR_COUNT_THRESHOLD = 200

function SkeletonRow() {
  return (
    <tr>
      <td colSpan={4} className="px-4 py-3">
        <div className="flex gap-4">
          <div className="h-4 w-32 rounded bg-muted animate-pulse" />
          <div className="h-4 w-56 rounded bg-muted animate-pulse" />
          <div className="h-4 w-24 rounded bg-muted animate-pulse ml-auto" />
        </div>
      </td>
    </tr>
  )
}

function parseBodyText(bodyJson: string | null): string {
  if (!bodyJson) return ''
  try {
    const doc = JSON.parse(bodyJson) as { content?: unknown[] }
    if (!Array.isArray(doc.content)) return bodyJson
    const lines: string[] = []
    function extract(nodes: unknown[]): void {
      for (const node of nodes) {
        const n = node as { type?: string; text?: string; content?: unknown[] }
        if (n.type === 'text' && typeof n.text === 'string') lines.push(n.text)
        if (Array.isArray(n.content)) extract(n.content)
      }
    }
    extract(doc.content)
    return lines.join('\n')
  } catch {
    return bodyJson
  }
}

function DetailPanel({ sub, onClose }: {
  sub: Submission
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const [approveOpen, setApproveOpen] = useState(false)
  const [revisionMode, setRevisionMode] = useState(false)
  const [notes, setNotes] = useState('')
  const [notesError, setNotesError] = useState<string | null>(null)
  const notesId = useId()
  const notesErrorId = useId()
  const bodyText = parseBodyText(sub.body_json)
  const charsLeft = MAX_NOTES - notes.length
  const showCharCount = charsLeft <= CHAR_COUNT_THRESHOLD

  const approveMutation = useMutation({
    mutationFn: () => adminApproveSubmission(sub.id),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: queryKeys.adminSubmissions() })
      const prev = queryClient.getQueryData<Submission[]>(queryKeys.adminSubmissions())
      queryClient.setQueryData<Submission[]>(queryKeys.adminSubmissions(), (old) =>
        old?.filter((s) => s.id !== sub.id) ?? []
      )
      setApproveOpen(false)
      onClose()
      return { prev }
    },
    onSuccess: () => {
      toast.success('Article approved and published')
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminSubmissions() })
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminSubmissionsCount() })
    },
    onError: (err, _vars, ctx) => {
      if (ctx?.prev) queryClient.setQueryData(queryKeys.adminSubmissions(), ctx.prev)
      toast.error('Action failed — please try again', {
        description: err instanceof ApiError ? err.message : undefined,
      })
    },
  })

  const revisionsMutation = useMutation({
    mutationFn: (n: string) => adminRequestRevisions(sub.id, n),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: queryKeys.adminSubmissions() })
      const prev = queryClient.getQueryData<Submission[]>(queryKeys.adminSubmissions())
      queryClient.setQueryData<Submission[]>(queryKeys.adminSubmissions(), (old) =>
        old?.filter((s) => s.id !== sub.id) ?? []
      )
      onClose()
      return { prev }
    },
    onSuccess: () => {
      toast.success('Revision request sent')
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminSubmissions() })
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminSubmissionsCount() })
    },
    onError: (err, _vars, ctx) => {
      if (ctx?.prev) queryClient.setQueryData(queryKeys.adminSubmissions(), ctx.prev)
      setRevisionMode(true)
      toast.error('Action failed — please try again', {
        description: err instanceof ApiError ? err.message : undefined,
      })
    },
  })

  const isPending = approveMutation.isPending || revisionsMutation.isPending

  function handleRevisionSubmit() {
    const trimmed = notes.trim()
    if (!trimmed) {
      setNotesError('Feedback notes are required')
      return
    }
    setNotesError(null)
    revisionsMutation.mutate(trimmed)
  }

  return (
    <tr>
      <td colSpan={4} className="px-4 sm:px-6 py-4 bg-muted/40 border-b border-border">
        <div aria-live="polite" className="space-y-4 text-sm">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1">
              Contributor
            </p>
            <p className="text-foreground">{sub.author_name ?? sub.author_id ?? '—'}</p>
          </div>

          <div>
            <p
              id={`body-label-${sub.id}`}
              className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-1"
            >
              Article body (read-only)
            </p>
            <div
              role="region"
              aria-label="Article body"
              aria-readonly="true"
              className="max-h-72 overflow-y-auto rounded-md border border-border bg-background px-3 sm:px-4 py-3 break-words text-muted-foreground whitespace-pre-wrap text-xs leading-relaxed"
            >
              {bodyText || <span className="italic">No content yet</span>}
            </div>
          </div>

          {!revisionMode && (
            <div className="flex flex-wrap gap-2 pt-1">
              <Button size="sm" onClick={() => setApproveOpen(true)} disabled={isPending}>
                Approve
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => setRevisionMode(true)}
                disabled={isPending}
              >
                Request revisions
              </Button>
            </div>
          )}

          {revisionMode && (
            <div className="space-y-2 pt-1">
              <label htmlFor={notesId} className="block text-sm font-medium text-foreground">
                Feedback notes
                <span className="text-destructive ml-1" aria-hidden="true">*</span>
              </label>
              <Textarea
                id={notesId}
                aria-required="true"
                aria-describedby={notesError ? notesErrorId : undefined}
                value={notes}
                maxLength={MAX_NOTES}
                rows={4}
                placeholder="Describe what needs to be revised…"
                className="resize-none"
                onChange={(e) => {
                  setNotes(e.target.value)
                  if (notesError) setNotesError(null)
                }}
              />
              {showCharCount && (
                <p className="text-xs text-muted-foreground text-right">
                  {charsLeft} characters remaining
                </p>
              )}
              {notesError && (
                <p id={notesErrorId} role="alert" className="text-xs text-destructive">
                  {notesError}
                </p>
              )}
              <div className="flex flex-wrap gap-2">
                <Button size="sm" onClick={handleRevisionSubmit} disabled={isPending}>
                  {revisionsMutation.isPending ? 'Sending…' : 'Send feedback'}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => { setRevisionMode(false); setNotes(''); setNotesError(null) }}
                  disabled={isPending}
                >
                  Cancel
                </Button>
              </div>
            </div>
          )}
        </div>

        <AlertDialog open={approveOpen} onOpenChange={setApproveOpen}>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Approve and publish?</AlertDialogTitle>
              <AlertDialogDescription>
                "{sub.title}" will be published immediately. This cannot be undone.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={() => approveMutation.mutate()}>
              Approve &amp; publish
            </AlertDialogAction>
          </AlertDialogContent>
        </AlertDialog>
      </td>
    </tr>
  )
}

export function AdminSubmissionsPage() {
  const [expanded, setExpanded] = useState<string | null>(null)

  useEffect(() => {
    document.title = 'Submission Review — Admin'
  }, [])

  const { data: submissions, isLoading, isError, refetch } = useQuery({
    queryKey: queryKeys.adminSubmissions(),
    queryFn: adminListSubmissions,
  })

  return (
    <main className="p-4 sm:p-6 lg:p-8">
      <h1 className="text-xl sm:text-2xl font-bold text-foreground mb-6 sm:mb-8">Submission Review Queue</h1>

      {isError && (
        <div className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-4 text-sm text-destructive flex items-center justify-between gap-3">
          <span>Failed to load submissions.</span>
          <Button size="sm" variant="outline" onClick={() => void refetch()}>Retry</Button>
        </div>
      )}

      {!isError && (
        <div className="rounded-lg border border-border overflow-x-auto">
          <table role="table" className="w-full text-sm">
            <thead>
              <tr className="bg-muted/50 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                <th className="pl-3 pr-1 sm:px-4 py-3 w-6" aria-label="Expand" />
                <th className="hidden sm:table-cell px-4 py-3">Contributor</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Submitted</th>
              </tr>
            </thead>
            <tbody>
              {isLoading && Array.from({ length: 3 }).map((_, i) => <SkeletonRow key={i} />)}

              {!isLoading && submissions?.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-12 text-center text-muted-foreground">
                    No articles awaiting review
                  </td>
                </tr>
              )}

              {!isLoading && submissions?.map((sub) => {
                const isExpanded = expanded === sub.id
                return (
                  <>
                    <tr
                      key={sub.id}
                      className="border-t border-border hover:bg-muted/30 transition-colors"
                    >
                      <td className="pl-3 pr-1 sm:px-4 py-3">
                        <button
                          aria-expanded={isExpanded}
                          aria-controls={`submission-detail-${sub.id}`}
                          onClick={() => setExpanded(isExpanded ? null : sub.id)}
                          aria-label={`${isExpanded ? 'Collapse' : 'Expand'} details for ${sub.title}`}
                          className="text-muted-foreground hover:text-foreground"
                        >
                          {isExpanded
                            ? <ChevronDown className="h-4 w-4" aria-hidden="true" />
                            : <ChevronRight className="h-4 w-4" aria-hidden="true" />
                          }
                        </button>
                      </td>
                      <td className="hidden sm:table-cell px-4 py-3 text-muted-foreground">
                        {sub.author_name ?? sub.author_id ?? '—'}
                      </td>
                      <td className="px-3 sm:px-4 py-3 font-medium text-foreground break-words sm:max-w-xs sm:truncate">
                        {sub.title}
                        <span className="sm:hidden block text-xs font-normal text-muted-foreground">
                          {sub.author_name ?? sub.author_id ?? '—'}
                        </span>
                      </td>
                      <td className="px-3 sm:px-4 py-3 text-muted-foreground whitespace-nowrap">
                        {formatRelativeTime(sub.updated_at)}
                      </td>
                    </tr>
                    {isExpanded && (
                      <DetailPanel
                        key={`detail-${sub.id}`}
                        sub={sub}
                        onClose={() => setExpanded(null)}
                      />
                    )}
                  </>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </main>
  )
}
