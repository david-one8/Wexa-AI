/**
 * Route-level error boundary.
 *
 * A crash in the graph canvas must not blank the page that contains the
 * actual answer. Nav stays functional. See docs/Rules.md §6.6
 */

import { isRouteErrorResponse, useNavigate, useRouteError } from 'react-router-dom'

export function RouteError() {
  const error = useRouteError()
  const navigate = useNavigate()

  const message = isRouteErrorResponse(error)
    ? `${error.status} ${error.statusText}`
    : error instanceof Error
      ? error.message
      : 'An unexpected error occurred.'

  return (
    <div className="mx-auto flex min-h-[60vh] w-full max-w-[var(--content-max)] flex-col items-center justify-center px-6 text-center">
      <div className="max-w-[420px]">
        <h1 className="text-[length:var(--text-h2)] leading-[var(--leading-h2)] text-[var(--ink-900)]">
          This view failed to render.
        </h1>
        <p className="mt-2 text-[length:var(--text-sm)] leading-[var(--leading-sm)] text-[var(--ink-700)]">
          The rest of the application is still working — you can navigate away and come back.
        </p>

        <div className="mt-6 flex items-center justify-center gap-3">
          <button
            type="button"
            onClick={() => navigate(0)}
            className="rounded-[var(--radius-sm)] bg-[var(--accent)] px-3 py-1.5 text-[length:var(--text-sm)] font-medium text-[var(--ink-900)] transition-colors duration-[var(--dur-fast)] hover:bg-[var(--accent-hover)]"
          >
            Reload this view
          </button>
          <button
            type="button"
            onClick={() => void navigate('/')}
            className="rounded-[var(--radius-sm)] border border-[var(--ink-400)] bg-[var(--ink-100)] px-3 py-1.5 text-[length:var(--text-sm)] text-[var(--ink-800)] transition-colors duration-[var(--dur-fast)] hover:bg-[var(--ink-200)]"
          >
            Go to overview
          </button>
        </div>

        <details className="mt-6 text-left">
          <summary className="cursor-pointer text-[length:var(--text-xs)] text-[var(--ink-600)]">
            Technical detail
          </summary>
          <pre className="mt-2 overflow-x-auto rounded-[var(--radius-xs)] border border-[var(--ink-300)] bg-[var(--ink-100)] p-3 text-[length:var(--text-mono-sm)] text-[var(--ink-700)]">
            {message}
          </pre>
        </details>
      </div>
    </div>
  )
}
