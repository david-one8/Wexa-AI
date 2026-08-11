import { useEffect, useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Nav } from '@/components/Nav'
import { StatusBar } from '@/components/StatusBar'
import { CommandPalette } from '@/components/CommandPalette'

export function App() {
  const [paletteOpen, setPaletteOpen] = useState(false)

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        setPaletteOpen((open) => !open)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  return (
    <>
      <a href="#main" className="skip-link">
        Skip to content
      </a>

      <Nav onSearch={() => setPaletteOpen(true)} />
      <StatusBar />

      <main id="main" className="mx-auto w-full max-w-[var(--content-max)] flex-1 px-6 py-8">
        <Outlet />
      </main>

      <footer className="mx-auto w-full max-w-[var(--content-max)] px-6 pb-8 pt-4 text-[var(--ink-600)]"
        style={{ fontSize: 'var(--text-xs)' }}>
        Understory reports <em>dependency</em> reachability, not call-graph reachability.
        Estate data is realistic but fictional — not a real vulnerability report.
      </footer>

      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />
    </>
  )
}
