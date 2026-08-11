import { useMemo, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { api } from '@/lib/api/endpoints'
import type { DependencyScope, ExposedService } from '@/lib/api/types'
import { ApiError } from '@/lib/api/client'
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
} from '@/components/ui'
import { PathBreadcrumb } from '@/components/PathBreadcrumb'
import { CypherDrawer, ViewCypherButton } from '@/components/CypherDrawer'
import { ForceGraph } from '@/graph/ForceGraph'
import { RemediationPanel } from '@/components/RemediationPanel'

export function BlastRadius() {
  const { id = '' } = useParams()
  const [params, setParams] = useSearchParams()
  const [drawerOpen, setDrawerOpen] = useState(false)

  const scopes: DependencyScope[] =
    params.get('scopes') === 'runtime,dev' ? ['dev', 'runtime'] : ['runtime']
  const includeDev = scopes.length > 1
  const selected = params.get('service')
  const view = params.get('view') === 'table' ? 'table' : 'graph'

  const query = useQuery({
    queryKey: ['blast', id, scopes],
    queryFn: () => api.blastRadius(id, scopes),
  })

  const exposed = query.data?.data.exposed ?? []
  const current: ExposedService | undefined =
    exposed.find((row) => row.slug === selected) ?? exposed[0]

  const highlightIds = useMemo(() => {
    if (!current) return undefined
    return new Set<string>([
      current.serviceId,
      ...current.chain.map((hop) => hop.id),
    ])
  }, [current])

  function setParam(key: string, value: string | null) {
    const next = new URLSearchParams(params)
    if (value === null) next.delete(key)
    else next.set(key, value)
    setParams(next, { replace: true })
  }

  if (query.isLoading) {
    return (
      <div>
        <Skeleton className="h-4 w-24" />
        <Skeleton className="mt-4 h-8 w-96" />
        <Skeleton className="mt-3 h-4 w-[520px]" />
        <div className="mt-6 grid gap-4 lg:grid-cols-[minmax(380px,5fr)_7fr]">
          <Panel title="Exposed services">
            <SkeletonRows rows={4} height={64} />
          </Panel>
          <Panel title="Blast radius">
            <div className="h-[420px] bg-[var(--ink-100)]" />
          </Panel>
        </div>
      </div>
    )
  }

  if (query.isError) {
    const error = query.error as ApiError
    if (error.code === 'NOT_FOUND') {
      return (
        <EmptyState
          title={`No advisory with id "${id}".`}
          body="It may have been withdrawn, or the identifier may be mistyped."
          action={
            <Link to="/advisories">
              <Button>Browse advisories</Button>
            </Link>
          }
        />
      )
    }
    return (
      <ErrorCard
        message={error.message}
        detail={error.detail}
        requestId={error.requestId}
        onRetry={() => void query.refetch()}
      />
    )
  }

  const data = query.data!.data
  const meta = query.data!.meta
  const summary = data.summary
  const advisory = data.advisory

  return (
    <div>
      <div className="flex items-start justify-between gap-4">
        <Link
          to="/advisories"
          className="text-[var(--ink-600)] hover:text-[var(--ink-800)]"
          style={{ fontSize: 'var(--text-sm)' }}
        >
          ← Advisories
        </Link>
        <ViewCypherButton onClick={() => setDrawerOpen(true)} />
      </div>

      <header className="mt-4">
        <div className="flex flex-wrap items-center gap-3">
          <SeverityChip severity={advisory.severity} />
          <Mono className="text-[var(--ink-900)]" >{advisory.id}</Mono>
          <Badge>CVSS {advisory.cvssScore}</Badge>
          {advisory.exploitKnown && (
            <span
              style={{ fontSize: 'var(--text-xs)', color: 'var(--sev-critical)' }}
            >
              ⚡ exploit known
            </span>
          )}
        </div>
        <h1
          className="mt-2"
          style={{
            fontSize: 'var(--text-h1)',
            lineHeight: 'var(--leading-h1)',
            letterSpacing: 'var(--tracking-h1)',
          }}
        >
          {advisory.summary}
        </h1>
      </header>

      <div
        className="mt-4 rounded-[var(--radius-md)] border px-4 py-3"
        style={{
          borderColor: summary.servicesExposed > 0 ? 'var(--sev-critical)' : 'var(--sev-none)',
          background:
            summary.servicesExposed > 0 ? 'var(--sev-critical-bg)' : 'var(--sev-none-bg)',
        }}
      >
        <p className="text-[var(--ink-900)]" style={{ fontSize: 'var(--text-h3)' }}>
          {summary.servicesExposed === 0
            ? 'No service is exposed.'
            : `${summary.servicesExposed} of ${summary.servicesTotal} services are exposed.`}
        </p>
        <p className="mt-1 text-[var(--ink-700)]" style={{ fontSize: 'var(--text-sm)' }}>
          {summary.servicesExposed === 0 ? (
            <>
              No service reaches an affected version within 8 hops on{' '}
              {includeDev ? 'any scope' : 'the runtime scope'}. All{' '}
              {summary.servicesTotal} services were checked.
            </>
          ) : (
            <>
              {summary.criticalTierExposed} critical-tier
              {summary.internetFacingExposed > 0 &&
                `, ${summary.internetFacingExposed} internet-facing`}
              . Closest reach: {summary.minHops} hop
              {summary.minHops === 1 ? '' : 's'}
              {summary.maxHops !== summary.minHops && `, deepest ${summary.maxHops}`}.
            </>
          )}
        </p>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Button
          size="sm"
          variant={includeDev ? 'secondary' : 'primary'}
          onClick={() => setParam('scopes', null)}
        >
          Runtime only
        </Button>
        <Button
          size="sm"
          variant={includeDev ? 'primary' : 'secondary'}
          onClick={() => setParam('scopes', 'runtime,dev')}
        >
          Include dev
        </Button>
        <span className="ml-auto text-[var(--ink-600)]" style={{ fontSize: 'var(--text-xs)' }}>
          {Math.round(meta.elapsedMs)} ms
        </span>
      </div>

      {summary.servicesExposed === 0 ? (
        <Panel className="mt-4">
          <EmptyState
            tone="positive"
            title="Nothing reaches this advisory."
            body={
              <>
                Checked all {summary.servicesTotal} services to a depth of 8 hops.
                {!includeDev && ' Try including dev dependencies — a dev-only path may exist.'}
              </>
            }
            action={
              !includeDev ? (
                <Button onClick={() => setParam('scopes', 'runtime,dev')}>
                  Check dev dependencies
                </Button>
              ) : undefined
            }
          />
        </Panel>
      ) : (
        <div className="mt-4 grid gap-4 lg:grid-cols-[minmax(380px,5fr)_7fr]">
          <div className="flex flex-col gap-4">
            <Panel title={`Exposed services (${exposed.length})`}>
              <ul>
                {exposed.map((row) => {
                  const active = current?.slug === row.slug
                  return (
                    <li key={row.serviceId}>
                      <button
                        type="button"
                        onClick={() => setParam('service', row.slug)}
                        className="flex w-full flex-col items-start gap-1 border-b border-[var(--ink-300)] px-4 py-3 text-left transition-colors duration-[var(--dur-fast)] last:border-b-0 hover:bg-[var(--ink-200)]"
                        style={
                          active
                            ? {
                                background: 'var(--accent-muted)',
                                boxShadow: 'inset 2px 0 0 var(--accent)',
                              }
                            : undefined
                        }
                      >
                        <span className="flex w-full items-center gap-2">
                          <span
                            aria-hidden="true"
                            style={{
                              fontSize: 8,
                              color:
                                row.tier === 'critical'
                                  ? 'var(--sev-critical)'
                                  : row.tier === 'high'
                                    ? 'var(--sev-high)'
                                    : 'var(--ink-500)',
                            }}
                          >
                            {row.tier === 'standard' ? '○' : '●'}
                          </span>
                          <span className="text-[var(--ink-900)]">{row.serviceName}</span>
                          <Badge>{row.tier}</Badge>
                          {row.internetFacing && <Badge>internet-facing</Badge>}
                          <span
                            className="ml-auto text-[var(--ink-700)]"
                            style={{ fontSize: 'var(--text-sm)' }}
                          >
                            {row.hops} hop{row.hops === 1 ? '' : 's'}
                          </span>
                        </span>
                        <span
                          className="text-[var(--ink-600)]"
                          style={{ fontSize: 'var(--text-xs)' }}
                        >
                          {row.team ? `${row.team} · ` : ''}
                          {row.hops === 1 ? 'direct dependency' : 'via '}
                          {row.hops > 1 && (
                            <Mono className="text-[var(--ink-700)]">
                              {row.chain[0]?.package}
                            </Mono>
                          )}
                          {row.pathCount > 1 && ` · ${row.pathCount} distinct paths`}
                        </span>
                      </button>
                    </li>
                  )
                })}
              </ul>
            </Panel>

            {data.unexposedCount > 0 && (
              <Panel>
                <details>
                  <summary
                    className="cursor-pointer px-4 py-3 text-[var(--ink-700)]"
                    style={{ fontSize: 'var(--text-sm)' }}
                  >
                    {data.unexposedCount} services confirmed not exposed
                  </summary>
                  <div className="flex flex-wrap gap-1.5 border-t border-[var(--ink-300)] px-4 py-3">
                    {data.unexposed.map((row) => (
                      <Link
                        key={row.slug}
                        to={`/services/${row.slug}`}
                        className="rounded-[var(--radius-xs)] bg-[var(--ink-200)] px-1.5 py-0.5 text-[var(--ink-700)] hover:text-[var(--ink-900)]"
                        style={{ fontSize: 'var(--text-xs)' }}
                      >
                        {row.serviceName}
                      </Link>
                    ))}
                  </div>
                </details>
              </Panel>
            )}
          </div>

          <div className="flex flex-col gap-4">
            <Panel
              title="Blast radius"
              action={
                <div className="flex gap-1">
                  <Button
                    size="sm"
                    variant={view === 'graph' ? 'secondary' : 'ghost'}
                    onClick={() => setParam('view', null)}
                  >
                    Graph
                  </Button>
                  <Button
                    size="sm"
                    variant={view === 'table' ? 'secondary' : 'ghost'}
                    onClick={() => setParam('view', 'table')}
                  >
                    Table
                  </Button>
                </div>
              }
            >
              {view === 'graph' ? (
                <>
                  <ForceGraph
                    nodes={data.graph.nodes}
                    edges={data.graph.edges}
                    highlightIds={highlightIds}
                    onSelect={(nodeId) => {
                      const hit = exposed.find((row) => row.serviceId === nodeId)
                      if (hit) setParam('service', hit.slug)
                    }}
                  />
                  <div className="flex flex-wrap items-center gap-4 border-t border-[var(--ink-300)] px-4 py-2">
                    <Legend colour="var(--node-service)" label="service" />
                    <Legend colour="var(--node-version)" label="package version" />
                    <Legend colour="var(--sev-critical)" label="affected" />
                    <span
                      className="ml-auto text-[var(--ink-600)]"
                      style={{ fontSize: 'var(--text-xs)' }}
                    >
                      {data.graph.nodes.length} nodes on {exposed.length} paths
                      {data.graph.truncated && ' · truncated'}
                    </span>
                  </div>
                </>
              ) : (
                <GraphTable nodes={data.graph.nodes} edges={data.graph.edges} />
              )}
            </Panel>

            {current && (
              <Panel title={`Shortest chain · ${current.serviceName}`}>
                <div className="px-4 py-3">
                  <PathBreadcrumb root={current.serviceName} chain={current.chain} />
                </div>
              </Panel>
            )}

            {current && (
              <RemediationPanel
                advisoryId={advisory.id}
                versionId={current.chain[current.chain.length - 1]?.id ?? ''}
                serviceName={current.serviceName}
              />
            )}
          </div>
        </div>
      )}

      {drawerOpen && (
        <CypherDrawer
          queryName={meta.queryName}
          elapsedMs={meta.elapsedMs}
          rowCount={meta.rowCount}
          onClose={() => setDrawerOpen(false)}
        />
      )}
    </div>
  )
}

