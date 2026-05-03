import { Routes, Route, Navigate } from 'react-router-dom'
import { SiteHeader } from '@/components/layout/SiteHeader'
import { SiteFooter } from '@/components/layout/SiteFooter'
import { HomePage } from '@/routes/HomePage'
import { ArticlePage } from '@/routes/ArticlePage'
import { ArchivePage } from '@/routes/ArchivePage'
import { SearchPage } from '@/routes/SearchPage'
import { NotFoundPage } from '@/routes/NotFoundPage'
import { LoginPage } from '@/routes/LoginPage'
import { SignupPage } from '@/routes/SignupPage'
import { AdminLayout } from '@/routes/admin/AdminLayout'
import { AdminUploadPage } from '@/routes/admin/AdminUploadPage'
import { AdminArticlesPage } from '@/routes/admin/AdminArticlesPage'
import { AdminEditorPage } from '@/routes/admin/AdminEditorPage'
import { AdminModerationPage } from '@/routes/admin/AdminModerationPage'

function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <SiteHeader />
      <div className="flex-1">{children}</div>
      <SiteFooter />
    </div>
  )
}

export function App() {
  return (
    <Routes>
      <Route
        path="/"
        element={
          <PublicLayout>
            <HomePage />
          </PublicLayout>
        }
      />
      <Route
        path="/articles/:slug"
        element={
          <PublicLayout>
            <ArticlePage />
          </PublicLayout>
        }
      />
      <Route
        path="/archive"
        element={
          <PublicLayout>
            <ArchivePage />
          </PublicLayout>
        }
      />
      <Route
        path="/search"
        element={
          <PublicLayout>
            <SearchPage />
          </PublicLayout>
        }
      />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignupPage />} />
      <Route path="/admin" element={<AdminLayout />}>
        <Route index element={<Navigate to="/admin/upload" replace />} />
        <Route path="upload" element={<AdminUploadPage />} />
        <Route path="articles" element={<AdminArticlesPage />} />
        <Route path="articles/:id/edit" element={<AdminEditorPage />} />
        <Route path="moderation" element={<AdminModerationPage />} />
      </Route>
      <Route
        path="*"
        element={
          <PublicLayout>
            <NotFoundPage />
          </PublicLayout>
        }
      />
    </Routes>
  )
}
