import { useRef, useState, type DragEvent, type ChangeEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Upload, FileText } from 'lucide-react'
import { cn } from '@/lib/utils'
import { adminUploadDocument, ApiError } from '@/lib/api'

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

export function DocumentUploader() {
  const [dragging, setDragging] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [progress, setProgress] = useState<number | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()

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
      const result = await adminUploadDocument(file, (pct) => setProgress(pct))
      void navigate(`/admin/articles/${result.draft_id}/edit`)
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
    <div className="max-w-lg mx-auto">
      <div
        role="region"
        aria-label="Document upload area"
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
          aria-label="Upload document file"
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
  )
}
