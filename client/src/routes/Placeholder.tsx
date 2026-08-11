/**
 * Scaffold marker for routes not yet built.
 *
 * Deliberately honest about what is missing and when it lands, rather than
 * a "coming soon" that tells you nothing. Every one of these is replaced in
 * Phases 3-5; if any survives to submission, that is a bug.
 */

import { Link, useLocation } from 'react-router-dom'

export function Placeholder({ title, phase }: { title: string; phase: string }) {
  const { pathname } = useLocation()
  const notFound = phase === ''

  return (
    <div className="mx-auto max-w-[440px] py-16 text-center">
      <p className="label">{notFound ? 'Not found' : 'Not built yet'}</p>
      <h1 className="mt-3 text-[length:var(--text-h2)] leading-[var(--leading-h2)]">{title}</h1>

      {notFound ? (
        <p className="mt-3 text-[length:var(--text-sm)] leading-[var(--leading-sm)] text-[var(--ink-700)]">
          Nothing is routed at{' '}
          <span className="font-[family-name:var(--font-mono)] text-[length:var(--text-mono-sm)] text-[var(--ink-800)]">
            {pathname}
          </span>
          .
        </p>
      ) : (
        <p className="mt-3 text-[length:var(--text-sm)] leading-[var(--leading-sm)] text-[var(--ink-700)]">
          This screen arrives in {phase}. The route, shell and connection handling are already
          in place.
        </p>
      )}

      <Link
        to="/"
        className="mt-6 inline-block rounded-[var(--radius-sm)] border border-[var(--ink-400)] bg-[var(--ink-100)] px-3 py-1.5 text-[length:var(--text-sm)] text-[var(--ink-800)] transition-colors duration-[var(--dur-fast)] hover:bg-[var(--ink-200)]"
      >
        Back to overview
      </Link>
    </div>
  )
}
