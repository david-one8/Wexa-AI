import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { api } from '@/lib/api/endpoints'
import type { ApiError } from '@/lib/api/client'
import { Badge, Button, EmptyState, ErrorCard, Mono, Panel, SkeletonRows } from '@/components/ui'

const EXAMPLES = [
  { from: 'svc_billing_api', to: 'npm:qs', label: 'billing-api → qs' },
  { from: 'svc_checkout_web', to: 'npm:gutter-cli', label: 'checkout-web → gutter-cli' },
  { from: 'svc_identity_svc', to: 'npm:steno-fmt', label: 'identity-svc → steno-fmt' },
]

export function Paths() {
  const [params, setParams] = useSearchParams()
  const from = params.get('from') ?? ''
  const to = params.get('to') ?? ''
  const depth = Number(params.get('depth') ?? 8)

  const query = useQuery({
    queryKey: ['path', from, to, depth],
    queryFn: () => api.path(from, to, depth),
    enabled: Boolean(from && to),
  })

  function run(nextFrom: string, nextTo: string) {
    setParams({ from: nextFrom, to: nextTo, depth: String(depth) }, { replace: true })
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
        How am I connected to this?
      </h1>
      <p className="prose mt-1 text-[var(--ink-700)]" style={{ fontSize: 'var(--text-sm)' }}>
        Pick any two nodes and see the shortest routes between them. Useful when a package
        appears in your lockfile and nobody knows why.
      </p>

      <form
        className="mt-4 flex flex-wrap items-end gap-3"
        onSubmit={(event) => {
          event.preventDefault()
          const data = new FormData(event.currentTarget)
          run(String(data.get('from') ?? ''), String(data.get('to') ?? ''))
        }}
      >
        <label className="flex flex-col gap-1">
          <span className="label">From</span>
          <input
            name="from"
            defaultValue={from}
            placeholder="svc_billing_api"
            className="h-8 w-56 rounded-[var(--radius-sm)] border border-[var(--ink-400)] bg-[var(--ink-100)] px-2.5 font-[family-name:var(--font-mono)] text-[var(--ink-800)] outline-none focus:border-[var(--accent)]"
            style={{ fontSize: 'var(--text-mono-sm)' }}
          />
        </label>
        <label className="flex flex-col gap-1">
          <span className="label">To</span>
          <input
            name="to"
            defaultValue={to}
            placeholder="npm:qs"
            className="h-8 w-56 rounded-[var(--radius-sm)] border border-[var(--ink-400)] bg-[var(--ink-100)] px-2.5 font-[family-name:var(--font-mono)] text-[var(--ink-800)] outline-none focus:border-[var(--accent)]"
            style={{ fontSize: 'var(--text-mono-sm)' }}
          />
        </label>
        <Button type="submit" variant="primary">
          Find paths
        </Button>
      </form>

      {!from && !to && (
        <Panel className="mt-4">
          <div className="px-4 py-5">
            <p className="label">Try one of these</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {EXAMPLES.map((example) => (
                <Button key={example.label} onClick={() => run(example.from, example.to)}>
                  {example.label}
                </Button>
              ))}
            </div>
          </div>
        </Panel>
      )}

      {from && to && (
        <Panel className="mt-4" title="Results">
          {query.isLoading && <SkeletonRows rows={3} height={64} />}
          {query.isError && (
            <div className="p-4">
              <ErrorCard
                message={(query.error as ApiError).message}
                detail={(query.error as ApiError).detail}
                onRetry={() => void query.refetch()}
              />
            </div>
          )}
          {query.data && query.data.data.paths.length === 0 && (
            <EmptyState
              title={`No connection within ${depth} hops.`}
              body={
                <>
                  Nothing links <Mono>{from}</Mono> to <Mono>{to}</Mono> along dependency,
                  advisory, licence or maintainer edges.
                </>
              }
            />
          )}
          {query.data && query.data.data.paths.length > 0 && (
            <ul>
              {query.data.data.paths.map((path, index) => (
                <li
                  key={index}
                  className="border-b border-[var(--ink-300)] px-4 py-3 last:border-b-0"
                >
                  <div className="flex items-center gap-2">
                    <p className="label">Path {index + 1}</p>
                    <Badge>{path.hops} hops</Badge>
                  </div>
                  <div className="mt-2 flex flex-wrap items-center gap-1.5">
                    {path.nodes.map((node, nodeIndex) => (
                      <span key={node.id} className="flex items-center gap-1.5">
                        {nodeIndex > 0 && (
                          <span className="text-[var(--ink-500)]" aria-hidden="true">
                            →
                          </span>
                        )}
                        <Mono
                          className={
                            nodeIndex === path.nodes.length - 1
                              ? 'text-[var(--accent)]'
                              : 'text-[var(--ink-800)]'
                          }
                        >
                          {node.name}
                          {node.version ? `@${node.version}` : ''}
                        </Mono>
                      </span>
                    ))}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      )}
    </div>
  )
}
