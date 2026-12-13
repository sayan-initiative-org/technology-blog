import type {
  HomePageData,
  Article,
  ArticleCard,
  SearchResult,
  ArchiveData,
  ReactionCounts,
  ReactionType,
  CommentSubmission,
  ArticleUpdate,
  Comment,
} from '@/types/api'

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:9010/api'

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

function getAdminToken(): string {
  return localStorage.getItem('admin_token') ?? ''
}

export interface AuthUser {
  id: string
  email: string
  name: string
  role: 'admin' | 'user' | 'super_admin' | 'contributor'
}

export interface AuthResponse {
  token: string
  user: AuthUser
  must_change_password?: boolean
}

// ── Contributor types ─────────────────────────────────────────────────────────

export interface ContributorApplication {
  id: string
  name: string
  email: string
  bio: string
  reason: string
  links: string // JSON array string
  sample_url: string | null
  status: 'pending' | 'approved' | 'rejected'
  approved_at: string | null
  rejected_at: string | null
  created_at: string
}

export interface ContributorArticle {
  id: string
  slug: string
  title: string
  summary: string | null
  body_json: string | null
  status: 'draft' | 'submitted' | 'revisions_requested' | 'published'
  tags: string
  revision_notes: string | null
  author_id: string | null
  created_at: string
  updated_at: string
}

export interface Submission {
  id: string
  slug: string
  title: string
  summary: string | null
  body_json: string | null
  status: string
  author_id: string | null
  author_name: string | null
  revision_notes: string | null
  created_at: string
  updated_at: string
}

export async function login(email: string, password: string): Promise<AuthResponse> {
  return request<AuthResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export async function signup(name: string, email: string, password: string): Promise<AuthResponse> {
  return request<AuthResponse>('/auth/signup', {
    method: 'POST',
    body: JSON.stringify({ name, email, password }),
  })
}

export async function getCurrentUser(token: string): Promise<AuthUser> {
  return request<AuthUser>('/auth/me', {
    headers: { Authorization: `Bearer ${token}` },
  })
}

export async function logout(token: string): Promise<void> {
  await request<{ success: true }>('/auth/logout', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
  })
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const { headers: optHeaders, ...restOptions } = options
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...optHeaders,
    },
    ...restOptions,
  })

  if (!response.ok) {
    let message = response.statusText
    try {
      const body = await response.json() as { detail?: string | { message?: string } }
      if (typeof body.detail === 'string') {
        message = body.detail
      } else if (typeof body.detail === 'object' && body.detail !== null && typeof body.detail.message === 'string') {
        message = body.detail.message
      }
    } catch {
      // ignore parse errors — use statusText
    }
    throw new ApiError(response.status, message)
  }

  return response.json() as Promise<T>
}

function adminHeaders(): Record<string, string> {
  return { Authorization: `Bearer ${getAdminToken()}` }
}

// Backend stores tags as a JSON string; parse it into an array.
function parseArticle(raw: Article & { tags: unknown }): Article {
  return {
    ...raw,
    tags: typeof raw.tags === 'string' ? (JSON.parse(raw.tags) as string[]) : (raw.tags as string[]),
  }
}

export async function getHomePage(): Promise<HomePageData> {
  return request<HomePageData>('/home')
}

export async function getArticle(slug: string): Promise<Article> {
  const raw = await request<Article & { tags: unknown }>(`/articles/${encodeURIComponent(slug)}`)
  return parseArticle(raw)
}

export async function searchArticles(query: string): Promise<SearchResult[]> {
  return request<SearchResult[]>(`/search?q=${encodeURIComponent(query)}`)
}

export async function getArchive(): Promise<ArchiveData> {
  // Backend returns { quarters: [{quarter, articles}] }
  return request<ArchiveData>('/archive')
}

export async function getReactions(articleId: string, sessionToken: string): Promise<ReactionCounts> {
  return request<ReactionCounts>(
    `/articles/${articleId}/reactions?session_token=${encodeURIComponent(sessionToken)}`,
  )
}

export async function postReaction(
  articleId: string,
  sessionToken: string,
  reactionType: ReactionType | null,
): Promise<ReactionCounts> {
  return request<ReactionCounts>(`/articles/${articleId}/reactions`, {
    method: 'POST',
    body: JSON.stringify({ session_token: sessionToken, reaction_type: reactionType }),
  })
}

export async function getComments(articleId: string): Promise<Comment[]> {
  return request<Comment[]>(`/articles/${articleId}/comments`)
}

