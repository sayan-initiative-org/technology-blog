import { useEffect, useState } from 'react'
import { useQueryClient, useQuery, useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'
import { ChevronDown, ChevronRight, ExternalLink } from 'lucide-react'
import {
  adminListApplications,
  adminApproveApplication,
  adminRejectApplication,
  type ContributorApplication,
  ApiError,
} from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import { Button } from '@/components/ui/button'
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

type ConfirmAction = { id: string; name: string; action: 'approve' | 'reject' }

function parseLinks(raw: string): string[] {
  try {
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? (parsed as string[]) : []
  } catch {
    return []
  }
}

function SkeletonRow() {
  return (
    <tr>
      <td colSpan={4} className="px-4 py-3">
        <div className="flex gap-4">
          <div className="h-4 w-40 rounded bg-muted animate-pulse" />
          <div className="h-4 w-48 rounded bg-muted animate-pulse" />
          <div className="h-4 w-24 rounded bg-muted animate-pulse ml-auto" />
        </div>
      </td>
    </tr>
  )
}

function DetailPanel({ app, onApprove, onReject, isPending }: {
  app: ContributorApplication
  onApprove: () => void
  onReject: () => void
  isPending: boolean
}) {
  const links = parseLinks(app.links)
  return (
    <tr>
      <td colSpan={4} className="px-4 sm:px-6 py-4 bg-muted/40 border-b border-border">
        <div aria-live="polite" className="space-y-3 text-sm">
          <div>
            <span className="font-medium text-foreground">Bio</span>
            <p className="mt-1 text-muted-foreground whitespace-pre-wrap">{app.bio}</p>
          </div>
          <div>
            <span className="font-medium text-foreground">Reason for applying</span>
            <p className="mt-1 text-muted-foreground whitespace-pre-wrap">{app.reason}</p>
          </div>
          {links.length > 0 && (
            <div>
              <span className="font-medium text-foreground">Links</span>
              <ul className="mt-1 space-y-1">
                {links.map((link) => (
                  <li key={link}>
                    <a
                      href={link}
                      target="_blank"
                      rel="noopener noreferrer"
                      aria-label={`${link} (opens in new tab)`}
                      className="inline-flex items-center gap-1 text-primary underline underline-offset-2 hover:no-underline break-all"
                    >
                      {link}
                      <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {app.sample_url && (
            <div>
              <span className="font-medium text-foreground">Sample / portfolio</span>
              <p className="mt-1">
                <a
                  href={app.sample_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={`${app.sample_url} (opens in new tab)`}
                  className="inline-flex items-center gap-1 text-primary underline underline-offset-2 hover:no-underline break-all"
                >
                  {app.sample_url}
                  <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                </a>
              </p>
            </div>
          )}
          <div className="flex flex-wrap gap-2 pt-2">
            <Button size="sm" onClick={onApprove} disabled={isPending}>
              Approve
            </Button>
            <Button size="sm" variant="outline" onClick={onReject} disabled={isPending}
              className="text-destructive border-destructive/40 hover:bg-destructive/10"
            >
              Reject
            </Button>
          </div>
        </div>
      </td>
    </tr>
  )
}

export function AdminApplicantsPage() {
  const queryClient = useQueryClient()
  const [expanded, setExpanded] = useState<string | null>(null)
  const [confirm, setConfirm] = useState<ConfirmAction | null>(null)

  useEffect(() => {
    document.title = 'Contributor Applicants — Admin'
  }, [])

  const { data: applications, isLoading, isError, refetch } = useQuery({
    queryKey: queryKeys.adminApplications(),
    queryFn: adminListApplications,
  })

  const approveMutation = useMutation({
    mutationFn: (id: string) => adminApproveApplication(id),
    onMutate: async (id) => {
      await queryClient.cancelQueries({ queryKey: queryKeys.adminApplications() })
      const prev = queryClient.getQueryData<ContributorApplication[]>(queryKeys.adminApplications())
      queryClient.setQueryData<ContributorApplication[]>(queryKeys.adminApplications(), (old) =>
        old?.filter((a) => a.id !== id) ?? []
      )
      setExpanded(null)
      setConfirm(null)
      return { prev }
    },
    onSuccess: (data) => {
      toast.success('Application approved — account created', {
        description: `Temp password: ${data.temp_password}`,
        duration: 15_000,
      })
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminApplications() })
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminApplicationsCount() })
    },
    onError: (err, _id, ctx) => {
      if (ctx?.prev) queryClient.setQueryData(queryKeys.adminApplications(), ctx.prev)
      toast.error('Action failed — please try again', {
        description: err instanceof ApiError ? err.message : undefined,
      })
    },
  })

  const rejectMutation = useMutation({
    mutationFn: (id: string) => adminRejectApplication(id),
    onMutate: async (id) => {
      await queryClient.cancelQueries({ queryKey: queryKeys.adminApplications() })
      const prev = queryClient.getQueryData<ContributorApplication[]>(queryKeys.adminApplications())
      queryClient.setQueryData<ContributorApplication[]>(queryKeys.adminApplications(), (old) =>
        old?.filter((a) => a.id !== id) ?? []
      )
      setExpanded(null)
      setConfirm(null)
      return { prev }
    },
    onSuccess: () => {
      toast.success('Application rejected')
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminApplications() })
      void queryClient.invalidateQueries({ queryKey: queryKeys.adminApplicationsCount() })
    },
    onError: (err, _id, ctx) => {
      if (ctx?.prev) queryClient.setQueryData(queryKeys.adminApplications(), ctx.prev)
      toast.error('Action failed — please try again', {
        description: err instanceof ApiError ? err.message : undefined,
      })
    },
  })

  const isMutating = approveMutation.isPending || rejectMutation.isPending

  function handleConfirm() {
    if (!confirm) return
    if (confirm.action === 'approve') approveMutation.mutate(confirm.id)
    else rejectMutation.mutate(confirm.id)
  }

  return (
    <main className="p-4 sm:p-6 lg:p-8">
      <h1 className="text-xl sm:text-2xl font-bold text-foreground mb-6 sm:mb-8">Contributor Applicants</h1>

      {isError && (
        <div className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-4 text-sm text-destructive flex items-center justify-between gap-3">
          <span>Failed to load applications.</span>
          <Button size="sm" variant="outline" onClick={() => void refetch()}>Retry</Button>
        </div>
      )}

      {!isError && (
        <div className="rounded-lg border border-border overflow-x-auto">
          <table role="table" className="w-full text-sm">
            <thead>
              <tr className="bg-muted/50 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                <th className="pl-3 pr-1 sm:px-4 py-3 w-6" aria-label="Expand" />
                <th className="px-4 py-3">Name</th>
                <th className="hidden sm:table-cell px-4 py-3">Email</th>
                <th className="px-4 py-3">Applied</th>
              </tr>
            </thead>
            <tbody>
              {isLoading && Array.from({ length: 3 }).map((_, i) => <SkeletonRow key={i} />)}

              {!isLoading && applications?.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-12 text-center text-muted-foreground">
                    No pending applications
                  </td>
                </tr>
              )}

              {!isLoading && applications?.map((app) => {
                const isExpanded = expanded === app.id
                return (
                  <>
                    <tr
                      key={app.id}
                      className="border-t border-border hover:bg-muted/30 transition-colors"
                    >
                      <td className="pl-3 pr-1 sm:px-4 py-3">
                        <button
                          aria-expanded={isExpanded}
                          aria-controls={`detail-${app.id}`}
                          onClick={() => setExpanded(isExpanded ? null : app.id)}
                          className="text-muted-foreground hover:text-foreground"
                          aria-label={`${isExpanded ? 'Collapse' : 'Expand'} details for ${app.name}`}
                        >
                          {isExpanded
                            ? <ChevronDown className="h-4 w-4" aria-hidden="true" />
                            : <ChevronRight className="h-4 w-4" aria-hidden="true" />
                          }
                        </button>
                      </td>
                      <td className="px-3 sm:px-4 py-3 font-medium text-foreground">
                        {app.name}
                        <span className="sm:hidden block text-xs font-normal text-muted-foreground break-all">{app.email}</span>
                      </td>
                      <td className="hidden sm:table-cell px-4 py-3 text-muted-foreground">{app.email}</td>
                      <td className="px-3 sm:px-4 py-3 text-muted-foreground whitespace-nowrap">
                        {formatRelativeTime(app.created_at)}
                      </td>
                    </tr>
                    {isExpanded && (
                      <DetailPanel
                        key={`detail-${app.id}`}
                        app={app}
                        isPending={isMutating}
                        onApprove={() => setConfirm({ id: app.id, name: app.name, action: 'approve' })}
                        onReject={() => setConfirm({ id: app.id, name: app.name, action: 'reject' })}
                      />
                    )}
                  </>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      <AlertDialog open={!!confirm} onOpenChange={(open) => !open && setConfirm(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              {confirm?.action === 'approve' ? 'Approve applicant?' : 'Reject application?'}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {confirm?.action === 'approve'
                ? `Approve ${confirm.name} and create their contributor account? A temporary password will be shown once.`
                : `Reject ${confirm?.name}'s application? They may reapply in 60 days.`}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            onClick={handleConfirm}
            className={confirm?.action === 'reject'
              ? 'bg-destructive text-destructive-foreground hover:bg-destructive/90'
              : undefined
            }
          >
            {confirm?.action === 'approve' ? 'Approve' : 'Reject'}
          </AlertDialogAction>
        </AlertDialogContent>
      </AlertDialog>
    </main>
  )
}
