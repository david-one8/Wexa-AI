import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { api } from '@/lib/api/endpoints'
import type { ApiError } from '@/lib/api/client'
import {
  Badge,
  EmptyState,
  ErrorCard,
  Meter,
  Mono,
  Panel,
  SkeletonRows,
} from '@/components/ui'

const LENSES = [
  { id: 'maintainers', label: 'Bus factor' },
  { id: 'licenses', label: 'Licences' },
  { id: 'choke-points', label: 'Choke points' },
] as const

export function Risk() {
  const { lens = 'maintainers' } = useParams()

  return (
    <div>
      <h1
        style={{
          fontSize: 'var(--text-h1)',
          lineHeight: 'var(--leading-h1)',
          letterSpacing: 'var(--tracking-h1)',
        }}
      >
        Risk lenses
      </h1>
      <p className="prose mt-1 text-[var(--ink-700)]" style={{ fontSize: 'var(--text-sm)' }}>
        Three saved analyses. Each is one traversal, and each is a different reason the
        graph earns its place.
      </p>

      <div className="mt-4 flex items-center gap-1 border-b border-[var(--ink-300)]">
        {LENSES.map((item) => (
          <Link
            key={item.id}
            to={`/risk/${item.id}`}
            className="px-3 py-2 transition-colors duration-[var(--dur-fast)]"
            style={{
              fontSize: 'var(--text-sm)',
              color: lens === item.id ? 'var(--ink-900)' : 'var(--ink-700)',
              boxShadow: lens === item.id ? 'inset 0 -2px 0 var(--accent)' : undefined,
            }}
          >
            {item.label}
          </Link>
        ))}
      </div>

      <div className="mt-4">
        {lens === 'maintainers' && <BusFactor />}
        {lens === 'licenses' && <Licenses />}
        {lens === 'choke-points' && <ChokePoints />}
      </div>
    </div>
  )
}

function LensHeader({ children }: { children: React.ReactNode }) {
  return (
    <p
      className="prose mb-3 text-[var(--ink-700)]"
      style={{ fontSize: 'var(--text-sm)', lineHeight: 'var(--leading-sm)' }}
    >
      {children}
    </p>
  )
}