export async function postComment(
  articleId: string,
  body: CommentSubmission,
): Promise<{ success: true }> {
  return request<{ success: true }>(`/articles/${articleId}/comments`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export async function adminUploadDocument(
  file: File,
  onProgress: (pct: number) => void,
): Promise<{ draft_id: string }> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    const formData = new FormData()
    formData.append('file', file)

    xhr.upload.addEventListener('progress', (event) => {
      if (event.lengthComputable) {
        onProgress(Math.round((event.loaded / event.total) * 100))
      }
    })

    xhr.addEventListener('load', () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          const data = JSON.parse(xhr.responseText) as { draft_id: string }
          resolve(data)
        } catch {
          reject(new ApiError(xhr.status, 'Invalid response from server'))
        }
      } else {
        reject(new ApiError(xhr.status, xhr.statusText))
      }
    })

    xhr.addEventListener('error', () => {
      reject(new ApiError(0, 'Network error'))
    })

    xhr.open('POST', `${BASE_URL}/admin/upload`)
    xhr.setRequestHeader('Authorization', `Bearer ${getAdminToken()}`)
    xhr.send(formData)
  })
}

export async function adminGetArticle(id: string): Promise<Article> {
  const raw = await request<Article & { tags: unknown }>(`/admin/articles/${id}`, {
    headers: adminHeaders(),
  })
  return parseArticle(raw)
}

export async function adminSaveArticle(id: string, data: ArticleUpdate): Promise<Article> {
  const payload = {
    ...data,
    tags: JSON.stringify(data.tags),
    // The editor hands over its live TipTap document (an object) once edited;
    // the API stores body_json as a JSON string.
    body_json:
      typeof data.body_json === 'string' || data.body_json == null
        ? data.body_json
        : JSON.stringify(data.body_json),
  }
  const raw = await request<Article & { tags: unknown }>(`/admin/articles/${id}`, {
    method: 'PUT',
    headers: adminHeaders(),
    body: JSON.stringify(payload),
  })
  return parseArticle(raw)
}

export async function adminPublishArticle(id: string): Promise<Article> {
  const raw = await request<Article & { tags: unknown }>(`/admin/articles/${id}/publish`, {
    method: 'POST',
    headers: adminHeaders(),
  })
  return parseArticle(raw)
}

export async function adminUnpublishArticle(id: string): Promise<Article> {
  const raw = await request<Article & { tags: unknown }>(`/admin/articles/${id}/unpublish`, {
    method: 'POST',
    headers: adminHeaders(),
  })
  return parseArticle(raw)
}

export async function adminDeleteArticle(id: string): Promise<Article> {
  return request<Article>(`/admin/articles/${id}`, {
    method: 'DELETE',
    headers: adminHeaders(),
  })
}

export async function adminRestoreArticle(id: string): Promise<Article> {
  return request<Article>(`/admin/articles/${id}/restore`, {
    method: 'POST',
    headers: adminHeaders(),
  })
}

export async function adminHardDeleteArticle(id: string): Promise<void> {
  const response = await fetch(`${BASE_URL}/admin/articles/${id}/permanent`, {
    method: 'DELETE',
    headers: adminHeaders(),
  })
  if (!response.ok) {
    let message = response.statusText
    try {
      const body = await response.json() as { detail?: string | { message?: string } }
      if (typeof body.detail === 'string') message = body.detail
      else if (typeof body.detail === 'object' && body.detail !== null && typeof body.detail.message === 'string') message = body.detail.message
    } catch {
      // ignore
    }
    throw new ApiError(response.status, message)
  }
}

export async function adminGetComments(status?: string): Promise<Comment[]> {
  const qs = status ? `?status=${encodeURIComponent(status)}` : ''
  return request<Comment[]>(`/admin/comments${qs}`, {
    headers: adminHeaders(),
  })
}

export async function adminApproveComment(id: string): Promise<Comment> {
  return request<Comment>(`/admin/comments/${id}/approve`, {
    method: 'POST',
    headers: adminHeaders(),
  })
}

export async function adminHideComment(id: string): Promise<Comment> {
  return request<Comment>(`/admin/comments/${id}/hide`, {
    method: 'POST',
    headers: adminHeaders(),
  })
}

export async function adminDeleteComment(id: string): Promise<Comment> {
  return request<Comment>(`/admin/comments/${id}`, {
    method: 'DELETE',
    headers: adminHeaders(),
  })
}

export async function adminReplyToComment(id: string, body: string): Promise<Comment> {
  return request<Comment>(`/admin/comments/${id}/reply`, {
    method: 'POST',
    headers: adminHeaders(),
    body: JSON.stringify({ body }),
  })
}

export async function adminGetPendingCount(): Promise<{ count: number }> {
  return request<{ count: number }>('/admin/comments/pending-count', {
    headers: adminHeaders(),
  })
}

