/**
 * HTTP client.
 *
 * One job beyond fetching: turn every possible failure — HTTP error, network
 * drop, timeout, malformed body — into an ApiError carrying an explicit
 * `retryable` flag. Nothing downstream ever inspects a status code to decide
 * whether to retry.
 *
 * See docs/TechSpecification.md §8 and docs/Rules.md §6.2
 */

import type { Envelope, ErrorBody, ErrorCode, ResponseMeta } from './types'

const BASE_URL = import.meta.env['VITE_API_BASE_URL'] ?? ''

/** Long enough for a depth-8 traversal on a burstable 0.5 vCPU instance,
 *  plus the ~330 ms network floor measured against the c0 tier. */
const DEFAULT_TIMEOUT_MS = 30_000

export class ApiError extends Error {
  readonly code: ErrorCode
  readonly detail: string | null
  readonly retryable: boolean
  readonly retryAfterMs: number | null
  readonly requestId: string
  readonly status: number

  constructor(body: ErrorBody, status: number) {
    super(body.message)
    this.name = 'ApiError'
    this.code = body.code
    this.detail = body.detail
    this.retryable = body.retryable
    this.retryAfterMs = body.retryAfterMs
    this.requestId = body.requestId
    this.status = status
  }

  /** True when the whole app should flip to the offline experience rather
   *  than showing an inline error on one panel. */
  get isConnectionFailure(): boolean {
    return this.code === 'DB_UNREACHABLE' || this.code === 'NETWORK'
  }
}

function networkError(message: string, detail: string): ApiError {
  return new ApiError(
    {
      code: 'NETWORK',
      message,
      detail,
      retryable: true,
      retryAfterMs: 3000,
      requestId: 'client',
    },
    0,
  )
}

export interface RequestOptions {
  signal?: AbortSignal
  timeoutMs?: number
}

export interface ApiResult<T> {
  data: T
  meta: ResponseMeta
}

export async function apiGet<T>(
  path: string,
  params?: Record<string, string | number | boolean | string[] | undefined | null>,
  options: RequestOptions = {},
): Promise<ApiResult<T>> {
  const url = new URL(`${BASE_URL}/api${path}`, window.location.origin)

  for (const [key, value] of Object.entries(params ?? {})) {
    if (value === undefined || value === null) continue
    url.searchParams.set(key, Array.isArray(value) ? value.join(',') : String(value))
  }

  // Every request is abortable so navigating away cancels an in-flight
  // traversal instead of leaving it consuming the instance's single vCPU.
  const timeout = new AbortController()
  const timer = window.setTimeout(() => timeout.abort(), options.timeoutMs ?? DEFAULT_TIMEOUT_MS)

  const signal = options.signal
    ? AbortSignal.any([options.signal, timeout.signal])
    : timeout.signal

  let response: Response
  try {
    response = await fetch(url, {
      signal,
      headers: { Accept: 'application/json' },
    })
  } catch (cause) {
    window.clearTimeout(timer)

    // A caller-initiated abort is not an error — let it propagate so
    // TanStack Query can discard the request silently.
    if (options.signal?.aborted) throw cause

    if (timeout.signal.aborted) {
      throw new ApiError(
        {
          code: 'QUERY_TIMEOUT',
          message: 'The request took too long.',
          detail: `No response within ${(options.timeoutMs ?? DEFAULT_TIMEOUT_MS) / 1000}s.`,
          retryable: false,
          retryAfterMs: null,
          requestId: 'client',
        },
        0,
      )
    }

    throw networkError(
      "Can't reach the server.",
      cause instanceof Error ? cause.message : 'Network request failed.',
    )
  } finally {
    window.clearTimeout(timer)
  }

  const rawBody = await response.text()

  if (!response.ok) {
    let parsed: unknown
    try {
      parsed = JSON.parse(rawBody)
    } catch {
      // A non-JSON 5xx is a proxy or platform page, not our API — which in
      // practice means the API is down. Report it as a connection failure so
      // the UI shows the outage experience rather than a puzzling
      // "unreadable response".
      throw networkError(
        response.status >= 500
          ? "Can't reach the server."
          : 'The server returned an unreadable response.',
        `HTTP ${response.status}. The response was not JSON — the API may be down or restarting.`,
      )
    }

    const error = (parsed as { error?: ErrorBody }).error
    if (error?.code) throw new ApiError(error, response.status)

    // A non-enveloped error (a proxy, a 502 from the platform) still has to
    // land in the taxonomy rather than falling through as `unknown`.
    throw new ApiError(
      {
        code: response.status >= 500 ? 'INTERNAL' : 'INVALID_PARAM',
        message:
          response.status >= 500
            ? 'The server failed to handle this request.'
            : 'The request was rejected.',
        detail: `HTTP ${response.status}.`,
        retryable: response.status >= 500,
        retryAfterMs: response.status >= 500 ? 3000 : null,
        requestId: response.headers.get('X-Request-Id') ?? 'unknown',
      },
      response.status,
    )
  }

  let envelope: Envelope<T>
  try {
    envelope = JSON.parse(rawBody) as Envelope<T>
  } catch {
    throw networkError(
      'The server returned an unreadable response.',
      'Response body was not valid JSON.',
    )
  }

  return { data: envelope.data, meta: envelope.meta }
}

/**
 * Health is the one endpoint that is NOT enveloped — it must stay readable
 * when the rest of the stack is failing, and it returns 503 as a normal
 * outcome rather than an exception.
 */
export async function fetchHealth(
  options: RequestOptions = {},
): Promise<{ ok: boolean; body: import('./types').HealthResponse | null }> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), options.timeoutMs ?? 10_000)

  try {
    const response = await fetch(`${BASE_URL}/api/health`, {
      signal: options.signal ?? controller.signal,
      headers: { Accept: 'application/json' },
    })
    const body = (await response.json()) as import('./types').HealthResponse
    return { ok: response.ok, body }
  } catch {
    return { ok: false, body: null }
  } finally {
    window.clearTimeout(timer)
  }
}
