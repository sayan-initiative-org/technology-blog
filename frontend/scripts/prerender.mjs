// Renders each public route through a headless browser after the Vite build
// so crawlers get real per-route <title>/meta/content instead of the empty
// CSR shell. Writes dist/<route>/index.html for each route (dist/index.html
// for "/"). Run as part of `npm run build`, after generate-sitemap.mjs.
import { chromium } from 'playwright'
import { writeFileSync, mkdirSync } from 'node:fs'
import { resolve, dirname, join } from 'node:path'
import { preview } from 'vite'

const API_URL = process.env.VITE_API_URL ?? 'http://localhost:9010/api'
const DIST_DIR = resolve(process.cwd(), 'dist')
const PREVIEW_PORT = 4174

const STATIC_ROUTES = ['/', '/archive']

async function fetchArticleSlugs() {
  try {
    const res = await fetch(`${API_URL}/archive`)
    if (!res.ok) throw new Error(`${res.status}`)
    const data = await res.json()
    return data.quarters.flatMap((group) => group.articles).map((a) => a.slug)
  } catch (err) {
    console.warn(`[prerender] Skipping article routes: ${err.message}`)
    return []
  }
}

async function main() {
  const slugs = await fetchArticleSlugs()
  const routes = [...STATIC_ROUTES, ...slugs.map((slug) => `/articles/${slug}`)]

  const server = await preview({
    preview: { port: PREVIEW_PORT, strictPort: true },
    build: { outDir: DIST_DIR },
  })
  const baseUrl = `http://localhost:${PREVIEW_PORT}`

  // The preview server runs on localhost while the API call targets the
  // production domain; disable web security so the prerender browser isn't
  // blocked by CORS (production CORS_ORIGINS is unaffected — this only
  // applies to this throwaway browser instance during the build).
  const browser = await chromium.launch({ args: ['--disable-web-security'] })
  const page = await browser.newPage()

  for (const route of routes) {
    await page.goto(`${baseUrl}${route}`, { waitUntil: 'networkidle' })
    // Route data (home/article/archive) loads via a TanStack Query fetch that
    // fires after mount, so networkidle can resolve while the page is still
    // showing its loading skeleton (animate-pulse placeholders). Wait for
    // those to clear before capturing, so Helmet's per-route <head> tags and
    // the real content are both present.
    await page.waitForFunction(
      () => document.querySelectorAll('.animate-pulse').length === 0,
      { timeout: 15_000 },
    )
    const html = await page.content()

    const outPath = route === '/' ? join(DIST_DIR, 'index.html') : join(DIST_DIR, route, 'index.html')
    mkdirSync(dirname(outPath), { recursive: true })
    writeFileSync(outPath, html, 'utf-8')
    console.log(`[prerender] ${route} -> ${outPath}`)
  }

  await browser.close()
  await new Promise((resolve, reject) =>
    server.httpServer.close((err) => (err ? reject(err) : resolve())),
  )

  // Cloudflare Pages applies _redirects unconditionally, even when a static
  // file matches the request path, so each prerendered route needs an
  // explicit rule ahead of the SPA catch-all or it would be shadowed by it.
  const redirectsPath = resolve(DIST_DIR, '_redirects')
  const explicitRules = routes
    .filter((route) => route !== '/')
    .map((route) => `${route} ${route}/index.html 200`)
  writeFileSync(redirectsPath, [...explicitRules, '/* /index.html 200', ''].join('\n'), 'utf-8')

  console.log(`[prerender] Done: ${routes.length} routes`)
}

main().catch((err) => {
  console.error('[prerender] Failed:', err)
  process.exitCode = 1
})