export async function adminGetPublishedArticles(): Promise<ArticleCard[]> {
  return request<ArticleCard[]>('/admin/articles?status=published', {
    headers: adminHeaders(),
  })
}

export async function adminListArticles(status?: 'draft' | 'published' | 'deleted'): Promise<ArticleCard[]> {
  const qs = status ? `?status=${status}` : ''
  return request<ArticleCard[]>(`/admin/articles${qs}`, {
    headers: adminHeaders(),
  })
}

export function adminTemplateDownloadUrl(format: 'md' | 'docx' | 'pdf'): string {
  return `${BASE_URL}/admin/templates/${format}`
}

export function contributorTemplateDownloadUrl(format: 'md' | 'docx' | 'pdf'): string {
  return `${BASE_URL}/contributor/templates/${format}`
}

export async function contributorUploadDocument(
  file: File,
  onProgress: (pct: number) => void,
): Promise<{ draft_id: string }> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    const formData = new FormData()
    formData.append('file', file)

    xhr.upload.addEventListener('progress', (event) => {
      if (event.lengthComputable) {
        onProgress(Math.round((event.loaded / event.total) * 100))
      }
    })

    xhr.addEventListener('load', () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          const data = JSON.parse(xhr.responseText) as { draft_id: string }
          resolve(data)
        } catch {
          reject(new ApiError(xhr.status, 'Invalid response from server'))
        }
      } else {
        reject(new ApiError(xhr.status, xhr.statusText))
      }
    })

    xhr.addEventListener('error', () => {
      reject(new ApiError(0, 'Network error'))
    })

    xhr.open('POST', `${BASE_URL}/contributor/upload`)
    xhr.setRequestHeader('Authorization', `Bearer ${getAdminToken()}`)
    xhr.send(formData)
  })
}

export async function adminCreateArticle(): Promise<Article> {
  const raw = await request<Article & { tags: unknown }>('/admin/articles', {
    method: 'POST',
    headers: adminHeaders(),
  })
  return parseArticle(raw)
}

// ── Contributor signup (public, no auth) ──────────────────────────────────────

export interface ContributorSignupPayload {
  name: string
  email: string
  bio: string
  reason: string
  links: string[]
  sample_url?: string
}

export async function contributorSignup(payload: ContributorSignupPayload): Promise<{ status: string; message: string }> {
  return request('/contributor-signup', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

// ── Contributor auth ──────────────────────────────────────────────────────────

export async function contributorChangePassword(newPassword: string, token: string): Promise<AuthResponse> {
  return request<AuthResponse>('/auth/contributor/change-password', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify({ new_password: newPassword }),
  })
}

export async function contributorUpdatePassword(
  currentPassword: string,
  newPassword: string,
  token: string,
): Promise<AuthResponse> {
  return request<AuthResponse>('/auth/contributor/update-password', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  })
}

export async function updatePassword(
  currentPassword: string,
  newPassword: string,
  token: string,
): Promise<AuthResponse> {
  return request<AuthResponse>('/auth/update-password', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  })
}

// ── Contributor articles ──────────────────────────────────────────────────────

function contributorHeaders(): Record<string, string> {
  return { Authorization: `Bearer ${getAdminToken()}` }
}

export async function contributorListArticles(): Promise<ContributorArticle[]> {
  return request('/contributor/articles', { headers: contributorHeaders() })
}

export async function contributorGetArticle(id: string): Promise<ContributorArticle> {
  return request(`/contributor/articles/${id}`, { headers: contributorHeaders() })
}

export async function contributorCreateArticle(title: string): Promise<ContributorArticle> {
  return request('/contributor/articles', {
    method: 'POST',
    headers: contributorHeaders(),
    body: JSON.stringify({ title }),
  })
}

export async function contributorUpdateArticle(
  id: string,
  data: { title?: string; summary?: string; body_json?: string; tags?: string },
): Promise<ContributorArticle> {
  return request(`/contributor/articles/${id}`, {
    method: 'PATCH',
    headers: contributorHeaders(),
    body: JSON.stringify(data),
  })
}

export async function contributorDeleteArticle(id: string): Promise<void> {
  const response = await fetch(`${BASE_URL}/contributor/articles/${id}`, {
    method: 'DELETE',
    headers: contributorHeaders(),
  })
  if (!response.ok) {
    let message = response.statusText
    try {
      const body = await response.json() as { detail?: string | { message?: string } }
      if (typeof body.detail === 'string') message = body.detail
      else if (typeof body.detail === 'object' && body.detail !== null && typeof body.detail.message === 'string') message = body.detail.message
    } catch { /* ignore */ }
    throw new ApiError(response.status, message)
  }
}

