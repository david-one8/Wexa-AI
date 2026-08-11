/**
 * API contract types. Mirrors server/app/schemas/.
 *
 * Kept hand-written rather than generated: the surface is 21 endpoints and
 * a generator would add a build step and a dependency for very little.
 * If these drift from the server, the contract tests catch it.
 */

/* ─── Envelope ──────────────────────────────────────────────────────── */

export interface ResponseMeta {
  queryName: string
  elapsedMs: number
  rowCount: number
  cached: boolean
  /** True when a LIMIT clipped the result. Drives an explicit
   *  "showing 250 of 1,204" notice rather than a silent lie. */
  truncated: boolean
}

export interface Envelope<T> {
  data: T
  meta: ResponseMeta
}

/* ─── Errors ────────────────────────────────────────────────────────── */

export type ErrorCode =
  | 'DB_UNREACHABLE'
  | 'DB_CONFIG'
  | 'QUERY_TIMEOUT'
  | 'QUERY_FAILED'
  | 'NOT_FOUND'
  | 'INVALID_PARAM'
  | 'RATE_LIMITED'
  | 'INTERNAL'
  | 'NETWORK'

export interface ErrorBody {
  code: ErrorCode
  /** Written for a human. This is what the UI displays. */
  message: string
  /** Diagnostic, host-redacted. Shown only in a collapsible. */
  detail: string | null
  /** The client reads THIS field and never infers retryability from a
   *  status code. That inference is where "retry a bad password forty
   *  times" bugs come from. */
  retryable: boolean
  retryAfterMs: number | null
  requestId: string
}

/* ─── Health ────────────────────────────────────────────────────────── */

export interface HealthResponse {
  status: 'healthy' | 'degraded'
  database: 'up' | 'down'
  code: string
  message: string
  latencyMs: number | null
  detail: string | null
  environment: string
}

/* ─── Domain ────────────────────────────────────────────────────────── */

export type Severity = 'critical' | 'high' | 'moderate' | 'low'
export type ServiceTier = 'critical' | 'high' | 'standard'
export type DependencyScope = 'runtime' | 'dev'
export type LicenseCategory =
  | 'permissive'
  | 'weak-copyleft'
  | 'strong-copyleft'
  | 'proprietary'
  | 'unknown'

export interface EstateStats {
  services: number
  packages: number
  versions: number
  advisories: number
  relationships: number
  criticalServices: number
  criticalAdvisories: number
}

export interface Advisory {
  id: string
  summary: string
  severity: Severity
  cvssScore: number
  exploitKnown: boolean
  publishedAt: string
}

export interface ChainNode {
  id: string
  package: string
  version: string
  vulnerable?: boolean
}

export interface Remediation {
  target: string
  releasesAhead: number
  crossesMajor: boolean
  satisfiedByExistingRange: boolean
  action: 'lockfile-refresh' | 'manifest-change' | 'no-fix-available'
}

export interface ExposedService {
  serviceId: string
  serviceName: string
  slug: string
  tier: ServiceTier
  internetFacing: boolean
  team: string | null
  hops: number
  pathCount: number
  riskScore: number
  introducedBy: string
  chain: ChainNode[]
  remediation: Remediation | null
}

export interface GraphNode {
  id: string
  label: 'Service' | 'Package' | 'Version' | 'Advisory' | 'Maintainer' | 'License'
  name: string
  version?: string
  tier?: ServiceTier
  depth: number
  vulnerable?: boolean
}

export interface GraphEdge {
  source: string
  target: string
  type: string
  scope?: DependencyScope
  range?: string
}

export interface GraphPayload {
  nodes: GraphNode[]
  edges: GraphEdge[]
  truncated: boolean
}

export interface BlastRadiusSummary {
  servicesExposed: number
  servicesTotal: number
  criticalTierExposed: number
  internetFacingExposed: number
  minHops: number | null
  maxHops: number | null
  scopes: DependencyScope[]
}

export interface BlastRadius {
  advisory: Advisory
  summary: BlastRadiusSummary
  exposed: ExposedService[]
  unexposedCount: number
  graph: GraphPayload
}
