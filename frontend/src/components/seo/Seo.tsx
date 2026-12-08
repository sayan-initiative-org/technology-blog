import { Helmet } from 'react-helmet-async'
import { absoluteUrl, DEFAULT_DESCRIPTION, DEFAULT_OG_IMAGE, INSTAGRAM_URL, PORTFOLIO_URL, SITE_NAME, SITE_TITLE_SUFFIX } from '@/lib/seo'

export interface ArticleSeoData {
  title: string
  description: string
  slug: string
  publishedAt?: string | null
  updatedAt?: string | null
  tags?: string[]
  authorName?: string
}

interface SeoProps {
  title: string
  description?: string
  path: string
  noIndex?: boolean
  ogImage?: string
  /** Present only on article pages — emits Open Graph article tags + Article JSON-LD */
  article?: ArticleSeoData
}

export function Seo({ title, description = DEFAULT_DESCRIPTION, path, noIndex = false, ogImage = DEFAULT_OG_IMAGE, article }: SeoProps) {
  const url = absoluteUrl(path)
  const fullTitle = title.includes(SITE_TITLE_SUFFIX) ? title : `${title} — ${SITE_TITLE_SUFFIX}`

  const jsonLd = article
    ? {
        '@context': 'https://schema.org',
        '@type': 'Article',
        headline: article.title,
        description: article.description,
        url,
        datePublished: article.publishedAt ?? undefined,
        dateModified: article.updatedAt ?? article.publishedAt ?? undefined,
        author: {
          '@type': 'Person',
          name: article.authorName ?? 'Sayan Banerjee',
          ...(!article.authorName && { url: PORTFOLIO_URL, sameAs: [PORTFOLIO_URL, INSTAGRAM_URL] }),
        },
        publisher: {
          '@type': 'Organization',
          name: SITE_NAME,
        },
        keywords: article.tags && article.tags.length > 0 ? article.tags.join(', ') : undefined,
        mainEntityOfPage: {
          '@type': 'WebPage',
          '@id': url,
        },
      }
    : null

  return (
    <Helmet>
      <title>{fullTitle}</title>
      <meta name="description" content={description} />
      <link rel="canonical" href={url} />
      {noIndex && <meta name="robots" content="noindex, nofollow" />}

      <meta property="og:type" content={article ? 'article' : 'website'} />
      <meta property="og:site_name" content={SITE_NAME} />
      <meta property="og:title" content={fullTitle} />
      <meta property="og:description" content={description} />
      <meta property="og:url" content={url} />
      <meta property="og:image" content={ogImage} />
      {article?.publishedAt && <meta property="article:published_time" content={article.publishedAt} />}
      {article?.updatedAt && <meta property="article:modified_time" content={article.updatedAt} />}
      {article?.tags?.map((tag) => (
        <meta property="article:tag" content={tag} key={tag} />
      ))}

      <meta name="twitter:card" content="summary_large_image" />
      <meta name="twitter:title" content={fullTitle} />
      <meta name="twitter:description" content={description} />
      <meta name="twitter:image" content={ogImage} />

      {jsonLd && <script type="application/ld+json">{JSON.stringify(jsonLd)}</script>}
    </Helmet>
  )
}
