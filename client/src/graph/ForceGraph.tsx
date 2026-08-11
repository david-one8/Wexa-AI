import { useEffect, useMemo, useRef, useState } from 'react'
import {
  forceCenter,
  forceLink,
  forceManyBody,
  forceSimulation,
  type Simulation,
  type SimulationNodeDatum,
} from 'd3-force'
import type { GraphEdge, GraphNode } from '@/lib/api/types'

interface SimNode extends SimulationNodeDatum {
  id: string
  label: string
  name: string
  version?: string
  depth: number
  vulnerable?: boolean
  tier?: string
}

interface SimEdge {
  source: SimNode | string
  target: SimNode | string
  type: string
}

/** Canvas 2D cannot resolve CSS custom properties, so the tokens are read
 *  once from computed style rather than hardcoded — keeping tokens.css the
 *  single source of truth even here. docs/Rules.md 4.1 */
function readTokens() {
  const style = getComputedStyle(document.documentElement)
  const token = (name: string, fallback: string) =>
    style.getPropertyValue(name).trim() || fallback
  return {
    Service: token('--node-service', '#E8E8ED'),
    Package: token('--node-package', '#8A8A96'),
    Version: token('--node-version', '#6E6E7A'),
    Advisory: token('--node-vulnerable', '#F04438'),
    vulnerable: token('--node-vulnerable', '#F04438'),
    edge: token('--edge-default', '#2A2A31'),
    edgeLit: token('--edge-highlight', '#E8543F'),
    plate: token('--ink-050', '#0A0A0C'),
    label: token('--ink-800', '#D4D4DC'),
  }
}

function radius(node: SimNode): number {
  if (node.label === 'Service') return 7
  if (node.vulnerable) return 6
  return 4
}

