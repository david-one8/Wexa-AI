import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import type { Severity, ServiceTier } from '@/lib/api/types'

export function Label({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <p className={`label ${className}`}>{children}</p>
}

const SEVERITY_STYLE: Record<Severity | 'none', { fg: string; bg: string; filled: boolean }> = {
  critical: { fg: 'var(--sev-critical)', bg: 'var(--sev-critical-bg)', filled: true },
  high: { fg: 'var(--sev-high)', bg: 'var(--sev-high-bg)', filled: true },
  moderate: { fg: 'var(--sev-moderate)', bg: 'var(--sev-moderate-bg)', filled: false },
  low: { fg: 'var(--sev-low)', bg: 'var(--sev-low-bg)', filled: false },
  none: { fg: 'var(--sev-none)', bg: 'var(--sev-none-bg)', filled: false },
}

/** Hue, glyph and word together — never colour alone. Survives greyscale,
 *  red-green deficiency, and a screenshot pasted into a Slack thread. */
export function SeverityChip({
  severity,
  label,
}: {
  severity: Severity | 'none'
  label?: string
}) {
  const style = SEVERITY_STYLE[severity]
  return (
    <span
      className="inline-flex h-5 shrink-0 items-center gap-1.5 rounded-[var(--radius-xs)] px-2"
      style={{ background: style.bg, color: style.fg }}
    >
      <span aria-hidden="true" className="text-[8px] leading-none">
        {style.filled ? '●' : '○'}
      </span>
      <span
        className="font-semibold uppercase"
        style={{
          fontSize: 'var(--text-label)',
          letterSpacing: 'var(--tracking-label)',
        }}
      >
        {label ?? severity}
      </span>
    </span>
  )
}

/** Org metadata is deliberately colourless so it never competes with severity. */
export function Badge({ children, mono = false }: { children: ReactNode; mono?: boolean }) {
  return (
    <span
      className={`inline-flex h-5 shrink-0 items-center rounded-[var(--radius-xs)] bg-[var(--ink-200)] px-1.5 text-[var(--ink-700)] ${
        mono ? 'font-[family-name:var(--font-mono)]' : 'font-semibold uppercase'
      }`}
      style={{
        fontSize: mono ? 'var(--text-mono-sm)' : 'var(--text-label)',
        letterSpacing: mono ? 0 : 'var(--tracking-label)',
      }}
    >
      {children}
    </span>
  )
}

export function TierBadge({ tier }: { tier: ServiceTier }) {
  return <Badge>{tier}</Badge>
}

/** Identifiers are monospaced everywhere: one character decides whether you
 *  are exposed, and a proportional face hides that. */
export function Mono({ children, className = '' }: { children: ReactNode; className?: string }) {
  return (
    <span
      className={`font-[family-name:var(--font-mono)] ${className}`}
      style={{ fontSize: 'var(--text-mono)' }}
    >
      {children}
    </span>
  )
}

export function StatStrip({ children }: { children: ReactNode }) {
  return (
    <div className="grid grid-cols-2 gap-px overflow-hidden rounded-[var(--radius-md)] border border-[var(--ink-300)] bg-[var(--ink-300)] sm:grid-cols-3 lg:grid-cols-5">
      {children}
    </div>
  )
}

export function StatTile({
  label,
  value,
  sub,
  tone,
}: {
  label: string
  value: ReactNode
  sub?: ReactNode
  tone?: string
}) {
  return (
    <div className="bg-[var(--ink-100)] px-4 py-3">
      <p className="label">{label}</p>
      <p
        className="mt-1.5 font-[family-name:var(--font-display)] font-semibold"
        style={{
          fontSize: 'var(--text-display)',
          lineHeight: 'var(--leading-display)',
          letterSpacing: 'var(--tracking-display)',
          color: tone ?? 'var(--ink-900)',
        }}
      >
        {value}
      </p>
      {sub && (
        <p className="mt-0.5 text-[var(--ink-600)]" style={{ fontSize: 'var(--text-xs)' }}>
          {sub}
        </p>
      )}
    </div>
  )
}

export function Panel({
  title,
  action,
  children,
  className = '',
}: {
  title?: string
  action?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <section
      className={`overflow-hidden rounded-[var(--radius-md)] border border-[var(--ink-300)] bg-[var(--ink-100)] ${className}`}
    >
      {title && (
        <header className="flex h-9 items-center justify-between border-b border-[var(--ink-300)] px-4">
          <p className="label">{title}</p>
          {action}
        </header>
      )}
      {children}
    </section>
  )
}

export function Button({
  children,
  onClick,
  variant = 'secondary',
  size = 'md',
  disabled,
  type = 'button',
}: {
  children: ReactNode
  onClick?: () => void
  variant?: 'primary' | 'secondary' | 'ghost'
  size?: 'sm' | 'md'
  disabled?: boolean
  type?: 'button' | 'submit'
}) {
  const base =
    'inline-flex shrink-0 items-center gap-1.5 rounded-[var(--radius-sm)] font-medium transition-colors duration-[var(--dur-fast)] disabled:cursor-not-allowed disabled:opacity-40'
  const sizing = size === 'sm' ? 'h-7 px-2.5' : 'h-8 px-3'
  const variants = {
    // text-[var(--on-accent)], not text-white: Tailwind's palette is deleted,
    // so `text-white` resolved to nothing and inherited --ink-800 at 2.47:1.
    primary:
      'bg-[var(--accent)] text-[var(--on-accent)] hover:bg-[var(--accent-hover)]',
    secondary:
      'border border-[var(--ink-400)] bg-[var(--ink-100)] text-[var(--ink-800)] hover:bg-[var(--ink-200)]',
    ghost: 'text-[var(--ink-700)] hover:bg-[var(--ink-200)] hover:text-[var(--ink-900)]',
  }
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`${base} ${sizing} ${variants[variant]}`}
      style={{ fontSize: 'var(--text-sm)' }}
    >
      {children}
    </button>
  )
}

