import { Link, useParams, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { api } from '@/lib/api/endpoints'
import type { ApiError } from '@/lib/api/client'
import {
  Badge,
  Button,
  EmptyState,
  ErrorCard,
  Mono,
  Panel,
  SeverityChip,
  Skeleton,
  SkeletonRows,
  StatStrip,
  StatTile,
} from '@/components/ui'

export function Packages() {
  const [params, setParams] = useSearchParams()
  const q = params.get('q') ?? ''

  const query = useQuery({
    queryKey: ['packages', q],
    queryFn: () => api.packages({ q: q || undefined, pageSize: 60 }),
  })

  return (
    <div>
      <h1
        style={{
          fontSize: 'var(--text-h1)',
          lineHeight: 'var(--leading-h1)',
          letterSpacing: 'var(--tracking-h1)',
        }}
      >
        Packages
      </h1>
      <p className="prose mt-1 text-[var(--ink-700)]" style={{ fontSize: 'var(--text-sm)' }}>
        Every package in the estate, direct or transitive. Open one to see which services
        reach it and what else travels with it.
      </p>

      <input
        type="search"
        value={q}
        placeholder="Filter by name…"
        onChange={(event) => {
          const next = new URLSearchParams(params)
          if (event.target.value) next.set('q', event.target.value)
          else next.delete('q')
          setParams(next, { replace: true })
        }}
        className="mt-4 h-8 w-full max-w-[320px] rounded-[var(--radius-sm)] border border-[var(--ink-400)] bg-[var(--ink-100)] px-2.5 text-[var(--ink-800)] outline-none focus:border-[var(--accent)]"
        style={{ fontSize: 'var(--text-sm)' }}
      />

      <Panel className="mt-4">
        {query.isLoading && <SkeletonRows rows={10} />}
        {query.isError && (
          <div className="p-4">
            <ErrorCard
              message={(query.error as ApiError).message}
              onRetry={() => void query.refetch()}
            />
          </div>
        )}
        {query.data && query.data.data.items.length === 0 && (
          <EmptyState
            title={`No package matches "${q}".`}
            body="Names are matched as substrings, case-insensitively."
          />
        )}
        {query.data && query.data.data.items.length > 0 && (
          <ul>
            {query.data.data.items.map((row) => (
              <li key={row.id}>
                <Link
                  to={`/packages/${row.id}`}
                  className="flex items-center gap-3 border-b border-[var(--ink-300)] px-4 py-2.5 last:border-b-0 hover:bg-[var(--ink-200)]"
                >
                  <Mono className="text-[var(--ink-900)]">{row.name}</Mono>
                  <Badge>{row.ecosystem}</Badge>
                  {row.isDeprecated && <Badge>deprecated</Badge>}
                  {row.vulnerableVersions > 0 && (
                    <span
                      style={{ fontSize: 'var(--text-xs)', color: 'var(--sev-critical)' }}
                    >
                      {row.vulnerableVersions} affected version
                      {row.vulnerableVersions === 1 ? '' : 's'}
                    </span>
                  )}
                  <span
                    className="ml-auto shrink-0 text-[var(--ink-600)]"
                    style={{ fontSize: 'var(--text-xs)' }}
                  >
                    {row.weeklyDownloads.toLocaleString()} / week
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  )
}


export function PackageProfile() {
  const params = useParams()
  const id = params['*'] ?? params['package_id'] ?? ''

  const detail = useQuery({
    queryKey: ['package', id],
    queryFn: () => api.package(id),
    enabled: Boolean(id),
  })
  const dependents = useQuery({
    queryKey: ['dependents', id],
    queryFn: () => api.packageDependents(id),
    enabled: Boolean(id),
  })

  if (detail.isLoading) {
    return (
      <div>
        <Skeleton className="h-8 w-56" />
        <Skeleton className="mt-2 h-4 w-80" />
      </div>
    )
  }

  if (detail.isError) {
    const error = detail.error as ApiError
    if (error.code === 'NOT_FOUND') {
      return (
        <EmptyState
          title={`No package with id "${id}".`}
          action={
            <Link to="/packages">
              <Button>All packages</Button>
            </Link>
          }
        />
      )
    }
    return <ErrorCard message={error.message} onRetry={() => void detail.refetch()} />
  }

  const p = detail.data!.data

  return (
    <div>
      <Link
        to="/packages"
        className="text-[var(--ink-600)] hover:text-[var(--ink-800)]"
        style={{ fontSize: 'var(--text-sm)' }}
      >
        ← Packages
      </Link>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <h1
          className="font-[family-name:var(--font-mono)]"
          style={{ fontSize: 'var(--text-h1)', letterSpacing: 0 }}
        >
          {p.name}
        </h1>
        <Badge>{p.ecosystem}</Badge>
        {p.license && <Badge>{p.license.id}</Badge>}
        {p.isDeprecated && <Badge>deprecated</Badge>}
      </div>
      <p className="mt-1 text-[var(--ink-700)]" style={{ fontSize: 'var(--text-sm)' }}>
        {p.description}
      </p>

      <div className="mt-5">
        <StatStrip>
          <StatTile label="Versions" value={p.versions.length} />
          <StatTile label="Maintainers" value={p.maintainers.length} />
          <StatTile label="Dependent services" value={p.dependentServices} />
          <StatTile
            label="Weekly downloads"
            value={p.weeklyDownloads.toLocaleString()}
          />
          <StatTile
            label="Licence"
            value={p.license?.id ?? '—'}
            sub={p.license?.category}
          />
        </StatStrip>
      </div>

      <div className="mt-5 grid gap-4 lg:grid-cols-2">
        <Panel title="Who depends on this">
          {dependents.isLoading && <SkeletonRows rows={5} />}
          {dependents.data?.data.items.length === 0 && (
            <EmptyState
              title="No service reaches this package."
              body="It is in the registry but nothing in the estate depends on it, at any depth."
            />
          )}
          <ul>
            {dependents.data?.data.items.map((row) => (
              <li
                key={row.slug}
                className="flex items-center gap-2 border-b border-[var(--ink-300)] px-4 py-2.5 last:border-b-0"
              >
                <Link to={`/services/${row.slug}`} className="text-[var(--ink-900)]">
                  {row.serviceName}
                </Link>
                <Badge>{row.tier}</Badge>
                <span
                  className="ml-auto text-[var(--ink-700)]"
                  style={{ fontSize: 'var(--text-sm)' }}
                >
                  {row.hops} hop{row.hops === 1 ? '' : 's'}
                </span>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel title="Versions">
          <ul>
            {p.versions.map((version) => (
              <li
                key={version.id}
                className="flex flex-wrap items-center gap-2 border-b border-[var(--ink-300)] px-4 py-2 last:border-b-0"
              >
                <Mono className="text-[var(--ink-900)]">{version.version}</Mono>
                {version.hasInstallScript && <Badge>install script</Badge>}
                {version.advisories.map((a) => (
                  <Link key={a.id} to={`/advisories/${a.id}`}>
                    <SeverityChip severity={a.severity} />
                  </Link>
                ))}
                <span
                  className="ml-auto text-[var(--ink-600)]"
                  style={{ fontSize: 'var(--text-xs)' }}
                >
                  {version.publishedAt.slice(0, 10)}
                </span>
              </li>
            ))}
          </ul>
        </Panel>
      </div>

      <Panel title="Maintainers" className="mt-4">
        <ul>
          {p.maintainers.map((m) => (
            <li
              key={m.handle}
              className="flex flex-wrap items-center gap-2 border-b border-[var(--ink-300)] px-4 py-2.5 last:border-b-0"
            >
              <Mono className="text-[var(--ink-900)]">@{m.handle}</Mono>
              <Badge>{m.role}</Badge>
              {m.twoFactorEnabled ? (
                <Badge>2FA</Badge>
              ) : (
                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--sev-high)' }}>
                  ⚠ no 2FA
                </span>
              )}
              <span
                className="ml-auto text-[var(--ink-600)]"
                style={{ fontSize: 'var(--text-xs)' }}
              >
                since {m.accountCreatedAt.slice(0, 10)}
              </span>
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  )
}
