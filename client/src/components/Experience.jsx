import { useRef, useMemo } from 'react'
import { OrbitControls, ContactShadows, Environment, Grid, Backdrop, Float, Text } from '@react-three/drei'
import { Bloom, EffectComposer, Noise, Vignette } from '@react-three/postprocessing'
import { Building } from './Building'

export const Experience = ({ buildings, handPos, gesture, hue }) => {
  const color = useMemo(() => `hsl(${hue}, 80%, 60%)`, [hue])

  return (
    <>
      <color attach="background" args={['#050505']} />
      <fog attach="fog" args={['#050505', 10, 20]} />

      <OrbitControls makeDefault minPolarAngle={0} maxPolarAngle={Math.PI / 1.75} />

      {/* Environment & Lighting */}
      <Environment preset="city" />
      <ambientLight intensity={0.2} />
      <spotLight position={[10, 10, 10]} angle={0.15} penumbra={1} intensity={1} castShadow />
      <pointLight position={[-10, -10, -10]} color="red" intensity={0.5} />

      {/* Ground */}
      <Grid
        infiniteGrid
        fadeDistance={20}
        fadeStrength={5}
        sectionSize={1.5}
        sectionColor="#222"
        sectionThickness={1.5}
        cellSize={0.5}
        cellColor="#111"
        cellThickness={1}
      />
      
      <ContactShadows
        position={[0, 0, 0]}
        opacity={0.4}
        scale={20}
        blur={2}
        far={4.5}
      />

      {/* Buildings */}
      {buildings.map((b, i) => (
        <Building 
          key={i} 
          position={b.position} 
          color={b.color} 
          type={b.type} 
          scale={b.scale} 
        />
      ))}

      {/* Hand Marker / Preview */}
      <group position={[handPos.x * 10 - 5, 0, handPos.y * 10 - 5]}>
        <mesh position={[0, 0.5, 0]}>
          <sphereGeometry args={[0.1, 16, 16]} />
          <meshBasicMaterial color={color} />
        </mesh>
        
        {gesture === 'pinch' && (
          <Building 
            position={[0, 0, 0]} 
            color={color} 
            type="box" 
            scale={0.5} 
          />
        )}

        <pointLight intensity={1} color={color} distance={2} />
      </group>

      <Text
        position={[0, 5, -5]}
        fontSize={0.5}
        color="white"
        anchorX="center"
        anchorY="middle"
      >
        ASTR0BUILD
      </Text>

      {/* Post Processing */}
      <EffectComposer disableNormalPass>
        <Bloom 
          luminanceThreshold={1.5} 
          mipmapBlur 
          intensity={1.0} 
          radius={0.4} 
        />
        <Noise opacity={0.05} />
        <Vignette eskil={false} offset={0.1} darkness={1.1} />
      </EffectComposer>
    </>
  )
}
