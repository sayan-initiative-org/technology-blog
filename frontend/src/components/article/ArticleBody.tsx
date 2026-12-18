import { generateHTML } from '@tiptap/react'
import StarterKit from '@tiptap/starter-kit'
import CodeBlock from '@tiptap/extension-code-block'
import Blockquote from '@tiptap/extension-blockquote'
import Link from '@tiptap/extension-link'
import Image from '@tiptap/extension-image'
import Heading from '@tiptap/extension-heading'
import Table from '@tiptap/extension-table'
import TableRow from '@tiptap/extension-table-row'
import TableHeader from '@tiptap/extension-table-header'
import TableCell from '@tiptap/extension-table-cell'
import { useMemo, useRef } from 'react'
import { useMermaid } from './useMermaid'

const extensions = [
  StarterKit.configure({ codeBlock: false, blockquote: false, heading: false }),
  CodeBlock,
  Blockquote,
  Link.configure({ openOnClick: false }),
  Image,
  Heading.configure({ levels: [1, 2, 3] }),
  Table.configure({ resizable: false }),
  TableRow,
  TableHeader,
  TableCell,
]

interface ArticleBodyProps {
  bodyJson: unknown
}

export function ArticleBody({ bodyJson }: ArticleBodyProps) {
  const html = useMemo(() => {
    try {
      const doc = typeof bodyJson === 'string' ? JSON.parse(bodyJson) : bodyJson
      let typedDoc = doc as { type: string; content?: Array<{ type: string; attrs?: { level?: number } }> }
      // Drop the leading h1 — the page header already renders the title.
      // Copy rather than mutate: the editor preview passes its live document.
      if (
        Array.isArray(typedDoc.content) &&
        typedDoc.content[0]?.type === 'heading' &&
        typedDoc.content[0]?.attrs?.level === 1
      ) {
        typedDoc = { ...typedDoc, content: typedDoc.content.slice(1) }
      }
      // Wrap each table in a scroll container so wide tables scroll sideways on
      // small screens instead of widening the whole page.
      return generateHTML(typedDoc as Parameters<typeof generateHTML>[0], extensions)
        .replace(/<table\b/g, '<div class="table-scroll"><table')
        .replace(/<\/table>/g, '</table></div>')
    } catch {
      return '<p>Article content could not be rendered.</p>'
    }
  }, [bodyJson])

  const articleRef = useRef<HTMLElement>(null)
  useMermaid(articleRef, html)

  return (
    <article
      ref={articleRef}
      className="prose-article"
      aria-label="Article content"
      dangerouslySetInnerHTML={{ __html: html }}
    />
  )
}
