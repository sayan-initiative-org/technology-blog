import { useEffect, useState } from 'react'
import { cn } from '@/lib/utils'

interface TocItem {
  id: string
  text: string
  level: 2 | 3
}

function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^\w\s-]/g, '')
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-')
    .trim()
}

interface TableOfContentsProps {
  contentSelector?: string
}

export function TableOfContents({ contentSelector = '[aria-label="Article content"]' }: TableOfContentsProps) {
  const [items, setItems] = useState<TocItem[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [expanded, setExpanded] = useState(false)

  useEffect(() => {
    const container = document.querySelector(contentSelector)
    if (!container) return

    const headings = Array.from(container.querySelectorAll('h2, h3'))
    // Repeated headings (e.g. "Pros" under two sections) need distinct ids, or
    // the TOC keys clash and every link jumps to the first one.
    const seen = new Map<string, number>()
    const tocItems: TocItem[] = headings.map((el) => {
      const text = el.textContent ?? ''
      const base = slugify(text) || 'section'
      const count = (seen.get(base) ?? 0) + 1
      seen.set(base, count)
      const id = count === 1 ? base : `${base}-${count}`
      el.id = id
      const tagName = el.tagName.toLowerCase()
      return { id, text, level: tagName === 'h2' ? 2 : 3 }
    })
    setItems(tocItems)
  }, [contentSelector])

  useEffect(() => {
    if (items.length === 0) return

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.find((e) => e.isIntersecting)
        if (visible) setActiveId(visible.target.id)
      },
      { rootMargin: '-20% 0px -70% 0px' },
    )

    items.forEach(({ id }) => {
      const el = document.getElementById(id)
      if (el) observer.observe(el)
    })

    return () => observer.disconnect()
  }, [items])

  if (items.length === 0) return null

  function scrollTo(id: string) {
    const el = document.getElementById(id)
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <>
      <aside
        aria-label="Table of contents"
        className="hidden lg:block sticky top-24 self-start w-56 shrink-0"
      >
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-3">
          Contents
        </p>
        <nav>
          <ul className="space-y-1">
            {items.map((item) => (
              <li key={item.id} className={cn(item.level === 3 && 'pl-3')}>
                <button
                  type="button"
                  onClick={() => scrollTo(item.id)}
                  className={cn(
                    'text-left text-sm w-full truncate rounded px-2 py-1 transition-colors',
                    activeId === item.id
                      ? 'text-foreground font-medium bg-accent'
                      : 'text-muted-foreground hover:text-foreground hover:bg-accent',
                  )}
                >
                  {item.text}
                </button>
              </li>
            ))}
          </ul>
        </nav>
      </aside>

      <div className="lg:hidden mb-4">
        <button
          type="button"
          onClick={() => setExpanded((p) => !p)}
          aria-expanded={expanded}
          aria-controls="mobile-toc"
          className="flex items-center gap-2 text-sm font-medium text-muted-foreground hover:text-foreground rounded-md border px-3 py-1.5"
        >
          Contents
          <span aria-hidden="true">{expanded ? '▲' : '▼'}</span>
        </button>
        {expanded && (
          <nav id="mobile-toc" className="mt-2 rounded-md border bg-card p-3">
            <ul className="space-y-1">
              {items.map((item) => (
                <li key={item.id} className={cn(item.level === 3 && 'pl-3')}>
                  <button
                    type="button"
                    onClick={() => { scrollTo(item.id); setExpanded(false) }}
                    className={cn(
                      'text-left text-sm w-full truncate',
                      activeId === item.id
                        ? 'text-foreground font-medium'
                        : 'text-muted-foreground hover:text-foreground',
                    )}
                  >
                    {item.text}
                  </button>
                </li>
              ))}
            </ul>
          </nav>
        )}
      </div>
    </>
  )
}
