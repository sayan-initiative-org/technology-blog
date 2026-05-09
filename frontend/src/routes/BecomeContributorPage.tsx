import { useEffect, useId, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { contributorSignup, type ContributorSignupPayload, ApiError } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'

interface FieldErrors {
  name?: string
  email?: string
  bio?: string
  reason?: string
  links?: string
  sample_url?: string
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const HTTPS_URL_RE = /^https:\/\/.+/

function validateForm(form: {
  name: string
  email: string
  bio: string
  reason: string
  links: string
  sample_url: string
}): FieldErrors {
  const errs: FieldErrors = {}
  if (!form.name.trim()) errs.name = 'Full name is required.'
  else if (form.name.trim().length < 2) errs.name = 'Name must be at least 2 characters.'
  else if (form.name.trim().length > 100) errs.name = 'Name must be at most 100 characters.'

  if (!form.email.trim()) errs.email = 'Email is required.'
  else if (!EMAIL_RE.test(form.email.trim())) errs.email = 'Please enter a valid email address.'

  if (!form.bio.trim()) errs.bio = 'Bio is required.'
  else if (form.bio.trim().length < 50) errs.bio = `Bio must be at least 50 characters (${form.bio.trim().length}/50).`

  if (!form.reason.trim()) errs.reason = 'This field is required.'
  else if (form.reason.trim().length < 50) errs.reason = `Must be at least 50 characters (${form.reason.trim().length}/50).`

  const rawLinks = form.links.split('\n').map((l) => l.trim()).filter(Boolean)
  if (rawLinks.length > 3) {
    errs.links = 'Please provide at most 3 links, one per line.'
  } else if (rawLinks.some((l) => !HTTPS_URL_RE.test(l))) {
    errs.links = 'All links must be valid https:// URLs.'
  }

  if (form.sample_url.trim() && !HTTPS_URL_RE.test(form.sample_url.trim())) {
    errs.sample_url = 'Must be a valid https:// URL.'
  }

  return errs
}

export function BecomeContributorPage() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    name: '',
    email: '',
    bio: '',
    reason: '',
    links: '',
    sample_url: '',
  })
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [globalError, setGlobalError] = useState<string | null>(null)
  const [rateLimited, setRateLimited] = useState(false)
  const [liveMsg, setLiveMsg] = useState('')

  // Refs for each field — used to focus the first invalid field on submit
  const nameRef = useRef<HTMLInputElement>(null)
  const emailRef = useRef<HTMLInputElement>(null)
  const bioRef = useRef<HTMLTextAreaElement>(null)
  const reasonRef = useRef<HTMLTextAreaElement>(null)
  const linksRef = useRef<HTMLTextAreaElement>(null)
  const sampleUrlRef = useRef<HTMLInputElement>(null)

  const nameErrorId = useId()
  const emailErrorId = useId()
  const bioErrorId = useId()
  const reasonErrorId = useId()
  const linksErrorId = useId()
  const sampleUrlErrorId = useId()

  useEffect(() => {
    document.title = 'Become a Contributor'
  }, [])

  const mutation = useMutation({
    mutationFn: (payload: ContributorSignupPayload) => contributorSignup(payload),
    onSuccess: () => {
      navigate('/become-contributor/success')
    },
    onError: (err) => {
      if (err instanceof ApiError) {
        if (err.status === 429) {
          setRateLimited(true)
          setGlobalError('Too many applications from this device — please try again later.')
        } else if (err.status === 409) {
          // message already has the contextual text from the server
          setGlobalError(err.message)
        } else {
          setGlobalError(err.message || 'Something went wrong — please try again.')
        }
      } else {
        setGlobalError('Something went wrong — please try again.')
      }
      setLiveMsg('Submission failed. Please review the errors below.')
    },
  })

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setGlobalError(null)
    setLiveMsg('')

    const errs = validateForm(form)
    setFieldErrors(errs)

    const firstErrKey = (Object.keys(errs) as (keyof FieldErrors)[]).find((k) => errs[k])
    if (firstErrKey) {
      const refMap: Record<keyof FieldErrors, React.RefObject<HTMLInputElement | HTMLTextAreaElement | null>> = {
        name: nameRef,
        email: emailRef,
        bio: bioRef,
        reason: reasonRef,
        links: linksRef,
        sample_url: sampleUrlRef,
      }
      refMap[firstErrKey]?.current?.focus()
      setLiveMsg('Please fix the errors in the form before submitting.')
      return
    }

    const rawLinks = form.links.split('\n').map((l) => l.trim()).filter(Boolean).slice(0, 3)
    mutation.mutate({
      name: form.name.trim(),
      email: form.email.trim(),
      bio: form.bio.trim(),
      reason: form.reason.trim(),
      links: rawLinks,
      sample_url: form.sample_url.trim() || undefined,
    })
  }

  function clearFieldError(field: keyof FieldErrors) {
    if (fieldErrors[field]) {
      setFieldErrors((prev) => ({ ...prev, [field]: undefined }))
    }
  }

  return (
    <main className="min-h-screen bg-background py-16 px-4">
      <div aria-live="polite" aria-atomic="true" className="sr-only">{liveMsg}</div>

      <div className="mx-auto max-w-2xl">
        <header className="mb-10">
          <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground mb-2">
            Curated publication
          </p>
          <h1 className="text-3xl font-bold text-foreground mb-3">Become a contributor</h1>
          <p className="text-muted-foreground">
            Every piece on this blog is read by an editor before it goes live. We accept a small
            number of contributors whose voice and work align with the publication's focus. Tell
            us about yourself.
          </p>
        </header>

        <form onSubmit={handleSubmit} className="space-y-6" noValidate aria-label="Contributor application">
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
            {/* Name */}
            <div>
              <label htmlFor="name" className="block text-sm font-medium text-foreground mb-1">
                Full name <span aria-hidden="true" className="text-destructive">*</span>
              </label>
              <input
                id="name"
                ref={nameRef}
                type="text"
                required
                maxLength={100}
                autoComplete="name"
                aria-describedby={fieldErrors.name ? nameErrorId : undefined}
                aria-invalid={!!fieldErrors.name}
                className={`w-full rounded-md border bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring ${
                  fieldErrors.name ? 'border-destructive' : 'border-border'
                }`}
                value={form.name}
                onChange={(e) => { setForm({ ...form, name: e.target.value }); clearFieldError('name') }}
              />
              {fieldErrors.name && (
                <p id={nameErrorId} role="alert" className="mt-1 text-xs text-destructive">{fieldErrors.name}</p>
              )}
            </div>

            {/* Email */}
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-foreground mb-1">
                Email <span aria-hidden="true" className="text-destructive">*</span>
              </label>
              <input
                id="email"
                ref={emailRef}
                type="email"
                required
                maxLength={254}
                autoComplete="email"
                aria-describedby={fieldErrors.email ? emailErrorId : undefined}
                aria-invalid={!!fieldErrors.email}
                className={`w-full rounded-md border bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring ${
                  fieldErrors.email ? 'border-destructive' : 'border-border'
                }`}
                value={form.email}
                onChange={(e) => { setForm({ ...form, email: e.target.value }); clearFieldError('email') }}
              />
              {fieldErrors.email && (
                <p id={emailErrorId} role="alert" className="mt-1 text-xs text-destructive">{fieldErrors.email}</p>
              )}
            </div>
          </div>

          {/* Bio */}
          <div>
            <label htmlFor="bio" className="block text-sm font-medium text-foreground mb-1">
              Bio <span aria-hidden="true" className="text-destructive">*</span>
              <span className="ml-2 text-xs text-muted-foreground font-normal">(50–500 characters)</span>
            </label>
            <Textarea
              id="bio"
              ref={bioRef}
              required
              minLength={50}
              maxLength={500}
              rows={4}
              placeholder="Who are you? What do you do? What do you write about?"
              className={`resize-none ${fieldErrors.bio ? 'border-destructive' : ''}`}
              aria-describedby={fieldErrors.bio ? bioErrorId : undefined}
              aria-invalid={!!fieldErrors.bio}
              value={form.bio}
              onChange={(e) => { setForm({ ...form, bio: e.target.value }); clearFieldError('bio') }}
            />
            <div className="mt-1 flex justify-between items-start gap-2">
              {fieldErrors.bio
                ? <p id={bioErrorId} role="alert" className="text-xs text-destructive">{fieldErrors.bio}</p>
                : <span />
              }
              <p className="text-xs text-muted-foreground shrink-0">{form.bio.length}/500</p>
            </div>
          </div>

          {/* Reason */}
          <div>
            <label htmlFor="reason" className="block text-sm font-medium text-foreground mb-1">
              Why do you want to contribute? <span aria-hidden="true" className="text-destructive">*</span>
              <span className="ml-2 text-xs text-muted-foreground font-normal">(50–1000 characters)</span>
            </label>
            <Textarea
              id="reason"
              ref={reasonRef}
              required
              minLength={50}
              maxLength={1000}
              rows={5}
              placeholder="What would you write about? Why this publication over others?"
              className={`resize-none ${fieldErrors.reason ? 'border-destructive' : ''}`}
              aria-describedby={fieldErrors.reason ? reasonErrorId : undefined}
              aria-invalid={!!fieldErrors.reason}
              value={form.reason}
              onChange={(e) => { setForm({ ...form, reason: e.target.value }); clearFieldError('reason') }}
            />
            <div className="mt-1 flex justify-between items-start gap-2">
              {fieldErrors.reason
                ? <p id={reasonErrorId} role="alert" className="text-xs text-destructive">{fieldErrors.reason}</p>
                : <span />
              }
              <p className="text-xs text-muted-foreground shrink-0">{form.reason.length}/1000</p>
            </div>
          </div>

          {/* Links */}
          <div>
            <label htmlFor="links" className="block text-sm font-medium text-foreground mb-1">
              Links to existing work
              <span className="ml-2 text-xs text-muted-foreground font-normal">(optional — up to 3 https:// URLs, one per line)</span>
            </label>
            <Textarea
              id="links"
              ref={linksRef}
              rows={3}
              placeholder={"https://dev.to/yourprofile\nhttps://yourpersonalblog.com"}
              className={`resize-none font-mono text-xs ${fieldErrors.links ? 'border-destructive' : ''}`}
              aria-describedby={fieldErrors.links ? linksErrorId : undefined}
              aria-invalid={!!fieldErrors.links}
              value={form.links}
              onChange={(e) => { setForm({ ...form, links: e.target.value }); clearFieldError('links') }}
            />
            {fieldErrors.links && (
              <p id={linksErrorId} role="alert" className="mt-1 text-xs text-destructive">{fieldErrors.links}</p>
            )}
          </div>

          {/* Sample URL */}
          <div>
            <label htmlFor="sample_url" className="block text-sm font-medium text-foreground mb-1">
              Sample / portfolio URL
              <span className="ml-2 text-xs text-muted-foreground font-normal">(optional)</span>
            </label>
            <input
              id="sample_url"
              ref={sampleUrlRef}
              type="url"
              maxLength={2048}
              placeholder="https://example.com/my-best-article"
              aria-describedby={fieldErrors.sample_url ? sampleUrlErrorId : undefined}
              aria-invalid={!!fieldErrors.sample_url}
              className={`w-full rounded-md border bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring ${
                fieldErrors.sample_url ? 'border-destructive' : 'border-border'
              }`}
              value={form.sample_url}
              onChange={(e) => { setForm({ ...form, sample_url: e.target.value }); clearFieldError('sample_url') }}
            />
            {fieldErrors.sample_url && (
              <p id={sampleUrlErrorId} role="alert" className="mt-1 text-xs text-destructive">{fieldErrors.sample_url}</p>
            )}
          </div>

          {globalError && (
            <div role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
              {globalError}
            </div>
          )}

          <Button
            type="submit"
            className="w-full"
            disabled={mutation.isPending || rateLimited}
            aria-busy={mutation.isPending}
          >
            {mutation.isPending ? 'Submitting…' : 'Submit application'}
          </Button>

          <p className="text-xs text-center text-muted-foreground">
            Fields marked <span aria-hidden="true" className="text-destructive">*</span> are required.
          </p>

          <p className="text-sm text-center text-muted-foreground">
            Already have an account?{' '}
            <Link to="/login" className="font-medium text-foreground underline-offset-4 hover:underline">
              Sign in
            </Link>
          </p>
        </form>
      </div>
    </main>
  )
}
