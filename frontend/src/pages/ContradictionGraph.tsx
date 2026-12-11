import { useEffect, useState, useCallback } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  ReactFlow, Background, Controls, MiniMap,
  useNodesState, useEdgesState, MarkerType,
  type Node, type Edge,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { api } from '../services/api'

export default function ContradictionGraph() {
  const { id } = useParams<{ id: string }>()
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([])
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    api.getGraph(id)
      .then((g) => {
        const claimNodes = g.nodes.filter((n: any) => n.data?.kind === 'claim')
        const evNodes = g.nodes.filter((n: any) => n.data?.kind === 'evidence')
        const laid = [
          ...claimNodes.map((n: any, i: number) => ({
            ...n,
            position: { x: 80 + (i % 3) * 280, y: 40 + Math.floor(i / 3) * 140 },
            style: {
              background: '#151c2c',
              border: '1px solid #f59e0b55',
              borderRadius: 8,
              color: '#e2e8f0',
              fontSize: 12,
              padding: 10,
              maxWidth: 220,
            },
          })),
          ...evNodes.map((n: any, i: number) => ({
            ...n,
            position: { x: 80 + (i % 3) * 280, y: 320 + Math.floor(i / 3) * 100 },
            style: {
              background: '#0f1520',
              border: '1px solid #3b82f655',
              borderRadius: 8,
              color: '#94a3b8',
              fontSize: 11,
              padding: 8,
              maxWidth: 200,
            },
          })),
        ]
        setNodes(laid as Node[])
        setEdges(
          g.edges.map((e: any) => ({
            ...e,
            animated: e.type === 'contradiction',
            style: {
              stroke: e.type === 'contradiction' ? '#f59e0b' : e.type === 'support' ? '#22c55e' : '#64748b',
            },
            markerEnd: { type: MarkerType.ArrowClosed },
            labelStyle: { fill: '#94a3b8', fontSize: 10 },
          })) as Edge[]
        )
      })
      .catch((e) => setError(e.message))
  }, [id, setNodes, setEdges])

  if (error) return <div className="p-8 text-red-400">{error}</div>

  return (
    <div className="h-screen flex flex-col">
      <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-navy-800">
        <div>
          <Link to={`/investigations/${id}`} className="text-xs text-accent-cyan hover:underline">← Back</Link>
          <h1 className="text-lg font-medium text-white">Contradiction Graph</h1>
        </div>
        <div className="flex gap-3 text-xs text-slate-500">
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-amber-500" /> Contradiction</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-green-500" /> Support</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-blue-500" /> Evidence</span>
        </div>
      </div>
      <div className="flex-1 bg-navy-900">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          fitView
        >
          <Background color="#1a2336" gap={20} />
          <Controls />
          <MiniMap nodeColor="#1a2336" maskColor="#0a0e17aa" />
        </ReactFlow>
      </div>
    </div>
  )
}
