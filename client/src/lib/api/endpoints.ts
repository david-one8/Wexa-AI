import { apiGet } from './client'
import type {
  Advisory,
  BlastRadius,
  DependencyScope,
  EstateStats,
  Severity,
} from './types'

export interface Paged<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
}

export interface AdvisoryRow extends Advisory {
  packages: string[]
  affectedVersions: number
}

export interface ServiceRow {
  serviceId: string
  serviceName: string
  slug: string
  tier: 'critical' | 'high' | 'standard'
  internetFacing: boolean
  directCount: number
  closureSize: number
  team: string | null
  advisoryCount: number
  riskScore: number
}

export interface ServiceProfile {
  serviceId: string
  serviceName: string
  slug: string
  description: string
  tier: 'critical' | 'high' | 'standard'
  internetFacing: boolean
  language: string
  repoUrl: string
  lastDeployedAt: string
  team: string | null
  slack: string | null
  directCount: number
  closureSize: number
  maxDepth: number
  advisoryCount: number
  criticalCount: number
  worstCvss: number | null
  riskySignalCount: number
}

export interface DependencyRow {
  versionId: string
  version: string
  packageName: string
  packageId: string
  scope: DependencyScope
  declaredRange: string
  childCount: number
  advisories: { id: string; severity: Severity }[]
}

export interface PackageRow {
  id: string
  name: string
  ecosystem: string
  description: string
  weeklyDownloads: number
  isDeprecated: boolean
  versionCount: number
  vulnerableVersions: number
}

export interface BusFactorRow {
  packageName: string
  packageId: string
  weeklyDownloads: number
  maintainer: string
  maintainerSince: string
  newAccount: boolean
  serviceCount: number
  services: string[]
  criticalCount: number
}

export interface LicenseRow {
  serviceName: string
  slug: string
  tier: string
  license: string
  licenseCategory: string
  contaminantPackage: string
  contaminantVersion: string
  depth: number
  enteredVia: string
  chain: { id: string; package: string; version: string }[]
}

export interface PackageDetail {
  id: string
  name: string
  ecosystem: string
  description: string
  repoUrl: string
  weeklyDownloads: number
  isDeprecated: boolean
  dependentServices: number
  license: { id: string; category: string } | null
  versions: {
    id: string
    version: string
    publishedAt: string
    isDeprecated: boolean
    hasInstallScript: boolean
    advisories: { id: string; severity: Severity }[]
  }[]
  maintainers: {
    handle: string
    role: string
    twoFactorEnabled: boolean
    accountCreatedAt: string
  }[]
}

export interface ChokePointRow {
  packageName: string
  packageId: string
  servicesOnPath: number
  advisoriesRoutedThrough: number
  chokeScore: number
}

export interface SearchRow {
  id: string
  name: string
  detail: string | null
  kind: 'Advisory' | 'Service' | 'Package' | 'Maintainer'
  badge: string | null
}

export interface PathRow {
  nodes: { id: string; label: string; name: string; version?: string }[]
  edges: { type: string; scope?: string; range?: string }[]
  hops: number
}

export interface UpgradePlan {
  fromId: string
  fromVersion: string
  packageName: string
  toId: string | null
  toVersion: string | null
  releasesAhead: number | null
  crossesMajor: boolean
  parentCount: number
  plan: {
    action: 'lockfile-refresh' | 'manifest-change' | 'no-fix-available'
    target: string | null
    toVersion: string | null
    releasesAhead: number | null
    crossesMajor: boolean
    satisfiedByExistingRange: boolean
    blockers: { parentName: string | null; parentId: string; range: string | null }[]
    steps: string[]
  }
}

export const api = {
  stats: () => apiGet<EstateStats>('/meta/stats'),

  search: (q: string) => apiGet<{ items: SearchRow[] }>('/search', { q }),

  querySource: (name: string) =>
    apiGet<{ name: string; source: string }>(`/meta/query/${name}`),

  advisories: (params: {
    severity?: string | undefined
    q?: string | undefined
    exploitOnly?: boolean | undefined
    page?: number | undefined
    pageSize?: number | undefined
  }) => apiGet<Paged<AdvisoryRow>>('/advisories', params),

  advisory: (id: string) => apiGet<Record<string, unknown>>(`/advisories/${id}`),

  blastRadius: (id: string, scopes: DependencyScope[]) =>
    apiGet<BlastRadius & { unexposed: { slug: string; serviceName: string }[] }>(
      `/advisories/${id}/blast-radius`,
      { scopes },
    ),

  upgradePlan: (advisoryId: string, versionId: string) =>
    apiGet<UpgradePlan>(`/advisories/${advisoryId}/upgrade/${versionId}`),

  services: () => apiGet<{ items: ServiceRow[] }>('/services'),

  service: (slug: string, scopes: DependencyScope[]) =>
    apiGet<ServiceProfile>(`/services/${slug}`, { scopes }),

  serviceDependencies: (slug: string, scopes: DependencyScope[], versionId?: string) =>
    apiGet<{ items: DependencyRow[] }>(`/services/${slug}/dependencies`, {
      scopes,
      versionId,
    }),

  serviceAdvisories: (slug: string, scopes: DependencyScope[]) =>
    apiGet<{
      items: {
        id: string
        summary: string
        severity: Severity
        cvssScore: number
        exploitKnown: boolean
        depth: number
        viaPackage: string
      }[]
      scopeDiff: {
        runtimeCount?: number
        devOnlyCount?: number
        devOnlyAdvisories?: string[]
      }
    }>(`/services/${slug}/advisories`, { scopes }),

  packages: (params: {
    q?: string | undefined
    ecosystem?: string | undefined
    page?: number | undefined
    pageSize?: number | undefined
  }) => apiGet<Paged<PackageRow>>('/packages', params),

  package: (id: string) => apiGet<PackageDetail>(`/packages/${id}`),

  packageDependents: (id: string) =>
    apiGet<{ items: { serviceName: string; slug: string; tier: string; hops: number; chain: string[] }[] }>(
      `/packages/${id}/dependents`,
    ),

  busFactor: () => apiGet<{ items: BusFactorRow[] }>('/risk/maintainers'),

  licenses: () => apiGet<{ items: LicenseRow[] }>('/risk/licenses'),

  chokePoints: () => apiGet<{ items: ChokePointRow[] }>('/risk/choke-points'),

  path: (from: string, to: string, maxDepth: number) =>
    apiGet<{ paths: PathRow[] }>('/graph/path', { from, to, maxDepth }),
}