export async function contributorSubmitArticle(id: string): Promise<ContributorArticle> {
  return request(`/contributor/articles/${id}/submit`, {
    method: 'POST',
    headers: contributorHeaders(),
  })
}

export async function contributorWithdrawArticle(id: string): Promise<ContributorArticle> {
  return request(`/contributor/articles/${id}/withdraw`, {
    method: 'POST',
    headers: contributorHeaders(),
  })
}

// ── Admin: contributor applications ──────────────────────────────────────────

export async function adminListApplications(): Promise<ContributorApplication[]> {
  return request('/admin/contributor-applications', { headers: adminHeaders() })
}

export async function adminGetApplication(id: string): Promise<ContributorApplication> {
  return request(`/admin/contributor-applications/${id}`, { headers: adminHeaders() })
}

export async function adminApproveApplication(id: string): Promise<{ message: string; temp_password: string; user_id: string }> {
  return request(`/admin/contributor-applications/${id}/approve`, {
    method: 'POST',
    headers: adminHeaders(),
  })
}

export async function adminRejectApplication(id: string): Promise<{ message: string }> {
  return request(`/admin/contributor-applications/${id}/reject`, {
    method: 'POST',
    headers: adminHeaders(),
  })
}

export async function adminRegenerateTempPassword(appId: string): Promise<{ message: string; temp_password: string; user_id: string }> {
  return request(`/admin/contributor-applications/${appId}/regenerate-password`, {
    method: 'POST',
    headers: adminHeaders(),
  })
}

export async function adminDeleteContributor(userId: string): Promise<void> {
  const response = await fetch(`${BASE_URL}/admin/contributors/${userId}`, {
    method: 'DELETE',
    headers: adminHeaders(),
  })
  if (!response.ok) {
    let message = response.statusText
    try {
      const body = await response.json() as { detail?: string | { message?: string } }
      if (typeof body.detail === 'string') message = body.detail
      else if (typeof body.detail === 'object' && body.detail !== null && typeof body.detail.message === 'string') message = body.detail.message
    } catch { /* ignore */ }
    throw new ApiError(response.status, message)
  }
}

// ── Admin: submission review ──────────────────────────────────────────────────

export async function adminListSubmissions(): Promise<Submission[]> {
  return request('/admin/submissions', { headers: adminHeaders() })
}

export async function adminApproveSubmission(id: string): Promise<Submission> {
  return request(`/admin/submissions/${id}/approve`, {
    method: 'POST',
    headers: adminHeaders(),
  })
}

export async function adminRequestRevisions(id: string, notes: string): Promise<Submission> {
  return request(`/admin/submissions/${id}/request-revisions`, {
    method: 'POST',
    headers: adminHeaders(),
    body: JSON.stringify({ notes }),
  })
}

export async function adminGetPendingApplicationsCount(): Promise<{ count: number }> {
  const apps = await adminListApplications()
  return { count: apps.length }
}

export async function adminGetSubmissionsCount(): Promise<{ count: number }> {
  const subs = await adminListSubmissions()
  return { count: subs.length }
}

// ── User management (super_admin only) ───────────────────────────────────────

export type UserRole = 'admin' | 'user' | 'super_admin' | 'contributor'

export interface AdminUser {
  id: string
  email: string
  name: string
  role: UserRole
  must_change_password: boolean
  created_at: string
}

export async function adminListUsers(): Promise<{ users: AdminUser[]; total: number }> {
  return request<{ users: AdminUser[]; total: number }>('/admin/users', {
    headers: adminHeaders(),
  })
}

export async function adminUpdateUserRole(userId: string, role: UserRole): Promise<AdminUser> {
  return request<AdminUser>(`/admin/users/${userId}/role`, {
    method: 'PATCH',
    body: JSON.stringify({ role }),
    headers: adminHeaders(),
  })
}

export async function adminDeleteUser(userId: string): Promise<void> {
  await request<void>(`/admin/users/${userId}`, {
    method: 'DELETE',
    headers: adminHeaders(),
  })
}

export interface HomepageConfig {
  threshold: number
  window_days: number
  max_articles: number
}

export async function adminGetHomepageConfig(): Promise<HomepageConfig> {
  return request<HomepageConfig>('/admin/site-config/homepage', {
    headers: adminHeaders(),
  })
}

export async function adminUpdateHomepageConfig(
  patch: Partial<HomepageConfig>,
): Promise<HomepageConfig> {
  return request<HomepageConfig>('/admin/site-config/homepage', {
    method: 'PATCH',
    body: JSON.stringify(patch),
    headers: adminHeaders(),
  })
}
