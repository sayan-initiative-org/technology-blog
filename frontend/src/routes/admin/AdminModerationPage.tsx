import { useEffect } from 'react'
import { CommentModerationPanel } from '@/components/admin/CommentModerationPanel'

export function AdminModerationPage() {
  useEffect(() => {
    document.title = 'Comment Moderation — Admin'
  }, [])

  return (
    <main className="p-4 sm:p-6 lg:p-8">
      <h1 className="text-xl sm:text-2xl font-bold text-foreground mb-6 sm:mb-8">Comment Moderation</h1>
      <CommentModerationPanel />
    </main>
  )
}
