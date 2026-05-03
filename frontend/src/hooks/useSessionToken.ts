const TOKEN_KEY = 'session_token'
const EXPIRY_KEY = 'session_token_expiry'
const THIRTY_DAYS_MS = 30 * 24 * 60 * 60 * 1000

export function useSessionToken(): string {
  const storedToken = localStorage.getItem(TOKEN_KEY)
  const storedExpiry = localStorage.getItem(EXPIRY_KEY)

  const isExpired =
    storedExpiry === null || Date.now() > parseInt(storedExpiry, 10)

  if (storedToken !== null && !isExpired) {
    return storedToken
  }

  const newToken = crypto.randomUUID()
  const newExpiry = (Date.now() + THIRTY_DAYS_MS).toString()
  localStorage.setItem(TOKEN_KEY, newToken)
  localStorage.setItem(EXPIRY_KEY, newExpiry)
  return newToken
}
