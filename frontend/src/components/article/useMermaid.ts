import { useEffect, type RefObject } from 'react'
import { useTheme } from '@/hooks/useTheme'

const SOURCE_SELECTOR = 'pre > code.language-mermaid'
const DIAGRAM_SELECTOR = '.mermaid-diagram[data-source]'

let renderCount = 0

// Mermaid's built-in dark theme derives pie slices from near-black greys that
// vanish against the site's dark background; use mid-tone colours instead.
const DARK_THEME_VARIABLES = {
  pie1: '#2563eb', pie2: '#9333ea', pie3: '#0d9488', pie4: '#c2410c',
  pie5: '#db2777', pie6: '#4f46e5', pie7: '#15803d', pie8: '#b91c1c',
  pieSectionTextColor: '#ffffff',
  pieStrokeColor: '#0a0a0a',
  pieOuterStrokeColor: '#a1a1a1',
}

function luminance(color: string): number | null {
  const m = color.match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)/)
  if (!m) return null
  const [r, g, b] = m.slice(1, 4).map((v) => {
    const c = Number(v) / 255
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

/**
 * Nodes the author filled via `style`/`classDef` keep their fill in both site
 * themes, but the label colour follows the theme — e.g. light text on a white
 * fill in dark mode. Give such labels black/white text for contrast, unless the
 * author set a text colour too.
 */
function fixAuthorFillContrast(svg: SVGSVGElement) {
  svg.querySelectorAll<SVGGElement>('g.node').forEach((node) => {
    const shape = node.querySelector<SVGElement>('[style*="fill"]')
    if (!shape) return
    const lum = luminance(getComputedStyle(shape).fill)
    if (lum === null) return
    const text = lum > 0.4 ? '#111111' : '#ffffff'
    node.querySelectorAll<HTMLElement | SVGElement>('.nodeLabel, text').forEach((label) => {
      if (/(^|;)\s*(color|fill)\s*:/.test(label.getAttribute('style') ?? '')) return
      label.style.setProperty(label instanceof SVGElement ? 'fill' : 'color', text, 'important')
    })
  })
}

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
        themeVariables: theme === 'dark' ? DARK_THEME_VARIABLES : {},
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
        // Needs computed styles, so run once the SVG is in the document.
        const svgEl = wrapper.querySelector('svg')
        if (svgEl) fixAuthorFillContrast(svgEl)
      }
    })()

    return () => {
      cancelled = true
    }
  }, [containerRef, html, theme])
}
