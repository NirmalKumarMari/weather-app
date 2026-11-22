// Small shared UI states: loading, errors, offline.
import type { ApiError } from '../api/client'

export function Spinner({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="spinner" role="status" aria-live="polite">
      <span className="spinner-dot" aria-hidden="true" />
      {label}
    </div>
  )
}

const ERROR_HINTS: Record<string, { icon: string; title: string }> = {
  LOCATION_NOT_FOUND: { icon: '🧭', title: 'Location not found' },
  INVALID_DATE_RANGE: { icon: '📅', title: 'Check your dates' },
  VALIDATION_ERROR: { icon: '✏️', title: 'Check your input' },
  UPSTREAM_TIMEOUT: { icon: '⏱️', title: 'Weather service is slow' },
  UPSTREAM_ERROR: { icon: '🛰️', title: 'Weather service problem' },
  UPSTREAM_RATE_LIMITED: { icon: '🚦', title: 'Too many requests' },
  NETWORK_ERROR: { icon: '🔌', title: "Can't reach the server" },
  OFFLINE: { icon: '📴', title: "You're offline" },
  TIMEOUT: { icon: '⏱️', title: 'Request timed out' },
  RECORD_NOT_FOUND: { icon: '🗂️', title: 'Record not found' },
}

export function ErrorBanner({ error, onRetry, onDismiss }: { error: ApiError | Error | null; onRetry?: () => void; onDismiss?: () => void }) {
  if (!error) return null
  const code = (error as ApiError).code ?? 'ERROR'
  const hint = ERROR_HINTS[code] ?? { icon: '⚠️', title: 'Something went wrong' }
  return (
    <div className="error-banner" role="alert">
      <span className="error-icon" aria-hidden="true">{hint.icon}</span>
      <div className="error-text">
        <strong>{hint.title}</strong>
        <p>{error.message}</p>
      </div>
      <div className="error-actions">
        {onRetry && <button className="btn small" onClick={onRetry}>Retry</button>}
        {onDismiss && <button className="btn small ghost" onClick={onDismiss} aria-label="Dismiss">✕</button>}
      </div>
    </div>
  )
}

export function OfflineBanner() {
  return <div className="offline-banner" role="status">📴 You're offline. Showing the last data loaded; new searches will work once you reconnect.</div>
}
