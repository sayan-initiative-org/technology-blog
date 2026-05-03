import { generateHTML } from '@tiptap/react'
import StarterKit from '@tiptap/starter-kit'
import CodeBlock from '@tiptap/extension-code-block'
import Blockquote from '@tiptap/extension-blockquote'
import Link from '@tiptap/extension-link'
import Image from '@tiptap/extension-image'
import Heading from '@tiptap/extension-heading'
import { useMemo } from 'react'

const extensions = [
  StarterKit.configure({ codeBlock: false, blockquote: false, heading: false }),
  CodeBlock,
  Blockquote,
  Link.configure({ openOnClick: false }),
  Image,
  Heading.configure({ levels: [2, 3] }),
]

interface ArticleBodyProps {
  bodyJson: unknown
}

export function ArticleBody({ bodyJson }: ArticleBodyProps) {
  const html = useMemo(() => {
    try {
      return generateHTML(bodyJson as Parameters<typeof generateHTML>[0], extensions)
    } catch {
      return '<p>Article content could not be rendered.</p>'
    }
  }, [bodyJson])

  return (
    <article
      className="prose-article"
      aria-label="Article content"
      dangerouslySetInnerHTML={{ __html: html }}
    />
  )
}
