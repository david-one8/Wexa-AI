/**
 * Connection status bar.
 *
 * Sits BELOW the nav and PUSHES content down — it never overlays. Covering
 * the answer during an outage is a second failure on top of the first.
 *
 * See docs/Design.md §6.8 and docs/Rules.md §6.3
 */

import { useConnection } from '@/lib/ConnectionStatus'

export function StatusBar() {
  const { state, retryInSeconds, retryNow, lastConnectedAt } = useConnection()

  if (state === 'online' || state === 'connecting') return null

  if (state === 'waking') {
    return (
      <Bar tone="neutral">
        <Dot className="animate-none bg-[var(--ink-600)]" />
        <span>
          Waking the API. The first request after idle can take ~30 seconds on free hosting.
        </span>
      </Bar>
    )
  }

  if (state === 'misconfigured') {
    return (
      <Bar tone="critical">
        <Dot className="bg-[var(--sev-critical)]" />
        <span>
          The API can&rsquo;t authenticate with the graph database. This is a server
          configuration problem — retrying won&rsquo;t help.
        </span>
      </Bar>
    )
  }

  return (
    <Bar tone="critical">
      <Dot className="bg-[var(--sev-critical)]" />
      <span>
        Can&rsquo;t reach the graph database.
        {retryInSeconds !== null ? ` Retrying in ${retryInSeconds}s.` : ' Retrying…'}
        {lastConnectedAt && (
          <span className="text-[var(--ink-600)]">
            {' '}
            Showing data from{' '}
            {lastConnectedAt.toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit',
            })}
            .
          </span>
        )}
      </span>
      <button
        type="button"
        onClick={retryNow}
        className="ml-auto rounded-[var(--radius-sm)] border border-[var(--ink-400)] bg-[var(--ink-100)] px-3 py-1 text-[length:var(--text-sm)] text-[var(--ink-800)] transition-colors duration-[var(--dur-fast)] hover:bg-[var(--ink-200)]"
      >
        Retry now
      </button>
    </Bar>
  )
}

function Bar({ tone, children }: { tone: 'critical' | 'neutral'; children: React.ReactNode }) {
  return (
    <div
      role="status"
      aria-live="assertive"
      className="flex items-center gap-3 border-b px-6 py-2.5 text-[length:var(--text-sm)]"
      style={{
        zIndex: 'var(--z-statusbar)',
        background: tone === 'critical' ? 'var(--sev-critical-bg)' : 'var(--ink-100)',
        borderColor: tone === 'critical' ? 'var(--sev-critical)' : 'var(--ink-300)',
        color: 'var(--ink-800)',
      }}
    >
      {children}
    </div>
  )
}

function Dot({ className }: { className: string }) {
  return <span className={`size-1.5 shrink-0 rounded-[var(--radius-full)] ${className}`} />
}
