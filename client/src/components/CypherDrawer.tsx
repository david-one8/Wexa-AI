import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api/endpoints'
import { Button, Mono } from './ui'

/** Highlights parameters in the accent colour. `$advisoryId` glowing against
 *  neutral keywords is a visual argument that no string was concatenated —
 *  the security property is rendered, not claimed. */
function highlight(source: string) {
  const tokens = source.split(/(\$[A-Za-z_][A-Za-z0-9_]*|\/\/[^\n]*|'[^']*')/g)
  return tokens.map((token, index) => {
    if (token.startsWith('$')) {
      return (
        <span key={index} style={{ color: 'var(--accent)' }}>
          {token}
        </span>
      )
    }
    if (token.startsWith('//')) {
      return (
        <span key={index} style={{ color: 'var(--ink-600)', fontStyle: 'italic' }}>
          {token}
        </span>
      )
    }
    if (token.startsWith("'")) {
      return (
        <span key={index} style={{ color: 'var(--sev-low)' }}>
          {token}
        </span>
      )
    }
    return (
      <span key={index} style={{ color: 'var(--ink-700)' }}>
        {token}
      </span>
    )
  })
}

export function CypherDrawer({
  queryName,
  elapsedMs,
  rowCount,
  onClose,
}: {
  queryName: string
  elapsedMs?: number
  rowCount?: number
  onClose: () => void
}) {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['query-source', queryName],
    queryFn: () => api.querySource(queryName),
  })

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <div className="fixed inset-0" style={{ zIndex: 'var(--z-drawer)' }}>
      <button
        type="button"
        aria-label="Close"
        onClick={onClose}
        className="absolute inset-0 bg-[var(--ink-000)]/60"
      />
      <aside
        className="absolute inset-y-0 right-0 flex w-full max-w-[560px] flex-col rounded-l-[var(--radius-lg)] border-l border-[var(--ink-400)] bg-[var(--ink-100)]"
        style={{ boxShadow: 'var(--shadow-overlay)' }}
      >
        <header className="flex h-12 shrink-0 items-center justify-between border-b border-[var(--ink-300)] px-4">
          <Mono className="text-[var(--ink-800)]">{queryName}.cypher</Mono>
          <div className="flex items-center gap-3">
            {elapsedMs !== undefined && (
              <span className="text-[var(--ink-600)]" style={{ fontSize: 'var(--text-xs)' }}>
                {Math.round(elapsedMs)} ms · {rowCount ?? 0} rows
              </span>
            )}
            <Button variant="ghost" size="sm" onClick={onClose}>
              Close
            </Button>
          </div>
        </header>

        <div className="min-h-0 flex-1 overflow-auto p-4">
          {isLoading && <div className="skeleton h-64 w-full" />}
          {isError && (
            <p className="text-[var(--ink-700)]" style={{ fontSize: 'var(--text-sm)' }}>
              Could not load the query source.
            </p>
          )}
          {data && (
            <pre
              className="overflow-x-auto whitespace-pre rounded-[var(--radius-xs)] border border-[var(--ink-300)] bg-[var(--ink-050)] p-3"
              style={{ fontSize: 'var(--text-mono-sm)', lineHeight: 1.6 }}
            >
              {highlight(data.data.source)}
            </pre>
          )}
        </div>

        <footer className="shrink-0 border-t border-[var(--ink-300)] px-4 py-3">
          <p className="text-[var(--ink-600)]" style={{ fontSize: 'var(--text-xs)' }}>
            This is the exact statement executed for the view on screen, loaded from
            its <Mono>.cypher</Mono> file. Values in{' '}
            <span style={{ color: 'var(--accent)' }}>ember</span> are bound parameters —
            never string-concatenated. Display only; the drawer cannot execute anything.
          </p>
        </footer>
      </aside>
    </div>
  )
}

export function ViewCypherButton({ onClick }: { onClick: () => void }) {
  return (
    <Button variant="ghost" size="sm" onClick={onClick}>
      View Cypher
    </Button>
  )
}
