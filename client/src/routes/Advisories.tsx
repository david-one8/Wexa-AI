import { Link, useSearchParams } from 'react-router-dom'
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
  SkeletonRows,
} from '@/components/ui'

const SEVERITIES = ['critical', 'high', 'moderate', 'low'] as const

export function Advisories() {
  const [params, setParams] = useSearchParams()
  const severity = params.get('severity') ?? undefined
  const exploitOnly = params.get('exploitOnly') === 'true'

  const query = useQuery({
    queryKey: ['advisories', severity, exploitOnly],
    queryFn: () =>
      api.advisories({ severity, exploitOnly, pageSize: 60 }),
  })

  function toggle(key: string, value: string | null) {
    const next = new URLSearchParams(params)
    if (value === null || next.get(key) === value) next.delete(key)
    else next.set(key, value)
    setParams(next, { replace: true })
  }

  return (
    <div>
      <h1
        style={{
          fontSize: 'var(--text-h1)',
          lineHeight: 'var(--leading-h1)',
          letterSpacing: 'var(--tracking-h1)',
        }}
      >
        Advisories
      </h1>
      <p className="prose mt-1 text-[var(--ink-700)]" style={{ fontSize: 'var(--text-sm)' }}>
        Every published advisory affecting a package in the estate. Open one to see which
        services can actually reach it.
      </p>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        {SEVERITIES.map((level) => (
          <Button
            key={level}
            size="sm"
            variant={severity === level ? 'primary' : 'secondary'}
            onClick={() => toggle('severity', level)}
          >
            {level}
          </Button>
        ))}
        <Button
          size="sm"
          variant={exploitOnly ? 'primary' : 'secondary'}
          onClick={() => toggle('exploitOnly', 'true')}
        >
          Exploit known
        </Button>
        {(severity || exploitOnly) && (
          <Button size="sm" variant="ghost" onClick={() => setParams({}, { replace: true })}>
            Clear
          </Button>
        )}
      </div>

      <Panel className="mt-4">
        {query.isLoading && <SkeletonRows rows={8} />}

        {query.isError && (
          <div className="p-4">
            <ErrorCard
              message={(query.error as ApiError).message}
              detail={(query.error as ApiError).detail}
              onRetry={() => void query.refetch()}
            />
          </div>
        )}

        {query.data && query.data.data.items.length === 0 && (
          <EmptyState
            title="No advisory matches these filters."
            body="Try clearing the severity filter, or search by identifier."
            action={
              <Button onClick={() => setParams({}, { replace: true })}>Clear filters</Button>
            }
          />
        )}

        {query.data && query.data.data.items.length > 0 && (
          <>
            <div className="flex items-center justify-between border-b border-[var(--ink-300)] px-4 py-2">
              <p className="label">
                {query.data.data.items.length} of {query.data.data.total}
              </p>
              <p className="text-[var(--ink-600)]" style={{ fontSize: 'var(--text-xs)' }}>
                {Math.round(query.data.meta.elapsedMs)} ms
              </p>
            </div>
            <ul>
              {query.data.data.items.map((row) => (
                <li key={row.id}>
                  <Link
                    to={`/advisories/${row.id}`}
                    className="flex items-center gap-3 border-b border-[var(--ink-300)] px-4 py-3 transition-colors duration-[var(--dur-fast)] last:border-b-0 hover:bg-[var(--ink-200)]"
                  >
                    <SeverityChip severity={row.severity} />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-[var(--ink-900)]" style={{ fontSize: 'var(--text-sm)' }}>
                        {row.summary}
                      </p>
                      <p className="mt-0.5 flex flex-wrap items-center gap-2">
                        <Mono className="text-[var(--ink-600)]">{row.id}</Mono>
                        {row.packages.slice(0, 2).map((pkg) => (
                          <Badge key={pkg} mono>
                            {pkg}
                          </Badge>
                        ))}
                        {row.exploitKnown && (
                          <span
                            style={{ fontSize: 'var(--text-xs)', color: 'var(--sev-critical)' }}
                          >
                            ⚡ exploit known
                          </span>
                        )}
                      </p>
                    </div>
                    <span
                      className="shrink-0 text-[var(--ink-700)]"
                      style={{ fontSize: 'var(--text-sm)' }}
                    >
                      {row.cvssScore.toFixed(1)}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </>
        )}
      </Panel>
    </div>
  )
}
