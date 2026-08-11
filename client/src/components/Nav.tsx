/**
 * Application navigation.
 *
 * Six destinations and one overlay. That is the whole application — a tool
 * with a "more" menu is a tool whose author couldn't decide what mattered.
 *
 * See docs/AppFlow.md §1 and docs/Design.md §6.8
 */

import { NavLink } from 'react-router-dom'
import { useConnection } from '@/lib/ConnectionStatus'

const DESTINATIONS = [
  { to: '/', label: 'Overview', end: true },
  { to: '/advisories', label: 'Advisories', end: false },
  { to: '/services', label: 'Services', end: false },
  { to: '/packages', label: 'Packages', end: false },
  { to: '/risk', label: 'Risk', end: false },
  { to: '/paths', label: 'Paths', end: false },
] as const

export function Nav({ onSearch }: { onSearch: () => void }) {
  return (
    <nav
      aria-label="Main"
      className="sticky top-0 flex h-[var(--nav-height)] items-center gap-6 border-b border-[var(--ink-300)] bg-[var(--ink-050)] px-6"
      style={{ zIndex: 'var(--z-nav)' }}
    >
      <NavLink to="/" className="flex shrink-0 items-center gap-2">
        {/* The wordmark: a filled square for the canopy, a hollow one for
            what sits beneath it. The product's whole idea in 12px. */}
        <span className="flex items-center gap-[3px]" aria-hidden="true">
          <span className="size-2 bg-[var(--accent)]" />
          <span className="size-2 border border-[var(--ink-500)]" />
        </span>
        <span className="font-[family-name:var(--font-display)] text-[length:var(--text-h3)] font-semibold tracking-[var(--tracking-h2)] text-[var(--ink-900)]">
          understory
        </span>
      </NavLink>

      <ul className="flex items-center gap-1">
        {DESTINATIONS.map((destination) => (
          <li key={destination.to}>
            <NavLink
              to={destination.to}
              end={destination.end}
              className={({ isActive }) =>
                [
                  'relative flex h-[var(--nav-height)] items-center px-3 text-[length:var(--text-sm)] transition-colors duration-[var(--dur-fast)]',
                  isActive
                    ? 'text-[var(--ink-900)] after:absolute after:inset-x-3 after:bottom-0 after:h-0.5 after:bg-[var(--accent)]'
                    : 'text-[var(--ink-700)] hover:text-[var(--ink-900)]',
                ].join(' ')
              }
            >
              {destination.label}
            </NavLink>
          </li>
        ))}
      </ul>

      <div className="ml-auto flex items-center gap-4">
        <SearchTrigger onClick={onSearch} />
        <ConnectionPill />
      </div>
    </nav>
  )
}

function SearchTrigger({ onClick }: { onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="flex items-center gap-2 rounded-[var(--radius-sm)] border border-[var(--ink-400)] bg-[var(--ink-100)] px-2.5 py-1.5 text-[length:var(--text-sm)] text-[var(--ink-600)] transition-colors duration-[var(--dur-fast)] hover:border-[var(--ink-500)] hover:text-[var(--ink-700)]"
    >
      <span>Search</span>
      <kbd className="font-[family-name:var(--font-mono)] text-[length:var(--text-mono-sm)] text-[var(--ink-600)]">
        ⌘K
      </kbd>
    </button>
  )
}

function ConnectionPill() {
  const { state, health } = useConnection()

  const presentation = {
    online: { colour: 'var(--sev-none)', text: 'live' },
    connecting: { colour: 'var(--ink-500)', text: 'connecting' },
    waking: { colour: 'var(--sev-moderate)', text: 'waking' },
    offline: { colour: 'var(--sev-critical)', text: 'offline' },
    misconfigured: { colour: 'var(--sev-critical)', text: 'config error' },
  }[state]

  return (
    <span
      className="flex items-center gap-2 text-[length:var(--text-xs)] text-[var(--ink-600)]"
      title={
        health?.latencyMs != null
          ? `Graph responded in ${health.latencyMs} ms`
          : (health?.message ?? undefined)
      }
    >
      <span
        className="size-1.5 rounded-[var(--radius-full)]"
        style={{ background: presentation.colour }}
        aria-hidden="true"
      />
      {presentation.text}
    </span>
  )
}
