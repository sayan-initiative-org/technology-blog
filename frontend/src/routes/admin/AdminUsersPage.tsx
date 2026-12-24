import { useState } from 'react'
import { useQueryClient, useQuery, useMutation } from '@tanstack/react-query'
import { toast } from 'sonner'
import {
  adminListUsers,
  adminUpdateUserRole,
  adminDeleteUser,
  type AdminUser,
  type UserRole,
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
import { cn } from '@/lib/utils'

const ROLES: UserRole[] = ['user', 'contributor', 'admin', 'super_admin']

const rolePillClass: Record<UserRole, string> = {
  super_admin: 'bg-destructive/15 text-destructive',
  admin: 'bg-amber-500/15 text-amber-600 dark:text-amber-400',
  contributor: 'bg-blue-500/15 text-blue-600 dark:text-blue-400',
  user: 'bg-muted text-muted-foreground',
}

function RolePill({ role }: { role: UserRole }) {
  return (
    <span className={cn('inline-block rounded-full px-2 py-0.5 text-xs font-medium', rolePillClass[role])}>
      {role.replace('_', ' ')}
    </span>
  )
}

function SkeletonRow() {
  return (
    <tr>
      <td colSpan={5} className="px-4 py-3">
        <div className="flex gap-4">
          <div className="h-4 w-40 rounded bg-muted animate-pulse" />
          <div className="h-4 w-48 rounded bg-muted animate-pulse" />
          <div className="h-4 w-20 rounded bg-muted animate-pulse ml-auto" />
        </div>
      </td>
    </tr>
  )
}

export function AdminUsersPage() {
  const queryClient = useQueryClient()
  const [deleteTarget, setDeleteTarget] = useState<AdminUser | null>(null)
  const [roleEditing, setRoleEditing] = useState<Record<string, UserRole>>({})

  const { data, isLoading, error } = useQuery({
    queryKey: queryKeys.adminUsers(),
    queryFn: adminListUsers,
  })

  const roleMutation = useMutation({
    mutationFn: ({ userId, role }: { userId: string; role: UserRole }) =>
      adminUpdateUserRole(userId, role),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.adminUsers() })
      setRoleEditing((prev) => {
        const next = { ...prev }
        delete next[updated.id]
        return next
      })
      toast.success(`Role updated to "${updated.role.replace('_', ' ')}"`)
    },
    onError: (err) => {
      toast.error(err instanceof ApiError ? err.message : 'Failed to update role')
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (userId: string) => adminDeleteUser(userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.adminUsers() })
      toast.success('User deleted')
      setDeleteTarget(null)
    },
    onError: (err) => {
      toast.error(err instanceof ApiError ? err.message : 'Failed to delete user')
      setDeleteTarget(null)
    },
  })

  function handleRoleChange(user: AdminUser, role: UserRole) {
    setRoleEditing((prev) => ({ ...prev, [user.id]: role }))
  }

  function handleRoleSave(user: AdminUser) {
    const role = roleEditing[user.id]
    if (role && role !== user.role) {
      roleMutation.mutate({ userId: user.id, role })
    }
  }

  return (
    <div className="p-4 sm:p-6 space-y-4">
      <h1 className="text-xl font-semibold">Users</h1>

      {error && (
        <p role="alert" className="text-destructive text-sm">
          {error instanceof ApiError ? error.message : 'Failed to load users'}
        </p>
      )}

      <div className="rounded-lg border overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b bg-muted/40">
              <th className="px-4 py-3 text-left font-medium text-muted-foreground">Name</th>
              <th className="hidden md:table-cell px-4 py-3 text-left font-medium text-muted-foreground">Email</th>
              <th className="px-4 py-3 text-left font-medium text-muted-foreground">Role</th>
              <th className="hidden md:table-cell px-4 py-3 text-left font-medium text-muted-foreground">Joined</th>
              <th className="px-4 py-3 text-right font-medium text-muted-foreground">Actions</th>
            </tr>
          </thead>
          <tbody>
            {isLoading && [1, 2, 3].map((n) => <SkeletonRow key={n} />)}
            {data?.users.map((user) => {
              const pendingRole = roleEditing[user.id] ?? user.role
              const roleChanged = pendingRole !== user.role
              const isSaving = roleMutation.isPending && roleMutation.variables?.userId === user.id

              return (
                <tr key={user.id} className="border-b last:border-0 hover:bg-muted/20 transition-colors">
                  <td className="px-3 sm:px-4 py-3 font-medium">
                    {user.name}
                    <span className="md:hidden block text-xs font-normal text-muted-foreground break-all">{user.email}</span>
                  </td>
                  <td className="hidden md:table-cell px-4 py-3 text-muted-foreground">{user.email}</td>
                  <td className="px-3 sm:px-4 py-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <select
                        value={pendingRole}
                        onChange={(e) => handleRoleChange(user, e.target.value as UserRole)}
                        aria-label={`Role for ${user.name}`}
                        className="rounded border border-input bg-background px-2 py-1.5 sm:py-1 text-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                      >
                        {ROLES.map((r) => (
                          <option key={r} value={r}>
                            {r.replace('_', ' ')}
                          </option>
                        ))}
                      </select>
                      {roleChanged && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleRoleSave(user)}
                          disabled={isSaving}
                          className="h-6 px-2 text-xs"
                        >
                          {isSaving ? 'Saving…' : 'Save'}
                        </Button>
                      )}
                      {!roleChanged && <RolePill role={user.role} />}
                    </div>
                  </td>
                  <td className="hidden md:table-cell px-4 py-3 text-muted-foreground">
                    {new Date(user.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-3 sm:px-4 py-3 text-right">
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-destructive hover:text-destructive hover:bg-destructive/10 h-8 sm:h-7 px-2 text-xs"
                      onClick={() => setDeleteTarget(user)}
                      aria-label={`Delete ${user.name}`}
                    >
                      Delete
                    </Button>
                  </td>
                </tr>
              )
            })}
            {!isLoading && data?.users.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-muted-foreground">
                  No users found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {data && (
        <p className="text-xs text-muted-foreground">{data.total} user{data.total !== 1 ? 's' : ''} total</p>
      )}

      <AlertDialog open={deleteTarget !== null} onOpenChange={(open) => { if (!open) setDeleteTarget(null) }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete user?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently delete <strong>{deleteTarget?.name}</strong> ({deleteTarget?.email}). This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <div className="flex justify-end gap-2 mt-4">
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={() => deleteTarget && deleteMutation.mutate(deleteTarget.id)}
              disabled={deleteMutation.isPending}
            >
              {deleteMutation.isPending ? 'Deleting…' : 'Delete'}
            </AlertDialogAction>
          </div>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
