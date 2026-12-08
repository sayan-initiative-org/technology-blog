import { Globe, Instagram } from 'lucide-react'
import { INSTAGRAM_URL, PORTFOLIO_URL } from '@/lib/seo'

const SOCIAL_LINKS = [
  { href: PORTFOLIO_URL, label: 'Portfolio', Icon: Globe },
  { href: INSTAGRAM_URL, label: 'Instagram', Icon: Instagram },
]

export function SiteFooter() {
  const year = new Date().getFullYear()

  return (
    <footer className="border-t bg-background mt-auto">
      <div className="container flex flex-col items-center justify-between gap-3 py-4 sm:flex-row">
        <p className="text-sm text-muted-foreground">
          &copy; {year} Banerjee Speaks<sup className="text-[0.55em] font-normal align-super ml-0.5">India</sup>. All rights reserved.
        </p>
        <nav aria-label="Social links" className="flex items-center gap-5">
          {SOCIAL_LINKS.map(({ href, label, Icon }) => (
            <a
              key={href}
              href={href}
              target="_blank"
              rel="me noopener noreferrer"
              className="flex items-center gap-1.5 text-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              <Icon className="h-4 w-4" aria-hidden="true" />
              {label}
            </a>
          ))}
        </nav>
      </div>
    </footer>
  )
}
