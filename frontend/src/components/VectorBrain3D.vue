<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as THREE from 'three'

const props = defineProps({
  theme: {
    type: String,
    default: 'dark', // 'dark' | 'light'
  },
  height: {
    type: String,
    default: '290px',
  },
  nodeCount: {
    type: Number,
    default: 6,
  },
})

const containerRef = ref(null)

let renderer = null
let scene = null
let camera = null
let frameId = null
let resizeObserver = null
let isDragging = false
let prevX = 0
let prevY = 0
let targetRotX = 0.25
let targetRotY = 0
let hoverX = 0
let hoverY = 0

function onPointerDown(e) {
  isDragging = true
  prevX = e.clientX
  prevY = e.clientY
}

function onPointerUp() {
  isDragging = false
}

function onPointerMove(e) {
  const el = containerRef.value
  if (!el) return
  const rect = el.getBoundingClientRect()
  const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1
  const ny = -((e.clientY - rect.top) / rect.height) * 2 + 1
  hoverX = ny * 0.35
  hoverY = nx * 0.45

  if (isDragging) {
    const dx = e.clientX - prevX
    const dy = e.clientY - prevY
    targetRotY += dx * 0.012
    targetRotX = Math.max(-1.2, Math.min(1.2, targetRotX + dy * 0.012))
    prevX = e.clientX
    prevY = e.clientY
  }
}

function onPointerLeave() {
  isDragging = false
  hoverX = 0
  hoverY = 0
}

