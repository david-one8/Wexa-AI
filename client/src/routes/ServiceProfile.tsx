import { Link, useParams, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { api } from '@/lib/api/endpoints'
import type { ApiError } from '@/lib/api/client'
import type { DependencyScope } from '@/lib/api/types'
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

export function ServiceProfile() {
  const { slug = '' } = useParams()
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') ?? 'dependencies'
  const scopes: DependencyScope[] =
    params.get('scopes') === 'runtime,dev' ? ['dev', 'runtime'] : ['runtime']

  const profile = useQuery({
    queryKey: ['service', slug, scopes],
    queryFn: () => api.service(slug, scopes),
  })

  function setParam(key: string, value: string | null) {
    const next = new URLSearchParams(params)
    if (value === null) next.delete(key)
    else next.set(key, value)
    setParams(next, { replace: true })
  }

  if (profile.isLoading) {
    return (
      <div>
        <Skeleton className="h-8 w-64" />
        <Skeleton className="mt-2 h-4 w-96" />
        <div className="mt-5 h-20 rounded-[var(--radius-md)] border border-[var(--ink-300)] bg-[var(--ink-100)]" />
      </div>
    )
  }

  if (profile.isError) {
    const error = profile.error as ApiError
    if (error.code === 'NOT_FOUND') {
      return (
        <EmptyState
          title={`No service called "${slug}".`}
          action={
            <Link to="/services">
              <Button>All services</Button>
            </Link>
          }
        />
      )
    }
    return <ErrorCard message={error.message} onRetry={() => void profile.refetch()} />
  }

  const s = profile.data!.data

  return (
    <div>
      <Link
        to="/services"
        className="text-[var(--ink-600)] hover:text-[var(--ink-800)]"
        style={{ fontSize: 'var(--text-sm)' }}
      >
        ← Services
      </Link>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <h1
          style={{
            fontSize: 'var(--text-h1)',
            lineHeight: 'var(--leading-h1)',
            letterSpacing: 'var(--tracking-h1)',
          }}
        >
          {s.serviceName}
        </h1>
        <Badge>{s.tier}</Badge>
        {s.internetFacing && <Badge>internet-facing</Badge>}
        {s.team && <Badge>{s.team}</Badge>}
      </div>
      <p className="mt-1 text-[var(--ink-700)]" style={{ fontSize: 'var(--text-sm)' }}>
        {s.description} · {s.language}
      </p>

      <div className="mt-5">
        <StatStrip>
          <StatTile label="Direct" value={s.directCount} />
          <StatTile
            label="Transitive"
            value={s.closureSize}
            sub={`${s.closureSize - s.directCount} not chosen by you`}
          />
          <StatTile label="Max depth" value={s.maxDepth} />
          <StatTile
            label="Advisories"
            value={s.advisoryCount}
            sub={s.criticalCount > 0 ? `${s.criticalCount} critical` : undefined}
            tone={s.advisoryCount > 0 ? 'var(--sev-critical)' : 'var(--sev-none)'}
          />
          <StatTile
            label="Risk signals"
            value={s.riskySignalCount}
            sub="deprecated / install script"
          />
        </StatStrip>
      </div>

      <div className="mt-5 flex items-center gap-1 border-b border-[var(--ink-300)]">
        {(['dependencies', 'advisories'] as const).map((name) => (
          <button
            key={name}
            type="button"
            onClick={() => setParam('tab', name === 'dependencies' ? null : name)}
            className="relative px-3 py-2 capitalize transition-colors duration-[var(--dur-fast)]"
            style={{
              fontSize: 'var(--text-sm)',
              color: tab === name ? 'var(--ink-900)' : 'var(--ink-700)',
              boxShadow: tab === name ? 'inset 0 -2px 0 var(--accent)' : undefined,
            }}
          >
            {name}
          </button>
        ))}
        <div className="ml-auto flex gap-1 pb-1">
          <Button
            size="sm"
            variant={scopes.length === 1 ? 'primary' : 'ghost'}
            onClick={() => setParam('scopes', null)}
          >
            Runtime
          </Button>
          <Button
            size="sm"
            variant={scopes.length > 1 ? 'primary' : 'ghost'}
            onClick={() => setParam('scopes', 'runtime,dev')}
          >
            + dev
          </Button>
        </div>
      </div>

      <div className="mt-4">
        {tab === 'dependencies' ? (
          <DependencyTree slug={slug} scopes={scopes} />
        ) : (
          <ServiceAdvisories slug={slug} scopes={scopes} closureSize={s.closureSize} />
        )}
      </div>
    </div>
  )
}

function DependencyTree({ slug, scopes }: { slug: string; scopes: DependencyScope[] }) {
  const query = useQuery({
    queryKey: ['deps', slug, scopes],
    queryFn: () => api.serviceDependencies(slug, scopes),
  })

  return (
    <Panel title="Direct dependencies">
      {query.isLoading && <SkeletonRows rows={6} />}
      {query.data?.data.items.length === 0 && (
        <EmptyState
          title="No dependencies recorded."
          body="This service may not have been scanned yet — that is different from being clean."
        />
      )}
      {query.data && query.data.data.items.length > 0 && (
        <ul>
          {query.data.data.items.map((row) => (
            <li
              key={row.versionId}
              className="flex flex-wrap items-center gap-2 border-b border-[var(--ink-300)] px-4 py-2.5 last:border-b-0"
            >
              <Link to={`/packages/${row.packageId}`}>
                <Mono className="text-[var(--ink-900)]">
                  {row.packageName}@{row.version}
                </Mono>
              </Link>
              <Mono className="text-[var(--ink-600)]">{row.declaredRange}</Mono>
              {row.scope === 'dev' && <Badge>dev</Badge>}
              {row.advisories.map((a) => (
                <Link key={a.id} to={`/advisories/${a.id}`}>
                  <SeverityChip severity={a.severity} />
                </Link>
              ))}
              <span
                className="ml-auto text-[var(--ink-600)]"
                style={{ fontSize: 'var(--text-xs)' }}
              >
                {row.childCount} transitive
              </span>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  )
}

function ServiceAdvisories({
  slug,
  scopes,
  closureSize,
}: {
  slug: string
  scopes: DependencyScope[]
  closureSize: number
}) {
  const query = useQuery({
    queryKey: ['svc-advisories', slug, scopes],
    queryFn: () => api.serviceAdvisories(slug, scopes),
  })

  const items = query.data?.data.items ?? []
  const diff = query.data?.data.scopeDiff

  return (
    <Panel title="Reachable advisories">
      {query.isLoading && <SkeletonRows rows={5} />}

      {query.data && items.length === 0 && (
        <EmptyState
          tone="positive"
          title="Nothing reaches this service."
          body={`All ${closureSize} packages in its ${scopes.length > 1 ? '' : 'runtime '}closure are advisory-free.`}
        />
      )}

      {items.length > 0 && (
        <>
          {diff && (diff.devOnlyCount ?? 0) > 0 && scopes.length === 1 && (
            <p
              className="border-b border-[var(--ink-300)] px-4 py-2 text-[var(--ink-600)]"
              style={{ fontSize: 'var(--text-xs)' }}
            >
              {diff.devOnlyCount} further advisor{diff.devOnlyCount === 1 ? 'y is' : 'ies are'}{' '}
              reachable only through dev dependencies — not production risk.
            </p>
          )}
          <ul>
            {items.map((row) => (
              <li key={row.id}>
                <Link
                  to={`/advisories/${row.id}?service=${slug}`}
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
                  <span
                    className="shrink-0 text-[var(--ink-700)]"
                    style={{ fontSize: 'var(--text-sm)' }}
                  >
                    {row.depth} hop{row.depth === 1 ? '' : 's'}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </Panel>
  )
}
