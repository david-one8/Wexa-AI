/**
 * TanStack Query configuration.
 *
 * The retry policy reads `error.retryable` from the server rather than
 * inferring it from a status code — so a 503 (instance asleep) retries and
 * a 500 DB_CONFIG (bad password) does not.
 *
 * See docs/Rules.md §6.2
 */

import { QueryClient } from '@tanstack/react-query'
import { ApiError } from './api/client'

/** Backoff: 1s → 2s → 4s, capped. Matches docs/TechSpecification.md §8.4. */
const MAX_RETRIES = 3

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (failureCount, error) => {
        if (failureCount >= MAX_RETRIES) return false
        if (error instanceof ApiError) return error.retryable
        return false
      },
      retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 8000),

      // The seeded graph is static, so refetching on every window focus
      // would spend the free tier's single vCPU for no new information.
      refetchOnWindowFocus: false,
      staleTime: 60_000,
      gcTime: 5 * 60_000,
    },
  },
})
