export interface Quarter {
  id: string
  year: number
  quarter_number: 1 | 2 | 3 | 4
  theme_title: string | null
  created_at: string
}

export interface Article {
  id: string
  slug: string
  title: string
  summary: string | null
  body_json: unknown
  status: 'draft' | 'published'
  reaction_count: number
  tags: string[]
  related_ids: string[]
  is_curated_pick: boolean
  published_at: string | null
  deleted_at: string | null
  created_at: string
  updated_at: string
  quarter: Quarter | null
  reading_time_minutes: number
  related_articles?: ArticleCard[]
}

export interface ArticleCard {
  id: string
  slug: string
  title: string
  summary: string | null
  published_at: string | null
  deleted_at: string | null
  reaction_count: number
  is_curated_pick: boolean
  quarter: Quarter | null
  reading_time_minutes: number
}

export interface Comment {
  id: string
  article_id: string
  parent_id: string | null
  is_author: boolean
  author_name: string
  body: string
  status: 'pending' | 'approved' | 'hidden' | 'deleted'
  created_at: string
  replies: Comment[]
}

export interface ReactionCounts {
  like: number
  clap: number
  celebrate: number
  user_reaction: 'like' | 'clap' | 'celebrate' | null
}

export type ReactionType = 'like' | 'clap' | 'celebrate'

export interface SearchResult {
  id: string
  slug: string
  title: string
  summary: string
  published_at: string
  quarter: Quarter | null
  _formatted?: {
    title: string
    summary: string
  }
}

export interface HomePageData {
  latest: ArticleCard[]
  most_popular: ArticleCard[]
  curated_picks: ArticleCard[]
}

export interface ArchiveQuarterGroup {
  quarter: Quarter
  articles: ArticleCard[]
}

export interface ArchiveData {
  quarters: ArchiveQuarterGroup[]
}

export interface CommentSubmission {
  author_name: string
  email?: string
  body: string
}

export interface ArticleUpdate {
  title: string
  summary: string | null
  body_json: unknown
  tags: string[]
  related_ids: string[]
  quarter_theme_title?: string
  updated_at?: string
}
