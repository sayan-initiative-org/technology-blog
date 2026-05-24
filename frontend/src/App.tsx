import { Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'sonner'
import { SiteHeader } from '@/components/layout/SiteHeader'
import { SiteFooter } from '@/components/layout/SiteFooter'
import { HomePage } from '@/routes/HomePage'
import { ArticlePage } from '@/routes/ArticlePage'
import { ArchivePage } from '@/routes/ArchivePage'
import { SearchPage } from '@/routes/SearchPage'
import { NotFoundPage } from '@/routes/NotFoundPage'
import { LoginPage } from '@/routes/LoginPage'
import { SignupPage } from '@/routes/SignupPage'
import { BecomeContributorPage } from '@/routes/BecomeContributorPage'
import { BecomeContributorSuccessPage } from '@/routes/BecomeContributorSuccessPage'
import { AdminLayout } from '@/routes/admin/AdminLayout'
import { AdminUploadPage } from '@/routes/admin/AdminUploadPage'
import { AdminArticlesPage } from '@/routes/admin/AdminArticlesPage'
import { AdminEditorPage } from '@/routes/admin/AdminEditorPage'
import { AdminModerationPage } from '@/routes/admin/AdminModerationPage'
import { AdminApplicantsPage } from '@/routes/admin/AdminApplicantsPage'
import { AdminSubmissionsPage } from '@/routes/admin/AdminSubmissionsPage'
import { AdminUsersPage } from '@/routes/admin/AdminUsersPage'
import { AdminSiteSettingsPage } from '@/routes/admin/AdminSiteSettingsPage'
import { ProfilePage } from '@/routes/ProfilePage'
import { ContributorLayout } from '@/routes/contributor/ContributorLayout'
import { ContributorChangePasswordPage } from '@/routes/contributor/ContributorChangePasswordPage'
import { ContributorDashboardPage } from '@/routes/contributor/ContributorDashboardPage'
import { ContributorEditorPage } from '@/routes/contributor/ContributorEditorPage'
import { ContributorSettingsPage } from '@/routes/contributor/ContributorSettingsPage'
import { ContributorUploadPage } from '@/routes/contributor/ContributorUploadPage'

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
    <>
      <Toaster richColors position="top-right" />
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
        <Route
          path="/settings"
          element={
            <PublicLayout>
              <ProfilePage />
            </PublicLayout>
          }
        />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />
        <Route path="/become-contributor" element={<BecomeContributorPage />} />
        <Route path="/become-contributor/success" element={<BecomeContributorSuccessPage />} />
        <Route path="/admin" element={<AdminLayout />}>
          <Route index element={<Navigate to="/admin/upload" replace />} />
          <Route path="upload" element={<AdminUploadPage />} />
          <Route path="articles" element={<AdminArticlesPage />} />
          <Route path="articles/:id/edit" element={<AdminEditorPage />} />
          <Route path="moderation" element={<AdminModerationPage />} />
          <Route path="applicants" element={<AdminApplicantsPage />} />
          <Route path="submissions" element={<AdminSubmissionsPage />} />
          <Route path="users" element={<AdminUsersPage />} />
          <Route path="settings" element={<AdminSiteSettingsPage />} />
        </Route>
        <Route path="/contributor" element={<ContributorLayout />}>
          <Route index element={<ContributorDashboardPage />} />
          <Route path="change-password" element={<ContributorChangePasswordPage />} />
          <Route path="upload" element={<ContributorUploadPage />} />
          <Route path="articles/new" element={<ContributorEditorPage />} />
          <Route path="articles/:id/edit" element={<ContributorEditorPage />} />
          <Route path="settings" element={<ContributorSettingsPage />} />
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
    </>
  )
}
