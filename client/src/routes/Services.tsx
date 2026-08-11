import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { api } from '@/lib/api/endpoints'
import type { ApiError } from '@/lib/api/client'
import { Badge, ErrorCard, Meter, Panel, SkeletonRows } from '@/components/ui'

export function Services() {
  const query = useQuery({ queryKey: ['services'], queryFn: api.services })
  const items = query.data?.data.items ?? []
  const worst = items[0]?.riskScore ?? 1

  return (
    <div>
      <h1
        style={{
          fontSize: 'var(--text-h1)',
          lineHeight: 'var(--leading-h1)',
          letterSpacing: 'var(--tracking-h1)',
        }}
      >
        Services
      </h1>
      <p className="prose mt-1 text-[var(--ink-700)]" style={{ fontSize: 'var(--text-sm)' }}>
        Ranked by weighted exposure: severity, whether an exploit is known, how deep the
        vulnerability sits, the service tier, and whether it faces the internet.
      </p>

      <Panel className="mt-4">
        {query.isLoading && <SkeletonRows rows={10} />}

        {query.isError && (
          <div className="p-4">
            <ErrorCard
              message={(query.error as ApiError).message}
              detail={(query.error as ApiError).detail}
              onRetry={() => void query.refetch()}
            />
          </div>
        )}

        {items.length > 0 && (
          <table className="w-full" style={{ fontSize: 'var(--text-sm)' }}>
            <thead>
              <tr className="border-b border-[var(--ink-300)]">
                <th className="label px-4 py-2 text-left">Service</th>
                <th className="label px-4 py-2 text-left">Team</th>
                <th className="label px-4 py-2 text-right">Direct</th>
                <th className="label px-4 py-2 text-right">Closure</th>
                <th className="label px-4 py-2 text-right">Advisories</th>
                <th className="label px-4 py-2 text-right">Risk</th>
              </tr>
            </thead>
            <tbody>
              {items.map((row) => (
                <tr
                  key={row.serviceId}
                  className="border-b border-[var(--ink-300)] transition-colors duration-[var(--dur-fast)] last:border-b-0 hover:bg-[var(--ink-200)]"
                >
                  <td className="px-4 py-2.5">
                    <Link to={`/services/${row.slug}`} className="flex items-center gap-2">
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
                      {row.internetFacing && <Badge>internet-facing</Badge>}
                    </Link>
                  </td>
                  <td className="px-4 py-2.5 text-[var(--ink-600)]">{row.team ?? '—'}</td>
                  <td className="px-4 py-2.5 text-right text-[var(--ink-700)]">
                    {row.directCount}
                  </td>
                  <td className="px-4 py-2.5 text-right text-[var(--ink-700)]">
                    {row.closureSize}
                  </td>
                  <td className="px-4 py-2.5 text-right text-[var(--ink-700)]">
                    {row.advisoryCount}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <span className="inline-flex items-center gap-2">
                      <Meter value={row.riskScore} max={worst} />
                      <span className="w-12 text-right text-[var(--ink-900)]">
                        {row.riskScore.toFixed(1)}
                      </span>
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  )
}
