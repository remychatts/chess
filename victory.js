import * as T from 'three'
import * as W from './world.js'

// Pick a clear lane for the four-unit sculpture, preferring the board interior.
function fallDirection(king) {
  let best = -Infinity,
    direction
  for (let i = 0; i < 32; i++) {
    const angle = (i * Math.PI) / 16
    const d = new T.Vector3(Math.cos(angle), Math.sin(angle), 0)
    const end = king.position.clone().addScaledVector(d, 4.4)
    const path = new T.Line3(king.position, end)
    let space = 2.6
    for (const p of W.troops.values()) {
      if (p === king) continue
      const closest = path.closestPointToPoint(
        p.position,
        true,
        new T.Vector3(),
      )
      space = Math.min(space, closest.distanceTo(p.position))
    }
    const score =
      space - 0.09 * Math.max(0, Math.abs(end.x) - 10, Math.abs(end.y) - 10)
    if (score > best) {
      best = score
      direction = d
    }
  }
  return direction
}

export function topple(square) {
  const king = W.troops.get(square)
  const base = W.place(square),
    facing = king.quaternion.clone()
  const d = fallDirection(king),
    axis = new T.Vector3(-d.y, d.x, 0)
  const impact = base.clone().addScaledVector(d, 3.7)
  const vertex = new T.Vector3()
  const pos = king.geometry.attributes.position
  const shadow = king.userData.shadow
  shadow.rotation.z = Math.atan2(d.y, d.x)
  function pose(angle) {
    king.quaternion.setFromAxisAngle(axis, angle).multiply(facing)
    // Roll over the plinth rim and support the lowest point of the carved mesh.
    let low = 0
    for (let i = 0; i < pos.count; i++) {
      vertex.fromBufferAttribute(pos, i).applyQuaternion(king.quaternion)
      low = Math.min(low, vertex.z)
    }
    king.position.copy(base).addScaledVector(d, 0.71 * (1 - Math.cos(angle)))
    king.position.z -= low * king.scale.z
    const reach = Math.sin(angle)
    shadow.position.copy(base).addScaledVector(d, 2.3 * reach)
    shadow.position.z += 0.012
    shadow.scale.x = 1 + 1.7 * reach
    W.shadows()
  }
  return { pose, impact }
}

// A volley of rockets with expanding, gravity-curved trails. Each shell
// uses two draw calls regardless of its number of embers.
const volley = [
  [0, -0.54, 0.51, 0xffb32d],
  [0.4, 0.49, 0.58, 0xff3869],
  [0.87, -0.12, 0.65, 0x26dfff],
  [1.42, 0.64, 0.39, 0xffac28],
  [1.57, -0.64, 0.43, 0xf147ff],
  [1.9, 0.23, 0.54, 0xff5366],
  [2.05, -0.24, 0.5, 0xffcb38],
  [2.24, 0, 0.61, 0xffdf77],
]
const sky = new T.Group()
W.camera.add(sky)
W.scene.add(W.camera)
const shells = volley.map(([start, x, y, color]) => {
  const rays = Array.from({ length: 100 }, () =>
    new T.Vector3()
      .randomDirection()
      .multiplyScalar(0.24 + Math.random() * 0.23),
  )
  const geometry = new T.BufferGeometry()
  const points = new T.BufferAttribute(new Float32Array(rays.length * 6), 3)
  geometry.setAttribute('position', points)
  const lines = new T.LineSegments(
    geometry,
    new T.LineBasicMaterial({
      color,
      transparent: true,
      depthWrite: false,
      fog: false,
    }),
  )
  const embers = new T.Points(
    geometry,
    new T.PointsMaterial({
      map: W.soft,
      color,
      size: 7,
      sizeAttenuation: false,
      transparent: true,
      blending: T.AdditiveBlending,
      depthWrite: false,
      fog: false,
    }),
  )
  embers.frustumCulled = false
  lines.add(embers)
  lines.frustumCulled = false
  lines.visible = false
  sky.add(lines)
  return { start, x, y, lines, embers, points, rays }
})
export function clearSky() {
  W.view.finale = 0
  for (const s of shells) {
    s.lines.visible = false
    s.lines.material.opacity = 1
    s.exploded = false
  }
}
export function fireworks(time, boom) {
  const camera = W.camera
  const depth = camera.position.length()
  const height = (depth * Math.tan((camera.fov * Math.PI) / 360)) / camera.zoom
  sky.position.z = -depth
  sky.scale.setScalar(height)
  for (const s of shells) {
    const { start, x, y, lines, embers, points, rays } = s
    const t = time - start - 0.56
    lines.visible = t >= -0.56 && t < 1.45
    if (!lines.visible) continue
    lines.position.set(x * camera.aspect, y, 0)
    if (t < 0) {
      lines.geometry.setDrawRange(0, 2)
      points.setXYZ(0, 0, t * 1.1, 0)
      points.setXYZ(1, 0, t * 1.1 - 0.15, 0)
    } else {
      if (!s.exploded) {
        s.exploded = true
        boom()
      }
      lines.material.opacity = Math.min(1, (1.45 - t) * 1.5)
      lines.geometry.setDrawRange(0, rays.length * 2)
      for (const [i, v] of rays.entries()) {
        for (let j = 0; j < 2; j++) {
          const age = Math.max(
            0,
            t - j * (0.22 + 0.06 * Math.sin(i * 17 + t * 21)),
          )
          const r =
            Math.min(1, camera.aspect * 1.1) * (1 - Math.exp(-2.25 * age))
          points.setXYZ(2 * i + j, v.x * r, v.y * r - 0.16 * age * age, v.z * r)
        }
      }
    }
    embers.material.opacity = lines.material.opacity
    points.needsUpdate = true
  }
}
