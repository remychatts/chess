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

// Launch time, screen position, colour, radius and shell pattern.
const volley = [
  [0, -0.52, 0.48, 0xff9224, 0.43, 'willow'],
  [0.44, 0.48, 0.54, 0xff2454, 0.38, 'peony'],
  [0.87, -0.08, 0.58, 0x21bdff, 0.44, 'ring'],
  [1.36, 0.65, 0.38, 0xffac28, 0.34, 'willow'],
  [1.48, -0.65, 0.42, 0xc548ff, 0.35, 'peony'],
  [1.86, 0.32, 0.49, 0xff314d, 0.39, 'ring'],
  [2, -0.32, 0.5, 0x29e7c8, 0.38, 'peony'],
  [2.24, 0, 0.47, 0xffb639, 0.56, 'willow'],
]
const flight = 0.64,
  lifetime = 1.85,
  segments = 12
const sky = new T.Group()
W.camera.add(sky)
W.scene.add(W.camera)
const additive = {
  transparent: true,
  blending: T.AdditiveBlending,
  depthWrite: false,
  fog: false,
}
function batch(count, material, Type) {
  const geometry = new T.BufferGeometry()
  for (const key of ['position', 'color'])
    geometry.setAttribute(
      key,
      new T.BufferAttribute(new Float32Array(count * 3), 3).setUsage(
        T.DynamicDrawUsage,
      ),
    )
  const obj = new Type(geometry, material)
  obj.frustumCulled = false
  return obj
}
function vertex(obj, i, x, y, z, color, power) {
  const a = obj.geometry.attributes
  a.position.setXYZ(i, x, y, z)
  a.color.setXYZ(i, color.r * power, color.g * power, color.b * power)
}
function update(obj, count) {
  obj.geometry.setDrawRange(0, count)
  for (const attr of Object.values(obj.geometry.attributes))
    attr.needsUpdate = true
}
const gold = new T.Color(0xffaa37),
  white = new T.Color(0xfff4cd)
const shells = volley.map(([start, x, y, hex, radius, pattern]) => {
  const color = new T.Color(hex)
  const willow = pattern === 'willow'
  const rays = Array.from({ length: radius > 0.5 ? 260 : 160 }, (_, i) => {
    const inner = i % 5 === 0
    const v = new T.Vector3().randomDirection()
    let speed = 0.75 + 0.28 * Math.random()
    if (pattern === 'ring' && !inner) {
      const a = i * 2.4
      v.set(Math.cos(a), 0.84 * Math.sin(a), 0.54 * Math.sin(a))
      speed = 0.97 + 0.05 * Math.random()
    }
    v.multiplyScalar(radius * (inner ? 0.48 : 1) * speed)
    return {
      v,
      tint: inner ? white : color,
      life: (willow ? 1.85 : 1.28) * (0.64 + 0.36 * Math.random()),
      trail: (willow ? 0.66 : 0.26) * (0.65 + 0.35 * Math.random()),
      phase: Math.random() * 100,
    }
  })
  const lines = batch(
    rays.length * segments * 2,
    new T.LineBasicMaterial({ ...additive, vertexColors: true }),
    T.LineSegments,
  )
  const sparks = batch(
    rays.length * 2,
    new T.PointsMaterial({
      ...additive,
      vertexColors: true,
      map: W.soft,
      sizeAttenuation: false,
    }),
    T.Points,
  )
  const halo = new T.Points(sparks.geometry, sparks.material.clone())
  halo.frustumCulled = false
  halo.material.opacity = 0.12
  sparks.add(halo)
  const flash = new T.Sprite(
    new T.SpriteMaterial({
      ...additive,
      map: W.soft,
      color: color.clone().lerp(white, 0.34),
    }),
  )
  lines.add(sparks, flash)
  lines.visible = false
  sky.add(lines)
  return { start, x, y, radius, rays, lines, sparks, flash, halo, willow }
})

export function clearSky() {
  W.view.finale = 0
  for (const s of shells) {
    s.lines.visible = false
    s.launched = s.exploded = false
  }
}
function launch(s, t) {
  const { lines, sparks, flash, rays, x } = s
  // The rocket coasts to its apex, leaving a widening stream of cinders.
  for (let i = 0; i < 80; i++) {
    const lag = i / 80,
      a = t - 0.36 * lag,
      jitter = lag * 0.022
    vertex(
      sparks,
      i,
      x * a * 0.32 + jitter * Math.sin(rays[i].phase),
      a * (0.65 - a * 0.98) + jitter * Math.cos(rays[i].phase),
      0,
      i < 4 ? white : gold,
      (1 - lag) ** 3 * 0.48,
    )
  }
  flash.position.set(x * t * 0.32, t * (0.65 - t * 0.98), 0)
  flash.scale.setScalar(0.09)
  flash.material.opacity = 0.65
  update(lines, 0)
  update(sparks, 80)
}
const tint = new T.Color()
function explode(s, t, scale) {
  const { lines, sparks, flash, rays, willow } = s
  flash.position.set(0, 0, 0)
  flash.scale.setScalar((0.3 + 1.1 * (1 - Math.exp(-7 * t))) * scale)
  flash.material.opacity = 0.98 * Math.exp(-17 * t) + 0.09 * Math.exp(-3 * t)
  let l = 0,
    p = 0
  for (const ray of rays) {
    const { life, v, trail, phase } = ray
    if (t >= life) continue
    const fade = Math.min(1, (life - t) * 3)
    const flicker = 0.5 + 0.5 * Math.sin(phase + t * 39)
    tint.copy(ray.tint).lerp(white, Math.exp(-12 * t))
    if (willow) tint.lerp(gold, t / life)
    // Sample past positions under drag and gravity to bend and taper the tail.
    for (let j = 0; j <= segments; j++) {
      const u = j / segments,
        a = t - u * Math.min(t, trail)
      const r = scale * (1 - Math.exp(-3.25 * a))
      const x = v.x * r + 0.023 * a * a,
        y = v.y * r - (willow ? 0.22 : 0.15) * a * a,
        z = v.z * r
      const power = 0.72 * fade * (1 - u) ** 2
      if (j > 0) vertex(lines, l++, x, y, z, tint, power)
      if (j < segments) vertex(lines, l++, x, y, z, tint, power)
      if (j === 0)
        vertex(sparks, p++, x, y, z, tint, fade * (0.45 + 0.55 * flicker))
      if (j === 7 && flicker > 0.8)
        vertex(sparks, p++, x, y, z, white, fade * (flicker - 0.8) * 2)
    }
  }
  update(lines, l)
  update(sparks, p)
}
export function fireworks(time, play, rate) {
  const camera = W.camera,
    depth = camera.position.length()
  const height = (depth * Math.tan((camera.fov * Math.PI) / 360)) / camera.zoom
  sky.position.z = -depth
  sky.scale.setScalar(height)
  for (const s of shells) {
    const t = time - s.start - flight
    s.lines.visible = t >= -flight && t < lifetime
    if (!s.lines.visible) continue
    s.lines.position.set(s.x * camera.aspect, s.y, 0)
    s.sparks.material.size = Math.min(14, Math.max(5, W.canvas.height * 0.011))
    s.halo.material.size = s.sparks.material.size * 3
    if (t < 0) {
      if (!s.launched) play('launch', s.x, s.radius, rate)
      s.launched = true
      launch(s, t)
    } else {
      if (!s.exploded) play('shell', s.x, s.radius, rate)
      s.exploded = true
      explode(s, t, Math.min(1, camera.aspect * 1.1))
    }
  }
}
