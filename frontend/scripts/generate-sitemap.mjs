// Fetches all published articles from the API and writes sitemap.xml + robots.txt
// into dist/ after the Vite build. Run as part of `npm run build`.
import { writeFileSync } from 'node:fs'
import { resolve } from 'node:path'

const SITE_URL = process.env.VITE_SITE_URL ?? 'https://banerjeespeaks.com'
const API_URL = process.env.VITE_API_URL ?? 'http://localhost:9010/api'
const DIST_DIR = resolve(process.cwd(), 'dist')

const STATIC_ROUTES = [
  { path: '/', changefreq: 'daily', priority: '1.0' },
  { path: '/archive', changefreq: 'weekly', priority: '0.6' },
]

function urlEntry(loc, { lastmod, changefreq, priority }) {
  return [
    '  <url>',
    `    <loc>${SITE_URL}${loc}</loc>`,
    lastmod ? `    <lastmod>${lastmod}</lastmod>` : null,
    changefreq ? `    <changefreq>${changefreq}</changefreq>` : null,
    priority ? `    <priority>${priority}</priority>` : null,
    '  </url>',
  ]
    .filter(Boolean)
    .join('\n')
}

async function fetchPublishedArticles() {
  const res = await fetch(`${API_URL}/archive`)
  if (!res.ok) {
    throw new Error(`Failed to fetch archive for sitemap: ${res.status}`)
  }
  const data = await res.json()
  return data.quarters.flatMap((group) => group.articles)
}

async function main() {
  let articles = []
  try {
    articles = await fetchPublishedArticles()
  } catch (err) {
    console.warn(`[generate-sitemap] Skipping article URLs: ${err.message}`)
  }

  const entries = [
    ...STATIC_ROUTES.map((r) => urlEntry(r.path, r)),
    ...articles.map((a) =>
      urlEntry(`/articles/${a.slug}`, {
        lastmod: a.published_at ? a.published_at.slice(0, 10) : undefined,
        changefreq: 'monthly',
        priority: '0.8',
      }),
    ),
  ]

  const sitemap = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ...entries,
    '</urlset>',
    '',
  ].join('\n')

  const robots = [
    'User-agent: *',
    'Allow: /',
    `Sitemap: ${SITE_URL}/sitemap.xml`,
    '',
  ].join('\n')

  writeFileSync(resolve(DIST_DIR, 'sitemap.xml'), sitemap, 'utf-8')
  writeFileSync(resolve(DIST_DIR, 'robots.txt'), robots, 'utf-8')
  console.log(`[generate-sitemap] Wrote sitemap.xml with ${entries.length} URLs and robots.txt`)
}

main().catch((err) => {
  console.error('[generate-sitemap] Failed:', err)
  process.exitCode = 1
})