function Legend({ colour, label }: { colour: string; label: string }) {
  return (
    <span
      className="flex items-center gap-1.5 text-[var(--ink-600)]"
      style={{ fontSize: 'var(--text-xs)' }}
    >
      <span
        className="size-2 rounded-[var(--radius-full)]"
        style={{ background: colour }}
        aria-hidden="true"
      />
      {label}
    </span>
  )
}

/** Not a degraded fallback — the accessible, copyable, mobile representation
 *  carrying identical data. Built first; the canvas is the illustration. */
function GraphTable({
  nodes,
  edges,
}: {
  nodes: { id: string; name: string; label: string }[]
  edges: { source: string; target: string; type: string; scope?: string }[]
}) {
  const byId = new Map(nodes.map((n) => [n.id, n]))
  return (
    <div className="max-h-[420px] overflow-auto">
      <table className="w-full" style={{ fontSize: 'var(--text-sm)' }}>
        <thead className="sticky top-0 bg-[var(--ink-100)]">
          <tr className="border-b border-[var(--ink-300)]">
            <th className="label px-4 py-2 text-left">From</th>
            <th className="label px-4 py-2 text-left">To</th>
            <th className="label px-4 py-2 text-left">Edge</th>
          </tr>
        </thead>
        <tbody>
          {edges.map((edge) => (
            <tr
              key={`${edge.source}->${edge.target}`}
              className="border-b border-[var(--ink-300)] last:border-b-0"
            >
              <td className="px-4 py-2">
                <Mono className="text-[var(--ink-800)]">
                  {byId.get(edge.source)?.name ?? edge.source}
                </Mono>
              </td>
              <td className="px-4 py-2">
                <Mono className="text-[var(--ink-800)]">
                  {byId.get(edge.target)?.name ?? edge.target}
                </Mono>
              </td>
              <td className="px-4 py-2 text-[var(--ink-600)]">{edge.type}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
