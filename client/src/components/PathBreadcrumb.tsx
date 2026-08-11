import { Link } from 'react-router-dom'
import { Mono } from './ui'

/** Indented tree, not horizontal chips. Horizontal chips wrap unpredictably
 *  past 5 hops and lose the parent-child relation on wrap; here the
 *  indentation IS the hop count, readable without counting. */
export function PathBreadcrumb({
  root,
  chain,
  ranges,
}: {
  root: string
  chain: { id: string; package: string; version: string }[]
  ranges?: (string | undefined)[]
}) {
  return (
    <div className="overflow-x-auto">
      <div className="min-w-max">
        <p className="text-[var(--ink-900)]" style={{ fontSize: 'var(--text-sm)' }}>
          {root}
        </p>
        {chain.map((hop, index) => {
          const isLast = index === chain.length - 1
          return (
            <div
              key={hop.id}
              className="flex items-baseline gap-2 py-0.5"
              style={{ paddingLeft: (index + 1) * 14 }}
            >
              <span
                aria-hidden="true"
                className="text-[var(--ink-500)]"
                style={{ fontSize: 'var(--text-mono-sm)' }}
              >
                └▸
              </span>
              <Link
                to={`/packages/npm:${hop.package}`}
                className="hover:text-[var(--ink-900)]"
                style={{ color: isLast ? 'var(--sev-critical)' : 'var(--ink-800)' }}
              >
                <Mono>
                  {hop.package}@{hop.version}
                </Mono>
              </Link>
              {isLast && (
                <span style={{ color: 'var(--sev-critical)', fontSize: 'var(--text-xs)' }}>
                  ⚠ vulnerable
                </span>
              )}
              {ranges?.[index] && (
                <Mono className="ml-auto pl-6 text-[var(--ink-600)]">{ranges[index]}</Mono>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