onMounted(() => {
  const container = containerRef.value
  if (!container) return

  const isDark = props.theme === 'dark'
  const width = container.clientWidth || 360
  const height = container.clientHeight || 290

  scene = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100)
  camera.position.set(0, 0.15, 6.2)

  renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: true,
    powerPreference: 'high-performance',
  })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
  renderer.setSize(width, height)
  renderer.setClearColor(0x000000, 0)
  container.appendChild(renderer.domElement)

  // Lighting
  const ambientLight = new THREE.AmbientLight(isDark ? 0x93c5fd : 0xffffff, isDark ? 0.9 : 1.35)
  scene.add(ambientLight)

  const keyLight = new THREE.PointLight(0x38bdf8, isDark ? 4.2 : 3.2, 22)
  keyLight.position.set(4.5, 4, 5)
  scene.add(keyLight)

  const rimLight = new THREE.PointLight(0x818cf8, isDark ? 3.8 : 2.8, 22)
  rimLight.position.set(-4.5, -3.5, 4)
  scene.add(rimLight)

  const accentLight = new THREE.PointLight(0x22d3ee, isDark ? 2.5 : 1.8, 16)
  accentLight.position.set(0, -4, -3)
  scene.add(accentLight)

  // Master interactive group
  const rootGroup = new THREE.Group()
  scene.add(rootGroup)

  // 1. Inner faceted neural crystal core
  const coreGeo = new THREE.IcosahedronGeometry(1.18, 1)
  const coreMat = new THREE.MeshStandardMaterial({
    color: isDark ? 0x2563eb : 0x1d4ed8,
    emissive: isDark ? 0x1e3a8a : 0x1e40af,
    emissiveIntensity: isDark ? 0.7 : 0.45,
    roughness: 0.18,
    metalness: 0.72,
    flatShading: true,
  })
  const coreMesh = new THREE.Mesh(coreGeo, coreMat)
  rootGroup.add(coreMesh)

  // 2. Glowing outer geodesic wireframe shell
  const wireGeo = new THREE.IcosahedronGeometry(1.52, 1)
  const wireMat = new THREE.MeshBasicMaterial({
    color: isDark ? 0x38bdf8 : 0x2563eb,
    wireframe: true,
    transparent: true,
    opacity: isDark ? 0.42 : 0.32,
  })
  const wireMesh = new THREE.Mesh(wireGeo, wireMat)
  rootGroup.add(wireMesh)

  // 3. Twin orbital vector rings (representing 384-dim cosine space)
  const ring1Geo = new THREE.TorusGeometry(2.15, 0.022, 16, 96)
  const ring1Mat = new THREE.MeshStandardMaterial({
    color: isDark ? 0x60a5fa : 0x3b82f6,
    emissive: isDark ? 0x38bdf8 : 0x2563eb,
    emissiveIntensity: 0.65,
    roughness: 0.2,
    metalness: 0.8,
  })
  const ring1 = new THREE.Mesh(ring1Geo, ring1Mat)
  ring1.rotation.x = Math.PI * 0.36
  ring1.rotation.y = Math.PI * 0.15
  rootGroup.add(ring1)

  const ring2Geo = new THREE.TorusGeometry(2.5, 0.016, 16, 96)
  const ring2Mat = new THREE.MeshStandardMaterial({
    color: isDark ? 0xa5b4fc : 0x6366f1,
    emissive: isDark ? 0x6366f1 : 0x4f46e5,
    emissiveIntensity: 0.55,
    roughness: 0.25,
    metalness: 0.8,
    transparent: true,
    opacity: 0.85,
  })
  const ring2 = new THREE.Mesh(ring2Geo, ring2Mat)
  ring2.rotation.x = -Math.PI * 0.3
  ring2.rotation.z = Math.PI * 0.24
  rootGroup.add(ring2)

  // 4. Orbiting 3D document/knowledge nodes with neural connection beams
  const count = Math.max(4, Math.min(10, props.nodeCount))
  const satellites = []
  const satColors = [0x38bdf8, 0x818cf8, 0x34d399, 0x60a5fa, 0xc084fc, 0x22d3ee]

  for (let i = 0; i < count; i++) {
    const angle = (i / count) * Math.PI * 2
    const radius = 2.05 + (i % 3) * 0.34
    const yAmp = 0.45 + (i % 2) * 0.35
    const speed = 0.32 + (i % 4) * 0.09
    const color = satColors[i % satColors.length]

    const geo = i % 2 === 0
      ? new THREE.OctahedronGeometry(0.16, 0)
      : new THREE.BoxGeometry(0.22, 0.22, 0.22)
    const mat = new THREE.MeshStandardMaterial({
      color,
      emissive: color,
      emissiveIntensity: isDark ? 0.75 : 0.45,
      roughness: 0.2,
      metalness: 0.5,
      flatShading: true,
    })
    const mesh = new THREE.Mesh(geo, mat)
    rootGroup.add(mesh)

    // Neural beam connecting node to core
    const lineGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(Math.cos(angle) * radius, 0, Math.sin(angle) * radius),
    ])
    const lineMat = new THREE.LineBasicMaterial({
      color,
      transparent: true,
      opacity: isDark ? 0.32 : 0.26,
    })
    const line = new THREE.Line(lineGeo, lineMat)
    rootGroup.add(line)

    satellites.push({ mesh, line, lineGeo, angle, radius, yAmp, speed, phase: i * 1.1 })
  }

  // 5. Floating 3D vector particle cloud
  const particleCount = 160
  const positions = new Float32Array(particleCount * 3)
  for (let i = 0; i < particleCount; i++) {
    const r = 1.9 + Math.random() * 2.2
    const theta = Math.random() * Math.PI * 2
    const phi = Math.acos(2 * Math.random() - 1)
    positions[i * 3] = r * Math.sin(phi) * Math.cos(theta)
    positions[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta)
    positions[i * 3 + 2] = r * Math.cos(phi)
  }
  const particleGeo = new THREE.BufferGeometry()
  particleGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  const particleMat = new THREE.PointsMaterial({
    color: isDark ? 0x93c5fd : 0x3b82f6,
    size: isDark ? 0.045 : 0.04,
    transparent: true,
    opacity: isDark ? 0.75 : 0.55,
  })
  const particles = new THREE.Points(particleGeo, particleMat)
  rootGroup.add(particles)

  // Resize observer
  resizeObserver = new ResizeObserver((entries) => {
    for (const entry of entries) {
      const w = entry.contentRect.width
      const h = entry.contentRect.height
      if (w > 0 && h > 0 && renderer && camera) {
        camera.aspect = w / h
        camera.updateProjectionMatrix()
        renderer.setSize(w, h)
      }
    }
  })
  resizeObserver.observe(container)

  const clock = new THREE.Clock()

  function animate() {
    frameId = requestAnimationFrame(animate)
    const t = clock.getElapsedTime()

    // Smoothly approach pointer-driven + idle rotation
    if (!isDragging) {
      targetRotY += 0.0045
    }
    rootGroup.rotation.y += (targetRotY + hoverY - rootGroup.rotation.y) * 0.06
    rootGroup.rotation.x += (targetRotX + hoverX - rootGroup.rotation.x) * 0.06
    rootGroup.position.y = Math.sin(t * 1.4) * 0.14

    // Core & wireframe counter-rotation + gentle breathe
    coreMesh.rotation.y = t * 0.35
    coreMesh.rotation.x = t * 0.2
    wireMesh.rotation.y = -t * 0.22
    wireMesh.rotation.z = t * 0.16
    const pulse = 1 + Math.sin(t * 2.1) * 0.035
    wireMesh.scale.setScalar(pulse)

    // Orbital rings
    ring1.rotation.z = t * 0.28
    ring2.rotation.y = -t * 0.24

    // Orbiting knowledge nodes + dynamic beams
    for (const sat of satellites) {
      const a = sat.angle + t * sat.speed
      const x = Math.cos(a) * sat.radius
      const z = Math.sin(a) * sat.radius
      const y = Math.sin(t * 1.5 + sat.phase) * sat.yAmp
      sat.mesh.position.set(x, y, z)
      sat.mesh.rotation.x = t * 0.9 + sat.phase
      sat.mesh.rotation.y = t * 1.1

      const posAttr = sat.lineGeo.attributes.position
      posAttr.setXYZ(1, x, y, z)
      posAttr.needsUpdate = true
    }

    particles.rotation.y = t * 0.08
    particles.rotation.x = Math.sin(t * 0.3) * 0.12

    renderer.render(scene, camera)
  }

  animate()

  container.addEventListener('pointerdown', onPointerDown)
  window.addEventListener('pointerup', onPointerUp)
  container.addEventListener('pointermove', onPointerMove)
  container.addEventListener('pointerleave', onPointerLeave)
})

