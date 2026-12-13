import { useEffect, type RefObject } from 'react'
import { useTheme } from '@/hooks/useTheme'

const SOURCE_SELECTOR = 'pre > code.language-mermaid'
const DIAGRAM_SELECTOR = '.mermaid-diagram[data-source]'

let renderCount = 0

function errorBox(source: string, err: unknown): HTMLElement {
  const box = document.createElement('div')
  box.className = 'mermaid-error'
  box.setAttribute('role', 'note')
  const title = document.createElement('p')
  title.className = 'mermaid-error-title'
  title.textContent = 'Diagram could not be rendered'
  const message = document.createElement('p')
  message.className = 'mermaid-error-message'
  message.textContent = err instanceof Error ? err.message : String(err)
  const pre = document.createElement('pre')
  pre.textContent = source
  box.append(title, message, pre)
  return box
}

/**
 * Renders ```mermaid code blocks inside `containerRef` as diagrams.
 * Mermaid is dynamically imported only when the article contains a diagram,
 * and diagrams are re-rendered when the site theme changes.
 */
export function useMermaid(containerRef: RefObject<HTMLElement>, html: string) {
  const { theme } = useTheme()

  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    // Collect [placeholder element, diagram source] pairs: fresh code blocks
    // from this render, plus already-rendered diagrams (theme change).
    const targets: Array<[HTMLElement, string]> = []
    container.querySelectorAll<HTMLElement>(SOURCE_SELECTOR).forEach((code) => {
      targets.push([code.parentElement as HTMLElement, code.textContent ?? ''])
    })
    container.querySelectorAll<HTMLElement>(DIAGRAM_SELECTOR).forEach((el) => {
      targets.push([el, el.dataset.source ?? ''])
    })
    if (targets.length === 0) return

    let cancelled = false
    void (async () => {
      const { default: mermaid } = await import('mermaid')
      if (cancelled) return
      mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'strict',
        suppressErrorRendering: true,
        theme: theme === 'dark' ? 'dark' : 'default',
      })

      for (const [target, source] of targets) {
        if (cancelled || !target.isConnected) return
        const wrapper = document.createElement('div')
        wrapper.className = 'mermaid-diagram'
        wrapper.dataset.source = source
        const id = `mermaid-${++renderCount}`
        try {
          const { svg } = await mermaid.render(id, source)
          if (cancelled) return
          wrapper.innerHTML = svg // sanitized by Mermaid (securityLevel: strict)
        } catch (err) {
          document.getElementById(id)?.remove()
          document.getElementById(`d${id}`)?.remove()
          if (cancelled) return
          wrapper.append(errorBox(source, err))
        }
        target.replaceWith(wrapper)
      }
    })()

    return () => {
      cancelled = true
    }
  }, [containerRef, html, theme])
}
