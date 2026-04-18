import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { RoundedBox, Float, MeshDistortMaterial } from '@react-three/drei'
import * as THREE from 'three'

export const Building = ({ position, color, type = 'box', scale = 1 }) => {
  const meshRef = useRef()

  useFrame((state) => {
    const time = state.clock.getElapsedTime()
    if (meshRef.current) {
      // Subtle hovering animation
      meshRef.current.position.y = position[1] + Math.sin(time + position[0]) * 0.1
    }
  })

  const getGeometry = () => {
    switch (type) {
      case 'cylinder':
        return <cylinderGeometry args={[0.5, 0.5, 2, 32]} />
      case 'sphere':
        return <sphereGeometry args={[0.6, 32, 32]} />
      case 'cone':
        return <coneGeometry args={[0.6, 2, 32]} />
      case 'torus':
        return <torusGeometry args={[0.5, 0.25, 16, 64]} />
      case 'torusKnot':
        return <torusKnotGeometry args={[0.4, 0.15, 128, 16]} />
      case 'octahedron':
        return <octahedronGeometry args={[0.7]} />
      case 'dodecahedron':
        return <dodecahedronGeometry args={[0.6]} />
      case 'tetrahedron':
        return <tetrahedronGeometry args={[0.8]} />
      default:
        return <boxGeometry args={[1, 2, 1]} />
    }
  }

  return (
    <group position={position}>
      <mesh ref={meshRef} castShadow receiveShadow scale={scale}>
        {getGeometry()}
        <MeshDistortMaterial
          color={color}
          speed={2}
          distort={0.2}
          radius={1}
          roughness={0.1}
          metalness={0.8}
        />
      </mesh>
      
      {/* Dynamic light for each building */}
      <pointLight 
        position={[0, 1, 0]} 
        intensity={0.5} 
        color={color} 
        distance={3}
      />
    </group>
  )
}
