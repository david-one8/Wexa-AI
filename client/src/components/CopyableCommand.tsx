/**
 * A shell command with a copy affordance.
 *
 * The icon becomes a check for 1.2s on success. No toast — a toast for a
 * copy is noise. See docs/Design.md §6.8
 */

import { useEffect, useRef, useState } from 'react'

export function CopyableCommand({ command }: { command: string }) {
  const [copied, setCopied] = useState(false)
  const timer = useRef<number | undefined>(undefined)

  useEffect(() => () => window.clearTimeout(timer.current), [])

  async function copy() {
    try {
      await navigator.clipboard.writeText(command)
      setCopied(true)
      window.clearTimeout(timer.current)
      timer.current = window.setTimeout(() => setCopied(false), 1200)
    } catch {
      // Clipboard permission denied — the command is selectable on screen,
      // so there is nothing useful to say. Failing silently is correct here.
    }
  }

  return (
    <div className="flex items-center gap-2 rounded-[var(--radius-xs)] border border-[var(--ink-300)] bg-[var(--ink-100)] py-2 pl-3 pr-2">
      <span className="select-none text-[length:var(--text-mono-sm)] text-[var(--ink-500)]">$</span>
      <code className="flex-1 overflow-x-auto whitespace-nowrap text-[length:var(--text-mono)] text-[var(--ink-800)]">
        {command}
      </code>
      <button
        type="button"
        onClick={() => void copy()}
        aria-label={copied ? 'Copied' : `Copy "${command}"`}
        className="grid size-6 shrink-0 place-items-center rounded-[var(--radius-xs)] text-[var(--ink-600)] transition-colors duration-[var(--dur-fast)] hover:bg-[var(--ink-200)] hover:text-[var(--ink-800)]"
      >
        {copied ? <CheckIcon /> : <CopyIcon />}
      </button>
    </div>
  )
}

function CopyIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <rect
        x="5.75"
        y="5.75"
        width="8.5"
        height="8.5"
        rx="1.5"
        stroke="currentColor"
        strokeWidth="1.3"
      />
      <path
        d="M10.25 3.25A1.5 1.5 0 0 0 8.75 1.75h-5.5a1.5 1.5 0 0 0-1.5 1.5v5.5a1.5 1.5 0 0 0 1.5 1.5"
        stroke="currentColor"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
    </svg>
  )
}

function CheckIcon() {
  return (
    <svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path
        d="M3 8.5 6.2 11.7 13 4.9"
        stroke="var(--sev-none)"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}
