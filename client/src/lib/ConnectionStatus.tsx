/**
 * Connection status.
 *
 * Drives the outage experience in docs/AppFlow.md §3.3. The governing rule:
 * a connection loss NEVER clears the screen. Data already fetched stays,
 * marked stale, while this polls for recovery with backoff.
 *
 * Also handles the free-tier cold start: if health hasn't answered within
 * 3 s of a cold load, we say "waking the API" rather than showing a bare
 * spinner. A reviewer who hits an unexplained 30 s wait concludes the app is
 * broken; one who reads "waking up" concludes it's on a free tier.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { fetchHealth } from './api/client'
import type { HealthResponse } from './api/types'

export type ConnectionState =
  | 'connecting' // first probe in flight
  | 'waking' // slow first probe — free tier cold start
  | 'online'
  | 'offline' // unreachable, retrying
  | 'misconfigured' // credentials/config wrong — retrying is pointless

interface ConnectionContextValue {
  state: ConnectionState
  health: HealthResponse | null
  /** Seconds until the next automatic retry; null when not counting down. */
  retryInSeconds: number | null
  lastConnectedAt: Date | null
  retryNow: () => void
}

const ConnectionContext = createContext<ConnectionContextValue | null>(null)

/** 5s → 10s → 20s → 30s (capped). Rare enough not to hammer a free tier. */
const BACKOFF_MS = [5_000, 10_000, 20_000, 30_000] as const
const WAKING_THRESHOLD_MS = 3_000

export function ConnectionStatusProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()

  const [state, setState] = useState<ConnectionState>('connecting')
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [retryInSeconds, setRetryInSeconds] = useState<number | null>(null)
  const [lastConnectedAt, setLastConnectedAt] = useState<Date | null>(null)

  const failureCount = useRef(0)
  const wasOffline = useRef(false)
  const timers = useRef<number[]>([])

  const clearTimers = useCallback(() => {
    timers.current.forEach(window.clearTimeout)
    timers.current = []
  }, [])

  const probe = useCallback(async () => {
    clearTimers()
    setRetryInSeconds(null)

    // Only claim "waking" on a cold start, not on a mid-session drop —
    // during a drop the user already knows the connection went away.
    const wakingTimer = window.setTimeout(() => {
      setState((current) => (current === 'connecting' ? 'waking' : current))
    }, WAKING_THRESHOLD_MS)
    timers.current.push(wakingTimer)

    const { ok, body } = await fetchHealth()
    window.clearTimeout(wakingTimer)
    setHealth(body)

    if (ok && body?.status === 'healthy') {
      failureCount.current = 0
      setState('online')
      setLastConnectedAt(new Date())

      // On recovery, invalidate everything so stale views refetch and the
      // stale marks clear on their own.
      if (wasOffline.current) {
        wasOffline.current = false
        void queryClient.invalidateQueries()
      }
      return
    }

    wasOffline.current = true

    // A credential or configuration fault is an operator error. Surface it
    // and stop retrying — hammering a wrong password is pointless and, on a
    // free tier, actively harmful.
    if (body?.code === 'DB_CONFIG') {
      setState('misconfigured')
      return
    }

    setState('offline')

    const delay = BACKOFF_MS[Math.min(failureCount.current, BACKOFF_MS.length - 1)] ?? 30_000
    failureCount.current += 1

    let remaining = Math.ceil(delay / 1000)
    setRetryInSeconds(remaining)

    const countdown = window.setInterval(() => {
      remaining -= 1
      setRetryInSeconds(remaining > 0 ? remaining : null)
      if (remaining <= 0) window.clearInterval(countdown)
    }, 1000)
    timers.current.push(countdown)
    timers.current.push(window.setTimeout(() => void probe(), delay))
  }, [clearTimers, queryClient])

  const retryNow = useCallback(() => {
    failureCount.current = 0
    setState('connecting')
    void probe()
  }, [probe])

  useEffect(() => {
    void probe()
    return clearTimers
  }, [probe, clearTimers])

  return (
    <ConnectionContext.Provider
      value={{ state, health, retryInSeconds, lastConnectedAt, retryNow }}
    >
      {children}
    </ConnectionContext.Provider>
  )
}

export function useConnection(): ConnectionContextValue {
  const context = useContext(ConnectionContext)
  if (!context) {
    throw new Error('useConnection must be used inside <ConnectionStatusProvider>')
  }
  return context
}
