export const SITE_NAME = 'Techsangam'
export const SITE_TITLE_SUFFIX = 'Techsangam — Sayan Banerjee'
export const SITE_URL = 'https://techsangam.in'
export const DEFAULT_DESCRIPTION =
  "Techsangam, Sayan Banerjee's technology blog — articles on software engineering, architecture, and developer tools for India."
export const DEFAULT_OG_IMAGE = `${SITE_URL}/og-default.png`

export function absoluteUrl(path: string): string {
  return `${SITE_URL}${path.startsWith('/') ? path : `/${path}`}`
}

export function truncateDescription(text: string, maxLength = 155): string {
  const clean = text.replace(/\s+/g, ' ').trim()
  if (clean.length <= maxLength) return clean
  return `${clean.slice(0, maxLength - 1).trimEnd()}…`
}
