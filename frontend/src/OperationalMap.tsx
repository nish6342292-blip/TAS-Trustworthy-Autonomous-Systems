import { useMemo, useRef } from 'react'
import { Html } from '@react-three/drei'
import { Canvas, useFrame } from '@react-three/fiber'
import { CatmullRomCurve3, Vector3, type Group } from 'three'

const nodes = [
  { id: 'CORE', label: 'TAS CORE', p: [0, 0, 0] as [number, number, number], color: '#a5fff0' },
  { id: 'R', label: 'RESEARCH', p: [-1.55, 0.72, 0.15] as [number, number, number], color: '#59e2c5' },
  { id: 'E', label: 'EVIDENCE', p: [1.5, 0.76, 0.1] as [number, number, number], color: '#75b8ed' },
  { id: 'C', label: 'CONTRADICTION', p: [-1.35, -0.9, -0.12] as [number, number, number], color: '#8b9cff' },
  { id: 'V', label: 'VERIFY', p: [1.38, -0.88, 0.12] as [number, number, number], color: '#b6a0ff' },
  { id: 'G', label: 'GNO REALM', p: [0, 1.42, -0.2] as [number, number, number], color: '#72d9d0' },
  { id: 'DB', label: 'LOCAL LEDGER', p: [0, -1.48, -0.18] as [number, number, number], color: '#70a9c8' },
]

function PulseNode({ p, color, label, index }: { p: [number, number, number]; color: string; label: string; index: number }) {
  const ref = useRef<Group>(null)
  useFrame(({ clock }) => {
    if (ref.current) {
      const pulse = 1 + Math.sin(clock.elapsedTime * 1.45 + index) * 0.08
      ref.current.scale.setScalar(pulse)
      ref.current.position.y = p[1] + Math.sin(clock.elapsedTime * 0.55 + index) * 0.045
    }
  })
  return <group ref={ref} position={p}>
    <mesh><sphereGeometry args={[0.075, 20, 20]} /><meshStandardMaterial color={color} emissive={color} emissiveIntensity={2.2} /></mesh>
    <mesh><sphereGeometry args={[0.16, 16, 16]} /><meshBasicMaterial color={color} transparent opacity={0.09} /></mesh>
    <Html distanceFactor={8} position={[0.16, 0.13, 0]} center style={{ pointerEvents: 'none' }}>
      <span className="map-node-label">{label}</span>
    </Html>
  </group>
}

function SignalNetwork() {
  const field = useRef<Group>(null)
  const curves = useMemo(() => nodes.slice(1).map((node, i) => {
    const start = new Vector3(0, 0, 0)
    const end = new Vector3(...node.p)
    const mid = start.clone().lerp(end, 0.5).add(new Vector3(0, (i % 2 ? -0.16 : 0.16), 0.15))
    return new CatmullRomCurve3([start, mid, end])
  }), [])
  useFrame(({ clock }, delta) => {
    if (field.current) {
      field.current.rotation.y = Math.sin(clock.elapsedTime * 0.14) * 0.12
      field.current.rotation.z += delta * 0.018
    }
  })
  return <group ref={field}>
    <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 0, -0.9]}>
      <circleGeometry args={[2.2, 80]} /><meshBasicMaterial color="#1d6870" wireframe transparent opacity={0.17} />
    </mesh>
    {curves.map((curve, i) => <mesh key={i}>
      <tubeGeometry args={[curve, 48, 0.008, 5, false]} />
      <meshBasicMaterial color={i % 2 ? '#659ee0' : '#55e1c4'} transparent opacity={0.58} />
    </mesh>)}
    <mesh><icosahedronGeometry args={[0.36, 2]} /><meshStandardMaterial color="#164d54" emissive="#168f84" emissiveIntensity={0.55} wireframe transparent opacity={0.7} /></mesh>
    {nodes.map((node, i) => <PulseNode key={node.id} p={node.p} color={node.color} label={node.label} index={i} />)}
    <mesh rotation={[Math.PI / 2.3, 0.2, 0]}><torusGeometry args={[2.02, 0.006, 6, 120]} /><meshBasicMaterial color="#58cdbb" transparent opacity={0.42} /></mesh>
  </group>
}

export default function OperationalMap() {
  return <Canvas dpr={[1, 1.5]} camera={{ position: [0, 0, 5.4], fov: 43 }} gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}>
    <ambientLight intensity={0.8} />
    <pointLight position={[2, 2, 3]} color="#57e8ce" intensity={18} distance={8} />
    <pointLight position={[-3, -2, 1]} color="#648bff" intensity={10} distance={7} />
    <SignalNetwork />
  </Canvas>
}
