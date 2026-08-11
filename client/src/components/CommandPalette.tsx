import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { api, type SearchRow } from '@/lib/api/endpoints'
import { Badge, Mono } from './ui'

const SUGGESTIONS = [
  { label: 'CVE-2021-23337', hint: 'the headline advisory', to: '/advisories/CVE-2021-23337' },
  { label: 'billing-api', hint: 'a critical service', to: '/services/billing-api' },
  { label: 'lodash', hint: 'a package', to: '/packages/npm:lodash' },
]

function routeFor(row: SearchRow): string {
  switch (row.kind) {
    case 'Advisory':
      return `/advisories/${row.id}`
    case 'Service':
      return `/services/${row.id}`
    case 'Package':
      return `/packages/${row.id}`
    default:
      return `/packages?q=${encodeURIComponent(row.name)}`
  }
}

export function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [term, setTerm] = useState('')
  const [debounced, setDebounced] = useState('')
  const [active, setActive] = useState(0)
  const navigate = useNavigate()

  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(term), 180)
    return () => window.clearTimeout(timer)
  }, [term])

  useEffect(() => {
    if (!open) {
      setTerm('')
      setDebounced('')
      setActive(0)
    }
  }, [open])

  const query = useQuery({
    queryKey: ['search', debounced],
    queryFn: () => api.search(debounced),
    enabled: open && debounced.trim().length >= 2,
  })

  const rows = query.data?.data.items ?? []

  useEffect(() => {
    if (!open) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
      if (event.key === 'ArrowDown') {
        event.preventDefault()
        setActive((i) => Math.min(i + 1, rows.length - 1))
      }
      if (event.key === 'ArrowUp') {
        event.preventDefault()
        setActive((i) => Math.max(i - 1, 0))
      }
      if (event.key === 'Enter' && rows[active]) {
        event.preventDefault()
        navigate(routeFor(rows[active]))
        onClose()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, rows, active, navigate, onClose])

  if (!open) return null

  return (
    <div className="fixed inset-0" style={{ zIndex: 'var(--z-overlay)' }}>
      <button
        type="button"
        aria-label="Close search"
        onClick={onClose}
        className="absolute inset-0 bg-[var(--ink-000)]/60 backdrop-blur-[2px]"
      />
      {/* Upper-third optical centre — a vertically centred modal sits too low
          for a search interaction. */}
      <div
        role="dialog"
        aria-label="Search"
        className="absolute left-1/2 top-[88px] w-full max-w-[640px] -translate-x-1/2 overflow-hidden rounded-[var(--radius-lg)] border border-[var(--ink-400)] bg-[var(--ink-100)]"
        style={{ boxShadow: 'var(--shadow-overlay)' }}
      >
        <input
          autoFocus
          value={term}
          onChange={(event) => {
            setTerm(event.target.value)
            setActive(0)
          }}
          placeholder="Search advisories, services, packages, maintainers…"
          className="h-12 w-full border-b border-[var(--ink-300)] bg-transparent px-4 text-[var(--ink-900)] outline-none placeholder:text-[var(--ink-600)]"
          style={{ fontSize: 'var(--text-body)' }}
        />

        <div className="max-h-[380px] overflow-auto">
          {term.trim().length < 2 && (
            <div className="p-2">
              <p className="label px-2 py-1.5">Try</p>
              {SUGGESTIONS.map((item) => (
                <button
                  key={item.label}
                  type="button"
                  onClick={() => {
                    navigate(item.to)
                    onClose()
                  }}
                  className="flex w-full items-center gap-3 rounded-[var(--radius-xs)] px-2 py-2 text-left hover:bg-[var(--ink-200)]"
                >
                  <Mono className="text-[var(--ink-800)]">{item.label}</Mono>
                  <span
                    className="text-[var(--ink-600)]"
                    style={{ fontSize: 'var(--text-xs)' }}
                  >
                    {item.hint}
                  </span>
                </button>
              ))}
            </div>
          )}

          {term.trim().length >= 2 && query.isLoading && (
            <p
              className="px-4 py-4 text-[var(--ink-600)]"
              style={{ fontSize: 'var(--text-sm)' }}
            >
              Searching…
            </p>
          )}

          {term.trim().length >= 2 && query.data && rows.length === 0 && (
            <div className="px-4 py-5">
              <p className="text-[var(--ink-800)]" style={{ fontSize: 'var(--text-sm)' }}>
                No match for &ldquo;{debounced}&rdquo;.
              </p>
              <p
                className="mt-1 text-[var(--ink-600)]"
                style={{ fontSize: 'var(--text-xs)' }}
              >
                Searched advisories, services, packages and maintainers.
              </p>
            </div>
          )}

          {rows.length > 0 && (
            <ul className="p-2">
              {rows.map((row, index) => (
                <li key={`${row.kind}-${row.id}`}>
                  <button
                    type="button"
                    onMouseEnter={() => setActive(index)}
                    onClick={() => {
                      navigate(routeFor(row))
                      onClose()
                    }}
                    className="flex w-full items-center gap-3 rounded-[var(--radius-xs)] px-2 py-2 text-left"
                    style={
                      active === index
                        ? {
                            background: 'var(--ink-200)',
                            boxShadow: 'inset 2px 0 0 var(--accent)',
                          }
                        : undefined
                    }
                  >
                    <Badge>{row.kind}</Badge>
                    <span className="min-w-0 flex-1">
                      <Mono className="text-[var(--ink-900)]">{row.name}</Mono>
                      {row.detail && (
                        <span
                          className="ml-2 text-[var(--ink-600)]"
                          style={{ fontSize: 'var(--text-xs)' }}
                        >
                          {row.detail.slice(0, 60)}
                        </span>
                      )}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <footer className="flex items-center gap-4 border-t border-[var(--ink-300)] px-4 py-2">
          {['↑↓ navigate', '⏎ open', 'esc close'].map((hint) => (
            <span
              key={hint}
              className="text-[var(--ink-600)]"
              style={{ fontSize: 'var(--text-xs)' }}
            >
              {hint}
            </span>
          ))}
        </footer>
      </div>
    </div>
  )
}
