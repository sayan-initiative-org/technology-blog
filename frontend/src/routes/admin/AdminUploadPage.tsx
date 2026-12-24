import { useEffect } from 'react'
import { Download } from 'lucide-react'
import { DocumentUploader } from '@/components/admin/DocumentUploader'
import { adminTemplateDownloadUrl } from '@/lib/api'
import { useAuth } from '@/hooks/useAuth'

const TEMPLATE_FORMATS = [
  { format: 'md' as const, label: 'Markdown', ext: '.md' },
  { format: 'docx' as const, label: 'Word (DOCX)', ext: '.docx' },
  { format: 'pdf' as const, label: 'PDF', ext: '.pdf' },
]

export function AdminUploadPage() {
  const { token } = useAuth()

  useEffect(() => {
    document.title = 'Upload Document — Admin'
  }, [])

  function handleTemplateDownload(format: 'md' | 'docx' | 'pdf') {
    const url = adminTemplateDownloadUrl(format)
    const a = document.createElement('a')
    a.href = url
    a.setAttribute('download', `article-template.${format}`)
    // Pass the auth token via a fetch so the admin-gated endpoint is satisfied,
    // then trigger a blob download.
    void fetch(url, { headers: { Authorization: `Bearer ${token ?? ''}` } })
      .then((res) => res.blob())
      .then((blob) => {
        const objectUrl = URL.createObjectURL(blob)
        a.href = objectUrl
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        URL.revokeObjectURL(objectUrl)
      })
  }

  return (
    <main className="p-4 sm:p-6 lg:p-8">
      <h1 className="text-xl sm:text-2xl font-bold text-foreground mb-6 sm:mb-8">Upload Document</h1>

      <section aria-labelledby="templates-heading" className="mb-10 max-w-lg">
        <h2 id="templates-heading" className="text-base font-semibold text-foreground mb-1">
          Download a template
        </h2>
        <p className="text-sm text-muted-foreground mb-4">
          Write your article using one of these templates, then upload the file below.
        </p>
        <div className="flex flex-wrap gap-3">
          {TEMPLATE_FORMATS.map(({ format, label }) => (
            <button
              key={format}
              type="button"
              onClick={() => handleTemplateDownload(format)}
              className="inline-flex items-center gap-1.5 rounded-md border border-border px-4 py-2 text-sm font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              {label}
            </button>
          ))}
        </div>
      </section>

      <section aria-labelledby="upload-heading">
        <h2 id="upload-heading" className="text-base font-semibold text-foreground mb-4">
          Upload your document
        </h2>
        <DocumentUploader />
      </section>
    </main>
  )
}
