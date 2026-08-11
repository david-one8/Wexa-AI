import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api/endpoints'
import { Badge, Mono, Panel, Skeleton } from './ui'
import { CopyableCommand } from './CopyableCommand'

export function RemediationPanel({
  advisoryId,
  versionId,
  serviceName,
}: {
  advisoryId: string
  versionId: string
  serviceName: string
}) {
  const query = useQuery({
    queryKey: ['upgrade', advisoryId, versionId],
    queryFn: () => api.upgradePlan(advisoryId, versionId),
    enabled: Boolean(versionId),
  })

  if (!versionId) return null

  if (query.isLoading) {
    return (
      <Panel title={`Remediation · ${serviceName}`}>
        <div className="space-y-2 px-4 py-3">
          <Skeleton className="h-4 w-64" />
          <Skeleton className="h-3 w-48" />
        </div>
      </Panel>
    )
  }

  if (query.isError || !query.data) return null

  const { plan, packageName, fromVersion } = query.data.data
  const noFix = plan.action === 'no-fix-available'
  const inRange = plan.action === 'lockfile-refresh'

  return (
    <Panel title={`Remediation · ${serviceName}`}>
      <div className="px-4 py-3">
        {noFix ? (
          <>
            <p className="text-[var(--ink-900)]" style={{ fontSize: 'var(--text-h3)' }}>
              No fixed release exists.
            </p>
            <p
              className="mt-1 text-[var(--ink-700)]"
              style={{ fontSize: 'var(--text-sm)' }}
            >
              <Mono>{packageName}</Mono> has published nothing that clears this advisory.
            </p>
          </>
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-2">
              <Mono className="text-[var(--ink-900)]">
                {packageName} {fromVersion} → {plan.toVersion}
              </Mono>
              <Badge>
                {plan.releasesAhead} release{plan.releasesAhead === 1 ? '' : 's'}
              </Badge>
              {plan.crossesMajor ? (
                <Badge>breaking</Badge>
              ) : (
                <Badge>no breaking change</Badge>
              )}
            </div>
            <p
              className="mt-2"
              style={{
                fontSize: 'var(--text-sm)',
                color: inRange ? 'var(--sev-none)' : 'var(--sev-moderate)',
              }}
            >
              {inRange
                ? '✓ Already allowed by the existing range — lockfile refresh only.'
                : '⚠ Requires a manifest change: an intermediate range blocks it.'}
            </p>
          </>
        )}

        <ol className="mt-3 space-y-2">
          {plan.steps.map((step, index) => (
            <li key={index} className="flex gap-2">
              <span
                className="shrink-0 text-[var(--ink-600)]"
                style={{ fontSize: 'var(--text-xs)', lineHeight: '20px' }}
              >
                {index + 1}
              </span>
              {step.startsWith('npm ') ? (
                <div className="min-w-0 flex-1">
                  <CopyableCommand command={step} />
                </div>
              ) : (
                <span
                  className="text-[var(--ink-800)]"
                  style={{ fontSize: 'var(--text-sm)' }}
                >
                  {step}
                </span>
              )}
            </li>
          ))}
        </ol>

        {plan.blockers.length > 0 && (
          <div className="mt-3 border-t border-[var(--ink-300)] pt-3">
            <p className="label">Blocked by</p>
            {plan.blockers.slice(0, 4).map((blocker) => (
              <p
                key={blocker.parentId}
                className="mt-1 text-[var(--ink-700)]"
                style={{ fontSize: 'var(--text-sm)' }}
              >
                <Mono>{blocker.parentName ?? blocker.parentId}</Mono> requires{' '}
                <Mono>{blocker.range}</Mono>
              </p>
            ))}
          </div>
        )}

        <p
          className="mt-3 border-t border-[var(--ink-300)] pt-3 text-[var(--ink-600)]"
          style={{ fontSize: 'var(--text-xs)' }}
        >
          ⚠ Understory reports dependency reachability, not call-graph reachability.
          The vulnerable code path may never execute.
        </p>
      </div>
    </Panel>
  )
}
