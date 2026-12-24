import { useEditor, EditorContent } from '@tiptap/react'
import StarterKit from '@tiptap/starter-kit'
import CodeBlock from '@tiptap/extension-code-block'
import Blockquote from '@tiptap/extension-blockquote'
import Link from '@tiptap/extension-link'
import Image from '@tiptap/extension-image'
import Heading from '@tiptap/extension-heading'
import Placeholder from '@tiptap/extension-placeholder'
import Table from '@tiptap/extension-table'
import TableRow from '@tiptap/extension-table-row'
import TableHeader from '@tiptap/extension-table-header'
import TableCell from '@tiptap/extension-table-cell'
import { useEffect, useCallback } from 'react'
import { cn } from '@/lib/utils'
import {
  Heading1,
  Heading2,
  Heading3,
  Bold,
  Italic,
  Code,
  FileCode,
  Quote,
  List,
  ListOrdered,
  Link2,
  ImageIcon,
} from 'lucide-react'

interface ToolbarButtonProps {
  onClick: () => void
  active?: boolean
  label: string
  children: React.ReactNode
}

function ToolbarButton({ onClick, active = false, label, children }: ToolbarButtonProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      aria-pressed={active}
      className={cn(
        'rounded p-2 sm:p-1.5 text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
        active
          ? 'bg-accent text-accent-foreground'
          : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
      )}
    >
      {children}
    </button>
  )
}

interface RichEditorProps {
  value: unknown
  onChange: (json: unknown) => void
  editable?: boolean
}

function parseContent(value: unknown): Record<string, unknown> | undefined {
  if (!value) return undefined
  if (typeof value === 'string') {
    try { return JSON.parse(value) as Record<string, unknown> } catch { return undefined }
  }
  return value as Record<string, unknown>
}

export function RichEditor({ value, onChange, editable = true }: RichEditorProps) {
  const editor = useEditor({
    extensions: [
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
      Placeholder.configure({ placeholder: 'Start writing your article...' }),
    ],
    content: parseContent(value),
    editable,
    onUpdate: ({ editor: ed }) => {
      onChange(ed.getJSON())
    },
  })

  useEffect(() => {
    if (!editor) return
    const current = JSON.stringify(editor.getJSON())
    const incoming = JSON.stringify(parseContent(value))
    if (current !== incoming) {
      editor.commands.setContent(parseContent(value) ?? null)
    }
  }, [editor, value])

  const setLink = useCallback(() => {
    if (!editor) return
    const url = window.prompt('Enter URL')
    if (url === null) return
    if (url === '') {
      editor.chain().focus().extendMarkRange('link').unsetLink().run()
    } else {
      editor.chain().focus().extendMarkRange('link').setLink({ href: url }).run()
    }
  }, [editor])

  const addImage = useCallback(() => {
    if (!editor) return
    const url = window.prompt('Enter image URL')
    if (url) editor.chain().focus().setImage({ src: url }).run()
  }, [editor])

  if (!editor) return null

  return (
    <div className="rounded-lg border border-border bg-background flex flex-col min-h-[400px] sm:min-h-[500px]">
      <div
        role="toolbar"
        aria-label="Text formatting toolbar"
        className={cn("flex flex-wrap gap-0.5 border-b border-border p-2", !editable && "hidden")}
      >
        <ToolbarButton
          onClick={() => editor.chain().focus().toggleHeading({ level: 1 }).run()}
          active={editor.isActive('heading', { level: 1 })}
          label="Heading 1"
        >
          <Heading1 className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleHeading({ level: 2 }).run()}
          active={editor.isActive('heading', { level: 2 })}
          label="Heading 2"
        >
          <Heading2 className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleHeading({ level: 3 }).run()}
          active={editor.isActive('heading', { level: 3 })}
          label="Heading 3"
        >
          <Heading3 className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <div className="mx-1 w-px bg-border" aria-hidden="true" />

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleBold().run()}
          active={editor.isActive('bold')}
          label="Bold"
        >
          <Bold className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleItalic().run()}
          active={editor.isActive('italic')}
          label="Italic"
        >
          <Italic className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleCode().run()}
          active={editor.isActive('code')}
          label="Inline code"
        >
          <Code className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <div className="mx-1 w-px bg-border" aria-hidden="true" />

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleCodeBlock().run()}
          active={editor.isActive('codeBlock')}
          label="Code block"
        >
          <FileCode className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleBlockquote().run()}
          active={editor.isActive('blockquote')}
          label="Blockquote"
        >
          <Quote className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <div className="mx-1 w-px bg-border" aria-hidden="true" />

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleBulletList().run()}
          active={editor.isActive('bulletList')}
          label="Bullet list"
        >
          <List className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <ToolbarButton
          onClick={() => editor.chain().focus().toggleOrderedList().run()}
          active={editor.isActive('orderedList')}
          label="Numbered list"
        >
          <ListOrdered className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <div className="mx-1 w-px bg-border" aria-hidden="true" />

        <ToolbarButton onClick={setLink} active={editor.isActive('link')} label="Insert link">
          <Link2 className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>

        <ToolbarButton onClick={addImage} active={false} label="Insert image">
          <ImageIcon className="h-4 w-4" aria-hidden="true" />
        </ToolbarButton>
      </div>

      <EditorContent
        editor={editor}
        className="prose-article flex-1 px-3 sm:px-6 py-4 focus-within:outline-none [&_.ProseMirror]:min-h-[300px] sm:[&_.ProseMirror]:min-h-[400px] [&_.ProseMirror]:outline-none [&_.ProseMirror_p.is-editor-empty:first-child::before]:text-muted-foreground [&_.ProseMirror_p.is-editor-empty:first-child::before]:content-[attr(data-placeholder)] [&_.ProseMirror_p.is-editor-empty:first-child::before]:pointer-events-none [&_.ProseMirror_p.is-editor-empty:first-child::before]:float-left [&_.ProseMirror_p.is-editor-empty:first-child::before]:h-0"
        aria-label="Article content editor"
        aria-multiline="true"
      />
    </div>
  )
}
