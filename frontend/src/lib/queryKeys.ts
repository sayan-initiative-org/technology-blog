export const queryKeys = {
  home: () => ['home'] as const,
  article: (slug: string) => ['articles', slug] as const,
  articleById: (id: string) => ['articles', 'id', id] as const,
  search: (q: string) => ['search', q] as const,
  archive: () => ['archive'] as const,
  reactions: (articleId: string) => ['reactions', articleId] as const,
  comments: (articleId: string) => ['comments', articleId] as const,
  adminComments: (status?: string) => ['admin', 'comments', status ?? 'all'] as const,
  adminArticles: (status?: string) => ['admin', 'articles', status ?? 'all'] as const,
  adminArticlesAll: () => ['admin', 'articles'] as const,
  pendingCount: () => ['admin', 'pending-count'] as const,
  // Contributor
  contributorArticles: () => ['contributor', 'articles'] as const,
  contributorArticle: (id: string) => ['contributor', 'articles', id] as const,
  // Admin: contributor management
  adminApplications: () => ['admin', 'applications'] as const,
  adminSubmissions: () => ['admin', 'submissions'] as const,
  adminApplicationsCount: () => ['admin', 'applications-count'] as const,
  adminSubmissionsCount: () => ['admin', 'submissions-count'] as const,
  adminUsers: () => ['admin', 'users'] as const,
  adminHomepageConfig: () => ['admin', 'homepage-config'] as const,
}
