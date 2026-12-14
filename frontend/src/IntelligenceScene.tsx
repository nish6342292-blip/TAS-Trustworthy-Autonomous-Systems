import { useRef } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import type { Group } from 'three'

function CoreGeometry() {
  const coreRef = useRef<Group>(null)
  const orbitRef = useRef<Group>(null)

  useFrame((state, delta) => {
    if (coreRef.current) {
      coreRef.current.rotation.y += delta * 0.13
      coreRef.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.18) * 0.08
    }
    if (orbitRef.current) orbitRef.current.rotation.z -= delta * 0.075
  })

  return <>
    <color attach="background" args={['#07141b']} />
    <fog attach="fog" args={['#07141b', 5, 11]} />
    <ambientLight intensity={0.75} />
    <pointLight position={[3, 2, 3]} color="#4cebd0" intensity={24} distance={8} />
    <pointLight position={[-3, -2, -2]} color="#2879a8" intensity={13} distance={7} />
    <group ref={coreRef}>
      <mesh>
        <icosahedronGeometry args={[1.08, 2]} />
        <meshStandardMaterial color="#1b8f86" emissive="#087b70" emissiveIntensity={0.75} wireframe roughness={0.28} metalness={0.7} />
      </mesh>
      <mesh>
        <icosahedronGeometry args={[0.72, 1]} />
        <meshPhysicalMaterial color="#9af8e4" emissive="#1bbba6" emissiveIntensity={0.55} transparent opacity={0.12} roughness={0.12} metalness={0.35} wireframe />
      </mesh>
      <mesh>
        <sphereGeometry args={[0.18, 32, 32]} />
        <meshBasicMaterial color="#b8fff1" />
      </mesh>
    </group>
    <group ref={orbitRef}>
      <mesh rotation={[Math.PI / 2.45, 0.25, 0]}>
        <torusGeometry args={[1.62, 0.009, 8, 180]} />
        <meshBasicMaterial color="#47ddc2" transparent opacity={0.72} />
      </mesh>
      <mesh rotation={[0.9, Math.PI / 2.7, 0.45]}>
        <torusGeometry args={[1.9, 0.006, 8, 180]} />
        <meshBasicMaterial color="#4d8fb1" transparent opacity={0.55} />
      </mesh>
      <mesh position={[1.58, 0.3, 0.18]}>
        <octahedronGeometry args={[0.075, 0]} />
        <meshBasicMaterial color="#b1fff0" />
      </mesh>
      <mesh position={[-1.15, -0.95, 0.3]}>
        <sphereGeometry args={[0.055, 20, 20]} />
        <meshBasicMaterial color="#5c9fd1" />
      </mesh>
    </group>
  </>
}

export default function IntelligenceScene() {
  return <Canvas
    dpr={[1, 1.5]}
    gl={{ antialias: true, alpha: false, powerPreference: 'high-performance' }}
    camera={{ position: [0, 0, 5.2], fov: 42 }}
    fallback={<div className="scene-fallback">WebGL is unavailable in this browser.</div>}
  >
    <CoreGeometry />
  </Canvas>
}