export function Skeleton({ className = '' }: { className?: string }) {
  return <div className={`skeleton ${className}`} />
}

export function SkeletonRows({ rows = 5, height = 44 }: { rows?: number; height?: number }) {
  return (
    <div>
      {Array.from({ length: rows }, (_, index) => (
        <div
          key={index}
          className="flex items-center gap-3 border-b border-[var(--ink-300)] px-4 last:border-b-0"
          style={{ height }}
        >
          <Skeleton className="h-3 w-40" />
          <Skeleton className="ml-auto h-3 w-16" />
        </div>
      ))}
    </div>
  )
}

/** Every empty state names what is empty, why, and what to do next.
 *  In a security tool a bare "no data" is indistinguishable from a failure. */
export function EmptyState({
  title,
  body,
  action,
  tone = 'neutral',
}: {
  title: string
  body?: ReactNode
  action?: ReactNode
  tone?: 'neutral' | 'positive'
}) {
  return (
    <div className="mx-auto max-w-[440px] px-6 py-14 text-center">
      {tone === 'positive' && (
        <p className="mb-3 text-[var(--sev-none)]" aria-hidden="true">
          ✓
        </p>
      )}
      <h3
        style={{ fontSize: 'var(--text-h3)', lineHeight: 'var(--leading-h3)' }}
        className="text-[var(--ink-900)]"
      >
        {title}
      </h3>
      {body && (
        <p
          className="mt-2 text-[var(--ink-700)]"
          style={{ fontSize: 'var(--text-sm)', lineHeight: 'var(--leading-sm)' }}
        >
          {body}
        </p>
      )}
      {action && <div className="mt-5 flex justify-center">{action}</div>}
    </div>
  )
}

export function ErrorCard({
  message,
  detail,
  requestId,
  onRetry,
}: {
  message: string
  detail?: string | null
  requestId?: string
  onRetry?: () => void
}) {
  return (
    <div
      className="rounded-[var(--radius-md)] border p-4"
      style={{ borderColor: 'var(--sev-critical)', background: 'var(--sev-critical-bg)' }}
    >
      <p className="text-[var(--ink-900)]" style={{ fontSize: 'var(--text-h3)' }}>
        {message}
      </p>
      {onRetry && (
        <div className="mt-3">
          <Button onClick={onRetry} size="sm">
            Retry
          </Button>
        </div>
      )}
      {detail && (
        <details className="mt-3">
          <summary
            className="cursor-pointer text-[var(--ink-600)]"
            style={{ fontSize: 'var(--text-xs)' }}
          >
            Technical detail
          </summary>
          <pre className="mt-2 overflow-x-auto rounded-[var(--radius-xs)] border border-[var(--ink-300)] bg-[var(--ink-100)] p-2 text-[var(--ink-700)]">
            {detail}
          </pre>
        </details>
      )}
      {requestId && (
        <p className="mt-2 text-[var(--ink-600)]" style={{ fontSize: 'var(--text-xs)' }}>
          Request <Mono>{requestId}</Mono>
        </p>
      )}
    </div>
  )
}

export function EntityLink({
  to,
  children,
  className = '',
}: {
  to: string
  children: ReactNode
  className?: string
}) {
  return (
    <Link
      to={to}
      className={`underline decoration-[var(--ink-500)] decoration-dotted underline-offset-2 transition-colors duration-[var(--dur-fast)] hover:decoration-[var(--accent)] hover:text-[var(--ink-900)] ${className}`}
    >
      {children}
    </Link>
  )
}

export function Meter({ value, max, tone }: { value: number; max: number; tone?: string }) {
  const pct = max > 0 ? Math.max(2, Math.min(100, (value / max) * 100)) : 0
  return (
    <span className="inline-block h-1 w-16 rounded-[var(--radius-full)] bg-[var(--ink-300)] align-middle">
      <span
        className="block h-1 rounded-[var(--radius-full)]"
        style={{ width: `${pct}%`, background: tone ?? 'var(--accent)' }}
      />
    </span>
  )
}
