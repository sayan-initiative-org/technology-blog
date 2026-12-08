export const SITE_NAME = 'Banerjee Speaks'
export const SITE_TITLE_SUFFIX = 'Banerjee Speaks — Sayan Banerjee'
export const SITE_URL = 'https://banerjeespeaks.com'
export const PORTFOLIO_URL = 'https://sayanbanerjee.in'
export const INSTAGRAM_URL = 'https://www.instagram.com/banerjeespeaks/'
export const DEFAULT_DESCRIPTION =
  "Banerjee Speaks, Sayan Banerjee's technology blog — articles on software engineering, architecture, and developer tools."
export const DEFAULT_OG_IMAGE = `${SITE_URL}/og-default.png`

export function absoluteUrl(path: string): string {
  return `${SITE_URL}${path.startsWith('/') ? path : `/${path}`}`
}

export function truncateDescription(text: string, maxLength = 155): string {
  const clean = text.replace(/\s+/g, ' ').trim()
  if (clean.length <= maxLength) return clean
  return `${clean.slice(0, maxLength - 1).trimEnd()}…`
}
