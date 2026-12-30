import * as T from 'three'
import { cloudBank, foliage } from './landscape.js'
import { keys, model, stone } from './models.js'
export const square = (x, y) => 'abcdefgh'[x] + (y + 1)
export const place = (s) =>
  new T.Vector3((s.charCodeAt(0) - 100.5) * 2.8, (+s[1] - 4.5) * 2.8, 1.32)
export const canvas = document.querySelector('canvas')
const renderer = new T.WebGLRenderer({
  canvas,
  alpha: true,
  antialias: true,
  powerPreference: 'high-performance',
})
renderer.shadowMap.enabled = true
renderer.shadowMap.type = T.PCFShadowMap
renderer.shadowMap.autoUpdate = false
export const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(34, 1, 0.25, 280)
camera.up.set(0, 0, 1)
const dusk = new T.Color(0x101831)
scene.background = new T.Color(0xc6d9ef)
scene.fog = new T.FogExp2(0xd5deff, 0.005)
const sun = new T.DirectionalLight(0xffdfaf, 2.58)
sun.position.set(-22, 14, 28)
sun.castShadow = true
Object.assign(sun.shadow.camera, {
  left: -20,
  right: 20,
  top: 20,
  bottom: -20,
  near: 1,
  far: 85,
})
sun.shadow.mapSize.set(2048, 2048)
sun.shadow.normalBias = 0.035
sun.shadow.bias = -0.00015
const fill = new T.DirectionalLight(0xcde5ff, 0.86)
fill.position.set(7, -14, 12)
scene.add(sun, fill, new T.HemisphereLight(0xc7ddff, 0x918598, 1.42))
export function shadows() {
  renderer.shadowMap.needsUpdate = true
}
export const texture = new T.TextureLoader().load('./marble.jpg')
texture.wrapS = texture.wrapT = T.RepeatWrapping
texture.anisotropy = 4
const rock = stone(texture),
  statue = stone(texture, true)
const checkHeat = { value: new T.Vector3() }
const boardStone = stone(texture, false, checkHeat)
const ember = new T.PointLight(0xff2104, 0, 4)
scene.add(ember)
export function check(s) {
  const pos = place(s)
  checkHeat.value.set(pos.x, pos.y, 1)
  ember.position.copy(pos)
  ember.position.z += 0.65
  ember.intensity = 7
}
const meshes = {},
  tiles = [],
  pieces = new T.Group(),
  marks = new T.Group()
scene.add(pieces, marks)
function gradient(stops) {
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const ctx = c.getContext('2d'),
    g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
  stops.forEach(([t, a]) => g.addColorStop(t, 'rgba(255,255,255,' + a + ')'))
  ctx.fillStyle = g
  ctx.fillRect(0, 0, 128, 128)
  return new T.CanvasTexture(c)
}
export const soft = gradient([
  [0, 1],
  [0.3, 0.55],
  [1, 0],
])
const shade = new T.MeshBasicMaterial({
  map: gradient([
    [0, 1],
    [0.48, 0.85],
    [0.68, 0.32],
    [1, 0],
  ]),
  color: 0x150b0c,
  depthWrite: false,
  transparent: true,
  opacity: 0.86,
})
const contact = new T.PlaneGeometry(2.64, 2.64)
export const troops = new Map()
export function piece(s, key) {
  const p = new T.Mesh(meshes[key], statue)
  p.position.copy(place(s))
  p.scale.setScalar(0.472)
  p.rotation.z = keys.indexOf(key) < 6 ? 0 : Math.PI + (key === 'a2' ? 0.35 : 0)
  p.castShadow = p.receiveShadow = true
  const shadow = new T.Mesh(contact, shade)
  shadow.position.copy(p.position)
  shadow.position.z += 0.012
  p.userData = { key, shadow }
  troops.set(s, p)
  pieces.add(p, shadow)
  return p
}
export function remove(p) {
  pieces.remove(p, p.userData.shadow)
}
export function restore(board) {
  pieces.clear()
  troops.clear()
  for (const [s, k] of Object.entries(board)) piece(s, k)
  hatch(null, 0)
  shadows()
}
export function hatch(s, angle) {
  if (!tiles.length) return
  const o = new T.Object3D()
  for (let x = 0; x < 8; x++)
    for (let y = 0; y < 8; y++) {
      const name = square(x, y),
        pos = place(name),
        tile = tiles[(x + y) % 2]
      for (let i = 0; i < 4; i++) {
        const a = (i * Math.PI) / 2
        o.position.set(
          pos.x + Math.sin(a) * 1.393,
          pos.y - Math.cos(a) * 1.393,
          1.282,
        )
        o.rotation.set(name === s ? -angle : 0, 0, a, 'ZXY')
        o.updateMatrix()
        tile.setMatrixAt((x * 4 + Math.floor(y / 2)) * 4 + i, o.matrix)
      }
    }
  for (const t of tiles) t.instanceMatrix.needsUpdate = true
}
const ring = new T.RingGeometry(1.02, 1.13, 64),
  dot = new T.CircleGeometry(0.34, 48)
