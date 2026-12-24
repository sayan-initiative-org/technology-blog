import { useEffect, useRef, useState, type DragEvent, type ChangeEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Download, Upload, FileText } from 'lucide-react'
import { cn } from '@/lib/utils'
import { contributorTemplateDownloadUrl, contributorUploadDocument, ApiError } from '@/lib/api'
import { useAuth } from '@/hooks/useAuth'

const TEMPLATE_FORMATS = [
  { format: 'md' as const, label: 'Markdown', ext: '.md' },
  { format: 'docx' as const, label: 'Word (DOCX)', ext: '.docx' },
  { format: 'pdf' as const, label: 'PDF', ext: '.pdf' },
]

const ACCEPTED_EXTENSIONS = ['.pdf', '.docx', '.md', '.html', '.htm']
const MAX_SIZE_BYTES = 25 * 1024 * 1024

function validateFile(file: File): string | null {
  const ext = `.${file.name.split('.').pop()?.toLowerCase() ?? ''}`
  if (!ACCEPTED_EXTENSIONS.includes(ext)) {
    return 'Only PDF, DOCX, Markdown, and HTML files are supported.'
  }
  if (file.size > MAX_SIZE_BYTES) {
    return 'File must be under 25 MB.'
  }
  return null
}

export function ContributorUploadPage() {
  const { token } = useAuth()
  const navigate = useNavigate()

  const [dragging, setDragging] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [progress, setProgress] = useState<number | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    document.title = 'Upload Article — Contributor'
  }, [])

  function handleTemplateDownload(format: 'md' | 'docx' | 'pdf') {
    const url = contributorTemplateDownloadUrl(format)
    const a = document.createElement('a')
    a.href = url
    a.setAttribute('download', `article-template.${format}`)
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

  function handleFile(file: File) {
    setValidationError(null)
    setUploadError(null)
    const err = validateFile(file)
    if (err) {
      setValidationError(err)
      return
    }
    setSelectedFile(file)
    void startUpload(file)
  }

  async function startUpload(file: File) {
    setProgress(0)
    setUploadError(null)
    try {
      const result = await contributorUploadDocument(file, (pct) => setProgress(pct))
      void navigate(`/contributor/articles/${result.draft_id}/edit`)
    } catch (err) {
      setProgress(null)
      if (err instanceof ApiError) {
        setUploadError(`Transformation failed — ${err.message}. Try exporting a fresh copy.`)
      } else {
        setUploadError('Transformation failed — the file may be corrupted or unsupported. Try exporting a fresh copy.')
      }
    }
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  function handleInputChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (file) handleFile(file)
  }

  const isUploading = progress !== null

  return (
    <main className="p-4 sm:p-6 lg:p-8">
      <h1 className="text-xl sm:text-2xl font-bold text-foreground mb-6 sm:mb-8">Upload Article</h1>

      <section aria-labelledby="templates-heading" className="mb-10 max-w-lg">
        <h2 id="templates-heading" className="text-base font-semibold text-foreground mb-1">
          Download a template
        </h2>
        <p className="text-sm text-muted-foreground mb-4">
          Write your article using one of these templates, then upload it below.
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
          Upload your article
        </h2>

        <div className="max-w-lg">
          <div
            role="region"
            aria-label="Article upload area"
            onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => !isUploading && inputRef.current?.click()}
            className={cn(
              'flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-12 text-center transition-colors',
              isUploading ? 'cursor-default bg-muted' : 'cursor-pointer hover:border-primary hover:bg-accent',
              dragging ? 'border-primary bg-accent' : 'border-border',
            )}
          >
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,.docx,.md,.html,.htm"
              className="sr-only"
              aria-label="Upload article file"
              onChange={handleInputChange}
              disabled={isUploading}
            />

            {isUploading ? (
              <div className="w-full space-y-3">
                <div className="flex items-center justify-center gap-2 text-muted-foreground">
                  <div className="h-5 w-5 animate-spin rounded-full border-2 border-muted-foreground border-t-foreground" aria-hidden="true" />
                  <span className="text-sm">Transforming document...</span>
                </div>
                <div
                  role="progressbar"
                  aria-valuenow={progress ?? 0}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-label={`Upload progress: ${progress ?? 0}%`}
                  className="h-2 w-full rounded-full bg-muted overflow-hidden"
                >
                  <div
                    className="h-full bg-primary transition-all duration-300"
                    style={{ width: `${progress ?? 0}%` }}
                  />
                </div>
                <p className="text-xs text-muted-foreground" aria-live="polite" aria-atomic="true">
                  {progress ?? 0}% uploaded
                </p>
              </div>
            ) : (
              <>
                {selectedFile ? (
                  <FileText className="h-10 w-10 text-muted-foreground mb-3" aria-hidden="true" />
                ) : (
                  <Upload className="h-10 w-10 text-muted-foreground mb-3" aria-hidden="true" />
                )}
                <p className="text-sm font-medium text-foreground">
                  {selectedFile ? selectedFile.name : 'Drag & drop or click to upload'}
                </p>
                <p className="mt-1 text-xs text-muted-foreground">PDF, DOCX, Markdown, or HTML — max 25 MB</p>
              </>
            )}
          </div>

          {validationError && (
            <p role="alert" className="mt-3 text-sm text-destructive">
              {validationError}
            </p>
          )}

          {uploadError && (
            <div className="mt-3 space-y-2" role="alert">
              <p className="text-sm text-destructive">{uploadError}</p>
              {selectedFile && (
                <button
                  type="button"
                  onClick={() => selectedFile && void startUpload(selectedFile)}
                  className="rounded-md border border-border px-3 py-1.5 text-sm font-medium text-foreground hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                >
                  Retry
                </button>
              )}
            </div>
          )}
        </div>
      </section>
    </main>
  )
}
