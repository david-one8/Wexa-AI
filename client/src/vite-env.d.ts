/// <reference types="vite/client" />

/**
 * Typed environment. Declared explicitly rather than relying on the default
 * index signature, so a typo in an env var name is a compile error.
 */
interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