export function clearMarks() {
  for (const m of marks.children) m.material.dispose()
  marks.clear()
  ember.intensity = 0
  checkHeat.value.z = 0
}
export function mark(s, color, small = false) {
  const m = new T.Mesh(small ? dot : ring, new T.MeshBasicMaterial({ color }))
  m.position.copy(place(s))
  m.position.z += 0.035
  marks.add(m)
  const halo = new T.Mesh(
    contact,
    new T.MeshBasicMaterial({
      color,
      map: soft,
      transparent: true,
      opacity: 0.55,
      depthWrite: false,
    }),
  )
  halo.position.copy(m.position)
  halo.scale.setScalar(1.25)
  marks.add(halo)
}
const clouds = cloudBank()
export async function load() {
  await Promise.all(
    [...keys, 'a1tile', 'b1tile', 'arena0', 'arena1', 'arena2', 'arena3'].map(
      async (k) => (meshes[k] = await model(k)),
    ),
  )
  for (let i = 0; i < 3; i++) {
    const m = new T.Mesh(meshes['arena' + i], rock)
    m.castShadow = m.receiveShadow = true
    scene.add(m)
  }
  for (const key of ['a1tile', 'b1tile']) {
    const m = new T.InstancedMesh(meshes[key], boardStone, 128)
    m.receiveShadow = true
    m.frustumCulled = false
    tiles.push(m)
    scene.add(m)
  }
  const trees = new T.Mesh(
    meshes.arena3,
    new T.MeshLambertMaterial({ vertexColors: true }),
  )
  trees.castShadow = trees.receiveShadow = true
  scene.add(trees, foliage(trees.geometry), clouds)
  // Build irregular ridgelines outside the arena, fading into the cloud deck.
  const terrain = new T.PlaneGeometry(220, 220, 140, 140)
  const vertices = terrain.attributes.position
  for (let i = 0; i < vertices.count; i++) {
    const x = vertices.getX(i),
      y = vertices.getY(i),
      r = Math.hypot(x, y)
    const noise =
      Math.sin(x * 0.14 + y * 0.18) +
      Math.sin(y * 0.26 - x * 0.08) +
      Math.cos(x * 0.38 + y * 0.1) * 0.47
    vertices.setZ(
      i,
      -6 + noise * 4.7 + Math.sin(i * 97) * 1.55 - Math.max(0, 58 - r) * 1.7,
    )
  }
  terrain.computeVertexNormals()
  scene.add(
    new T.Mesh(
      terrain,
      new T.MeshLambertMaterial({
        color: 0xaab6c6,
        emissive: 0x686d7b,
        flatShading: true,
      }),
    ),
  )
}
const ray = new T.Raycaster(),
  plane = new T.Plane(new T.Vector3(0, 0, 1), -1.32)
export function pick(x, y, targets) {
  ray.setFromCamera(
    { x: (2 * x) / innerWidth - 1, y: 1 - (2 * y) / innerHeight },
    camera,
  )
  const point = ray.ray.intersectPlane(plane, new T.Vector3())
  if (!point) return
  const i = Math.floor(point.x / 2.8 + 4),
    j = Math.floor(point.y / 2.8 + 4)
  const s = i >= 0 && i < 8 && j >= 0 && j < 8 ? square(i, j) : null
  if (
    targets.includes(s) ||
    (troops.has(s) && point.distanceTo(place(s)) < 0.81)
  )
    return s
  const hit = ray.intersectObjects([...troops.values()], false)[0]
  if (hit) return [...troops].find(([, p]) => p === hit.object)[0]
  return s
}
export const view = { angle: 0, zoom: 1, finale: 0 }
let angle = 0,
  zoom = 1,
  ratio = Math.min(devicePixelRatio, 2)
function resize() {
  camera.aspect = innerWidth / innerHeight
  camera.updateProjectionMatrix()
  renderer.setPixelRatio(
    Math.min(ratio, Math.sqrt(3200000 / (innerWidth * innerHeight))),
  )
  renderer.setSize(innerWidth, innerHeight, false)
}
addEventListener('resize', resize)
resize()
const studio = new T.Scene(),
  eye = new T.PerspectiveCamera(31, 1, 0.1, 80)