function BusFactor() {
  const query = useQuery({ queryKey: ['bus-factor'], queryFn: api.busFactor })
  const items = query.data?.data.items ?? []

  return (
    <div>
      <LensHeader>
        A single unverified maintainer of a deeply-nested package is the most common
        supply-chain compromise vector. These packages are one credential away from your
        production runtime. Recently-created accounts rank first — that is the takeover
        signature.
      </LensHeader>

      <Panel>
        {query.isLoading && <SkeletonRows rows={6} height={72} />}
        {query.isError && (
          <div className="p-4">
            <ErrorCard
              message={(query.error as ApiError).message}
              onRetry={() => void query.refetch()}
            />
          </div>
        )}
        {query.data && items.length === 0 && (
          <EmptyState
            tone="positive"
            title="No single-maintainer packages in critical closures."
            body="Every package your critical services depend on has two or more maintainers, or a maintainer with 2FA enabled."
          />
        )}
        <ul>
          {items.map((row) => (
            <li
              key={row.packageId}
              className="border-b border-[var(--ink-300)] px-4 py-3 last:border-b-0"
            >
              <div className="flex flex-wrap items-center gap-2">
                <Link to={`/packages/${row.packageId}`}>
                  <Mono className="text-[var(--ink-900)]">{row.packageName}</Mono>
                </Link>
                <Badge>1 maintainer</Badge>
                <Badge>no 2FA</Badge>
                {row.newAccount && (
                  <span
                    style={{ fontSize: 'var(--text-xs)', color: 'var(--sev-critical)' }}
                  >
                    ⚠ account created {row.maintainerSince}
                  </span>
                )}
              </div>
              <p
                className="mt-1 text-[var(--ink-600)]"
                style={{ fontSize: 'var(--text-xs)' }}
              >
                {row.weeklyDownloads.toLocaleString()} weekly downloads · maintained by{' '}
                <Mono className="text-[var(--ink-700)]">@{row.maintainer}</Mono> · reaches{' '}
                <span style={{ color: 'var(--ink-800)' }}>
                  {row.criticalCount} critical
                </span>{' '}
                of {row.serviceCount} services
              </p>
              <p
                className="mt-1 truncate text-[var(--ink-600)]"
                style={{ fontSize: 'var(--text-xs)' }}
              >
                {row.services.slice(0, 6).join(' · ')}
                {row.services.length > 6 && ` +${row.services.length - 6}`}
              </p>
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  )
}

function Licenses() {
  const query = useQuery({ queryKey: ['licenses'], queryFn: api.licenses })
  const items = query.data?.data.items ?? []

  return (
    <div>
      <LensHeader>
        Where copyleft enters the estate, and which direct dependency let it in. The
        &ldquo;entered here&rdquo; marker names the single line of package.json that has to
        change — which is what turns a compliance finding into a ticket.
      </LensHeader>

      <Panel>
        {query.isLoading && <SkeletonRows rows={5} height={90} />}
        {query.data && items.length === 0 && (
          <EmptyState
            tone="positive"
            title="No strong copyleft in any runtime closure."
            body="Nothing in production inherits AGPL or GPL obligations."
          />
        )}
        <ul>
          {items.map((row, index) => (
            <li
              key={`${row.slug}-${row.contaminantVersion}-${index}`}
              className="border-b border-[var(--ink-300)] px-4 py-3 last:border-b-0"
            >
              <div className="flex flex-wrap items-center gap-2">
                <Badge>{row.license}</Badge>
                <Badge>{row.licenseCategory}</Badge>
                <Link to={`/services/${row.slug}`} className="text-[var(--ink-900)]">
                  {row.serviceName}
                </Link>
                <span
                  className="ml-auto text-[var(--ink-700)]"
                  style={{ fontSize: 'var(--text-sm)' }}
                >
                  depth {row.depth}
                </span>
              </div>

              <div className="mt-2 flex flex-wrap items-center gap-1.5">
                {row.chain.map((hop, hopIndex) => (
                  <span key={hop.id} className="flex items-center gap-1.5">
                    {hopIndex > 0 && (
                      <span className="text-[var(--ink-500)]" aria-hidden="true">
                        →
                      </span>
                    )}
                    <span className="flex flex-col">
                      <Mono
                        className={
                          hopIndex === row.chain.length - 1
                            ? 'text-[var(--sev-critical)]'
                            : 'text-[var(--ink-800)]'
                        }
                      >
                        {hop.package}
                      </Mono>
                      {hopIndex === 0 && (
                        <span
                          className="text-[var(--accent)]"
                          style={{ fontSize: 'var(--text-xs)' }}
                        >
                          entered here
                        </span>
                      )}
                    </span>
                  </span>
                ))}
              </div>
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  )
}

function ChokePoints() {
  const query = useQuery({ queryKey: ['choke-points'], queryFn: api.chokePoints })
  const items = query.data?.data.items ?? []
  const top = items[0]?.chokeScore ?? 1

  return (
    <div>
      <LensHeader>
        Packages sitting on the most distinct service → advisory routes. Patch these first:
        they remove the most exposure per unit of work.
      </LensHeader>

      <Panel>
        {query.isLoading && <SkeletonRows rows={8} />}
        {query.data && items.length === 0 && (
          <EmptyState
            tone="positive"
            title="No package routes multiple services to an advisory."
            body="There is no single high-leverage fix because there is no shared exposure."
          />
        )}
        <ul>
          {items.map((row, index) => (
            <li
              key={row.packageId}
              className="flex items-center gap-3 border-b border-[var(--ink-300)] px-4 py-2.5 last:border-b-0"
            >
              <span
                className="w-5 shrink-0 text-right text-[var(--ink-600)]"
                style={{ fontSize: 'var(--text-sm)' }}
              >
                {index + 1}
              </span>
              <Link to={`/packages/${row.packageId}`} className="min-w-0 flex-1">
                <Mono className="text-[var(--ink-900)]">{row.packageName}</Mono>
              </Link>
              <span className="text-[var(--ink-600)]" style={{ fontSize: 'var(--text-xs)' }}>
                {row.servicesOnPath} services · {row.advisoriesRoutedThrough} advisories
              </span>
              <Meter value={row.chokeScore} max={top} />
            </li>
          ))}
        </ul>
      </Panel>

      <p
        className="mt-3 text-[var(--ink-600)]"
        style={{ fontSize: 'var(--text-xs)' }}
      >
        Methodology: a path-restricted betweenness proxy over shortest paths, computed in
        plain openCypher — not true betweenness centrality, and not a graph-algorithms
        library call.
      </p>
    </div>
  )
}