onBeforeUnmount(() => {
  if (frameId) cancelAnimationFrame(frameId)
  if (resizeObserver) resizeObserver.disconnect()
  window.removeEventListener('pointerup', onPointerUp)
  if (containerRef.value) {
    containerRef.value.removeEventListener('pointerdown', onPointerDown)
    containerRef.value.removeEventListener('pointermove', onPointerMove)
    containerRef.value.removeEventListener('pointerleave', onPointerLeave)
  }
  if (scene) {
    scene.traverse((obj) => {
      if (obj.geometry) obj.geometry.dispose()
      if (obj.material) {
        if (Array.isArray(obj.material)) obj.material.forEach((m) => m.dispose())
        else obj.material.dispose()
      }
    })
  }
  if (renderer) {
    renderer.dispose()
    if (renderer.domElement?.parentNode) {
      renderer.domElement.parentNode.removeChild(renderer.domElement)
    }
  }
})
</script>

<template>
  <div
    ref="containerRef"
    class="brain-3d-canvas"
    :style="{ height }"
    title="Drag or move cursor to rotate 3D Vector-Brain"
  ></div>
</template>

<style scoped>
.brain-3d-canvas {
  width: 100%;
  cursor: grab;
  user-select: none;
  touch-action: none;
  position: relative;
}

.brain-3d-canvas:active {
  cursor: grabbing;
}
</style>
