import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { api } from '@/lib/api/endpoints'
import { useConnection } from '@/lib/ConnectionStatus'
import { CopyableCommand } from '@/components/CopyableCommand'
import {
  Badge,

  EmptyState,
  ErrorCard,
  Meter,
  Mono,
  Panel,
  SeverityChip,
  Skeleton,
  SkeletonRows,
  StatStrip,
  StatTile,
} from '@/components/ui'

export function Overview() {
  const { state, health } = useConnection()

  const stats = useQuery({
    queryKey: ['stats'],
    queryFn: api.stats,
    enabled: state === 'online',
  })
  const services = useQuery({
    queryKey: ['services'],
    queryFn: api.services,
    enabled: state === 'online',
  })
  const advisories = useQuery({
    queryKey: ['advisories', 'critical', true],
    queryFn: () => api.advisories({ severity: 'critical', pageSize: 6 }),
    enabled: state === 'online',
  })

  if (state === 'connecting' || state === 'waking') {
    return <OverviewSkeleton waking={state === 'waking'} />
  }

  if (state === 'misconfigured' || state === 'offline') {
    return (
      <div className="mx-auto max-w-[440px] py-16 text-center">
        <h1 style={{ fontSize: 'var(--text-h2)', lineHeight: 'var(--leading-h2)' }}>
          {state === 'offline'
            ? "Can't reach the graph database."
            : "The API can't authenticate with the graph database."}
        </h1>
        <p
          className="mt-3 text-[var(--ink-700)]"
          style={{ fontSize: 'var(--text-sm)', lineHeight: 'var(--leading-sm)' }}
        >
          {state === 'offline'
            ? 'The status bar above is retrying automatically. Free-tier instances can sleep — opening the CognoDB console will wake it.'
            : 'This is a server configuration problem, not something retrying will fix.'}
        </p>
        {health?.detail && (
          <details className="mt-6 text-left">
            <summary
              className="cursor-pointer text-[var(--ink-600)]"
              style={{ fontSize: 'var(--text-xs)' }}
            >
              Technical detail
            </summary>
            <pre className="mt-2 overflow-x-auto rounded-[var(--radius-xs)] border border-[var(--ink-300)] bg-[var(--ink-100)] p-3 text-[var(--ink-700)]">
              {health.detail}
            </pre>
          </details>
        )}
      </div>
    )
  }

  const estate = stats.data?.data
  const isEmpty = estate !== undefined && estate.services === 0

  if (isEmpty) {
    return (
      <div className="mx-auto max-w-[520px] py-16">
        <p className="label">Graph connected</p>
        <h1
          className="mt-3"
          style={{
            fontSize: 'var(--text-h1)',
            lineHeight: 'var(--leading-h1)',
            letterSpacing: 'var(--tracking-h1)',
          }}
        >
          The graph is empty.
        </h1>
        <p
          className="prose mt-3 text-[var(--ink-700)]"
          style={{ fontSize: 'var(--text-sm)', lineHeight: 'var(--leading-sm)' }}
        >
          Understory is connected to CognoDB but no estate has been loaded. Run the seed
          script to build the demo estate.
        </p>
        <div className="mt-6">
          <CopyableCommand command="python -m app.seed --reset" />
          <p className="mt-2 text-[var(--ink-600)]" style={{ fontSize: 'var(--text-xs)' }}>
            Run from <Mono>server/</Mono>. Takes about 40 seconds and is safe to re-run.
          </p>
        </div>
      </div>
    )
  }

  const ranked = services.data?.data.items ?? []
  const worst = ranked[0]?.riskScore ?? 1

  return (
    <div>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h1
          style={{
            fontSize: 'var(--text-h1)',
            lineHeight: 'var(--leading-h1)',
            letterSpacing: 'var(--tracking-h1)',
          }}
        >
          Northwind Logistics
        </h1>
        {health?.latencyMs != null && (
          <span className="text-[var(--ink-600)]" style={{ fontSize: 'var(--text-xs)' }}>
            graph responding in {Math.round(health.latencyMs)} ms
          </span>
        )}
      </div>

      <div className="mt-4">
        {stats.isLoading ? (
          <StatSkeleton />
        ) : stats.isError ? (
          <ErrorCard message="Could not load estate statistics." onRetry={() => void stats.refetch()} />
        ) : estate ? (
          <StatStrip>
            <StatTile
              label="Services"
              value={estate.services}
              sub={`${estate.criticalServices} critical`}
            />
            <StatTile label="Packages" value={estate.packages} />
            <StatTile label="Versions" value={estate.versions.toLocaleString()} />
            <StatTile
              label="Advisories"
              value={estate.advisories}
              sub={`${estate.criticalAdvisories} critical`}
              tone="var(--sev-critical)"
            />
            <StatTile
              label="Relationships"
              value={estate.relationships.toLocaleString()}
            />
          </StatStrip>
        ) : null}
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Panel
          title="Needs attention"
          action={
            <Link
              to="/advisories?severity=critical"
              className="text-[var(--ink-600)] hover:text-[var(--ink-900)]"
              style={{ fontSize: 'var(--text-xs)' }}
            >
              view all →
            </Link>
          }
        >
          {advisories.isLoading && <SkeletonRows rows={5} />}
          {advisories.data?.data.items.length === 0 && (
            <EmptyState
              tone="positive"
              title="No critical advisory is open."
              body="Nothing in the estate currently carries a critical-severity finding."
            />
          )}
          <ul>
            {advisories.data?.data.items.slice(0, 5).map((row) => (
              <li key={row.id}>
                <Link
                  to={`/advisories/${row.id}`}
                  className="flex items-center gap-3 border-b border-[var(--ink-300)] px-4 py-2.5 last:border-b-0 hover:bg-[var(--ink-200)]"
                >
                  <SeverityChip severity={row.severity} />
                  <span className="min-w-0 flex-1">
                    <span
                      className="block truncate text-[var(--ink-900)]"
                      style={{ fontSize: 'var(--text-sm)' }}
                    >
                      {row.summary}
                    </span>
                    <Mono className="text-[var(--ink-600)]">{row.id}</Mono>
                  </span>
                  {row.exploitKnown && (
                    <span
                      className="shrink-0"
                      style={{ fontSize: 'var(--text-xs)', color: 'var(--sev-critical)' }}
                    >
                      ⚡
                    </span>
                  )}
                </Link>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel
          title="Most exposed services"
          action={
            <Link
              to="/services"
              className="text-[var(--ink-600)] hover:text-[var(--ink-900)]"
              style={{ fontSize: 'var(--text-xs)' }}
            >
              view all →
            </Link>
          }
        >
          {services.isLoading && <SkeletonRows rows={5} />}
          <ul>
            {ranked.slice(0, 5).map((row, index) => (
              <li key={row.serviceId}>
                <Link
                  to={`/services/${row.slug}`}
                  className="flex items-center gap-3 border-b border-[var(--ink-300)] px-4 py-2.5 last:border-b-0 hover:bg-[var(--ink-200)]"
                >
                  <span
                    className="w-4 shrink-0 text-right text-[var(--ink-600)]"
                    style={{ fontSize: 'var(--text-sm)' }}
                  >
                    {index + 1}
                  </span>
                  <span className="text-[var(--ink-900)]" style={{ fontSize: 'var(--text-sm)' }}>
                    {row.serviceName}
                  </span>
                  <Badge>{row.tier}</Badge>
                  <span className="ml-auto flex shrink-0 items-center gap-2">
                    <Meter value={row.riskScore} max={worst} />
                    <span
                      className="w-10 text-right text-[var(--ink-800)]"
                      style={{ fontSize: 'var(--text-sm)' }}
                    >
                      {row.riskScore.toFixed(1)}
                    </span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </Panel>
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-3">
        <LensCard
          to="/risk/maintainers"
          title="Bus factor"
          body="Single-maintainer packages without 2FA, inside critical closures."
        />
        <LensCard
          to="/risk/licenses"
          title="Licence contamination"
          body="Where copyleft enters, and which direct dependency let it in."
        />
        <LensCard
          to="/risk/choke-points"
          title="Choke points"
          body="Patch these first — they remove the most exposure per fix."
        />
      </div>
    </div>
  )
}

function LensCard({ to, title, body }: { to: string; title: string; body: string }) {
  return (
    <Link
      to={to}
      className="rounded-[var(--radius-md)] border border-[var(--ink-300)] bg-[var(--ink-100)] p-4 transition-colors duration-[var(--dur-fast)] hover:border-[var(--ink-400)] hover:bg-[var(--ink-200)]"
    >
      <p className="text-[var(--ink-900)]" style={{ fontSize: 'var(--text-h3)' }}>
        {title}
      </p>
      <p
        className="mt-1 text-[var(--ink-700)]"
        style={{ fontSize: 'var(--text-sm)', lineHeight: 'var(--leading-sm)' }}
      >
        {body}
      </p>
    </Link>
  )
}

function StatSkeleton() {
  return (
    <div className="grid grid-cols-2 gap-px overflow-hidden rounded-[var(--radius-md)] border border-[var(--ink-300)] bg-[var(--ink-300)] sm:grid-cols-3 lg:grid-cols-5">
      {Array.from({ length: 5 }, (_, index) => (
        <div key={index} className="bg-[var(--ink-100)] px-4 py-3">
          <Skeleton className="h-2.5 w-16" />
          <Skeleton className="mt-3 h-7 w-20" />
          <Skeleton className="mt-2 h-2.5 w-12" />
        </div>
      ))}
    </div>
  )
}

function OverviewSkeleton({ waking }: { waking: boolean }) {
  return (
    <div>
      <Skeleton className="h-8 w-64" />
      <div className="mt-4">
        <StatSkeleton />
      </div>
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Panel title="Needs attention">
          <SkeletonRows rows={5} />
        </Panel>
        <Panel title="Most exposed services">
          <SkeletonRows rows={5} />
        </Panel>
      </div>
      {waking && (
        <p
          className="mt-6 text-[var(--ink-600)]"
          style={{ fontSize: 'var(--text-sm)' }}
          role="status"
          aria-live="polite"
        >
          Waking the API. The first request after idle can take ~30 seconds on free hosting.
        </p>
      )}
    </div>
  )
}