export function ForceGraph({
  nodes,
  edges,
  highlightIds,
  onSelect,
  height = 420,
}: {
  nodes: GraphNode[]
  edges: GraphEdge[]
  highlightIds?: Set<string> | undefined
  onSelect?: ((id: string) => void) | undefined
  height?: number | undefined
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const wrapRef = useRef<HTMLDivElement>(null)
  const [hovered, setHovered] = useState<string | null>(null)
  const simRef = useRef<Simulation<SimNode, undefined> | null>(null)
  const nodesRef = useRef<SimNode[]>([])

  const reducedMotion = useMemo(
    () => window.matchMedia('(prefers-reduced-motion: reduce)').matches,
    [],
  )

  const data = useMemo(() => {
    const simNodes: SimNode[] = nodes.map((n) => ({ ...n }))
    const byId = new Map(simNodes.map((n) => [n.id, n]))
    const simEdges: SimEdge[] = edges
      .filter((e) => byId.has(e.source) && byId.has(e.target))
      .map((e) => ({
        source: byId.get(e.source)!,
        target: byId.get(e.target)!,
        type: e.type,
      }))
    return { simNodes, simEdges }
  }, [nodes, edges])

  useEffect(() => {
    const canvas = canvasRef.current
    const wrap = wrapRef.current
    if (!canvas || !wrap) return

    const { simNodes, simEdges } = data
    nodesRef.current = simNodes

    const width = wrap.clientWidth
    const dpr = window.devicePixelRatio || 1
    canvas.width = width * dpr
    canvas.height = height * dpr
    canvas.style.width = `${width}px`
    canvas.style.height = `${height}px`
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    ctx.scale(dpr, dpr)

    const colours = readTokens()

    // Keep nodes inside the canvas with room for their label plate, so a
    // service name never renders half off the right edge.
    const PAD = 14
    const LABEL_ROOM = 92
    const clamp = () => {
      for (const node of simNodes) {
        if (node.x == null || node.y == null) continue
        const right = node.label === 'Service' || node.vulnerable ? LABEL_ROOM : PAD
        node.x = Math.max(PAD, Math.min(width - right, node.x))
        node.y = Math.max(PAD, Math.min(height - PAD, node.y))
      }
    }

    const draw = () => {
      clamp()
      ctx.clearRect(0, 0, width, height)

      for (const edge of simEdges) {
        const source = edge.source as SimNode
        const target = edge.target as SimNode
        if (source.x == null || target.x == null) continue
        const lit =
          highlightIds && (highlightIds.has(source.id) || highlightIds.has(target.id))
        ctx.beginPath()
        ctx.moveTo(source.x, source.y!)
        ctx.lineTo(target.x, target.y!)
        ctx.strokeStyle = lit ? colours.edgeLit : colours.edge
        ctx.lineWidth = lit ? 1.6 : 1
        ctx.stroke()
      }

      for (const node of simNodes) {
        if (node.x == null) continue
        const dim = highlightIds && highlightIds.size > 0 && !highlightIds.has(node.id)
        ctx.globalAlpha = dim ? 0.25 : 1
        ctx.beginPath()
        ctx.arc(node.x, node.y!, radius(node), 0, Math.PI * 2)
        ctx.fillStyle = node.vulnerable
          ? colours.vulnerable
          : (colours[node.label as keyof typeof colours] ?? colours.Version)
        ctx.fill()
        ctx.lineWidth = 1.5
        ctx.strokeStyle = colours.plate
        ctx.stroke()

        // Services and vulnerable nodes are always labelled — including when
        // dimmed, at reduced contrast, so selecting one service does not hide
        // the names of the others. Everything else labels on hover only;
        // unconditional labels are what make graphs unreadable.
        const alwaysLabelled = node.label === 'Service' || node.vulnerable
        if (alwaysLabelled || hovered === node.id) {
          const text = node.name
          ctx.font = '500 11px Inter Variable, system-ui, sans-serif'
          const metrics = ctx.measureText(text)
          const x = node.x + radius(node) + 5
          const y = node.y! + 3.5
          // A plate, not a glow — text stays legible over edges.
          ctx.globalAlpha = dim ? 0.55 : 0.85
          ctx.fillStyle = colours.plate
          ctx.fillRect(x - 2, y - 10, metrics.width + 4, 14)
          ctx.globalAlpha = dim ? 0.5 : 1
          ctx.fillStyle = node.vulnerable ? colours.vulnerable : colours.label
          ctx.fillText(text, x, y)
        }
        ctx.globalAlpha = 1
      }
    }

    const simulation = forceSimulation(simNodes)
      .force('charge', forceManyBody().strength(-180))
      .force(
        'link',
        forceLink<SimNode, SimEdge>(simEdges)
          .id((d) => d.id)
          .distance(60)
          .strength(0.7),
      )
      .force('center', forceCenter(width / 2, height / 2))
      .on('tick', draw)

    simRef.current = simulation

    if (reducedMotion) {
      // Render pre-settled: an animated force layout is a genuine
      // vestibular trigger, not a preference.
      simulation.stop()
      simulation.tick(180)
      draw()
    } else {
      // Settle then FREEZE. A permanently jiggling canvas is a hostile
      // reading experience.
      window.setTimeout(() => simulation.stop(), 2200)
    }

    return () => {
      simulation.stop()
    }
  }, [data, height, highlightIds, hovered, reducedMotion])

  const handleMove = (event: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = event.currentTarget.getBoundingClientRect()
    const x = event.clientX - rect.left
    const y = event.clientY - rect.top
    let found: string | null = null
    for (const node of nodesRef.current) {
      if (node.x == null) continue
      const dx = node.x - x
      const dy = node.y! - y
      if (dx * dx + dy * dy < 100) {
        found = node.id
        break
      }
    }
    if (found !== hovered) setHovered(found)
  }

  return (
    <div ref={wrapRef} className="relative w-full">
      <canvas
        ref={canvasRef}
        aria-hidden="true"
        onMouseMove={handleMove}
        onMouseLeave={() => setHovered(null)}
        onClick={() => hovered && onSelect?.(hovered)}
        style={{ cursor: hovered ? 'pointer' : 'default' }}
      />
    </div>
  )
}