eye.up.set(0, 0, 1)
studio.background = null
const rim = new T.DirectionalLight(0xffc473, 3.2)
rim.position.set(3, 4, 5)
const keyLight = new T.DirectionalLight(0xffecd4, 1.63)
keyLight.position.set(-4, -5, 6)
studio.add(rim, keyLight, fill.clone(), new T.AmbientLight(0xffefdf, 0.74))
const studioShade = new T.Mesh(
  new T.PlaneGeometry(1, 1),
  new T.MeshBasicMaterial({
    map: soft,
    transparent: true,
    opacity: 0.85,
    color: 0x020409,
    depthWrite: false,
  }),
)
studio.add(studioShade)
let hero, detail, index
export async function show(n) {
  index = n
  if (hero) studio.remove(hero)
  detail?.dispose()
  detail = null
  hero = null
  if (n === null) return
  const current = (hero = new T.Mesh(meshes[keys[n]], statue))
  studio.add(hero)
  try {
    const g = await model('portrait' + n)
    if (current !== hero) {
      g.dispose()
      return
    }
    detail = g
    hero.geometry = g
  } catch (e) {
    console.warn('Using summit model', index, e)
  }
}
let total = 0,
  frames = 0,
  idleTime = 0
export function draw(dt, time, active = true) {
  // Reduce idle GPU work on battery. Always redraw gestures and animation.
  idleTime += dt
  if (
    !active &&
    !hero &&
    Math.abs(angle - view.angle) < 0.0001 &&
    Math.abs(zoom - view.zoom) < 0.0001 &&
    idleTime < 0.08
  )
    return
  idleTime = 0
  if (
    active ||
    hero ||
    Math.abs(angle - view.angle) > 0.001 ||
    Math.abs(zoom - view.zoom) > 0.001
  ) {
    total += dt
    frames++
    if (total > 2) {
      const next = T.MathUtils.clamp(
        ratio + (frames / total < 43 ? -0.2 : frames / total > 57 ? 0.1 : 0),
        0.8,
        Math.min(devicePixelRatio, 2),
      )
      if (next !== ratio) {
        ratio = next
        resize()
      }
      total = frames = 0
    }
  }
  if (hero) {
    hero.rotation.z += dt * 0.39
    const { max, min } = hero.geometry.boundingBox
    const h = max.z - min.z
    studioShade.scale.set(h * 1.1, h * 1.1, 1)
    studioShade.position.z = -0.01
    eye.aspect = camera.aspect
    eye.updateProjectionMatrix()
    const d = Math.max(
      h * 3.06,
      (Math.max(max.x - min.x, max.y - min.y) * 2.6) / eye.aspect,
    )
    eye.position.set(0, -d, h * 0.5 + d * 0.13)
    eye.lookAt(0, 0, h * 0.5 - d * (innerHeight < 650 ? 0.05 : 0.031))
    renderer.setClearAlpha(0)
    renderer.render(studio, eye)
    return
  }
  const t = 1 - Math.exp(-14 * dt)
  angle += (view.angle - angle) * t
  zoom += (view.zoom - zoom) * t
  // Stay on a circular rail. Widen the lens as the near corner approaches.
  const d = Math.max(innerHeight < 650 ? 50 : 45, 48 / camera.aspect + 8) / zoom
  camera.zoom = 1 / (1 + 0.22 * Math.sin(angle * 2) ** 2)
  camera.updateProjectionMatrix()
  scene.fog.density = (0.21 + 0.65 * view.finale) / d
  scene.fog.color.setHex(0xd5deff).lerp(dusk, view.finale)
  scene.background.setHex(0xc6d9ef).lerp(dusk, view.finale)
  const pitch = 0.66 - 0.29 * view.finale
  const target = 1.25 + 3.1 * view.finale
  camera.position.set(
    Math.sin(angle) * d * Math.cos(pitch),
    -Math.cos(angle) * d * Math.cos(pitch),
    target + d * Math.sin(pitch),
  )
  camera.lookAt(0, 0, target)
  if (ember.intensity) {
    const pulse = 1 + 0.15 * Math.sin(time * 7.2) + 0.05 * Math.sin(time * 17.4)
    checkHeat.value.z = pulse
    ember.intensity = 7 * pulse
  }
  clouds.material.uniforms.time.value = time
  renderer.render(scene, camera)
}
