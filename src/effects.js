import { shaft } from './heat.js'
import { topple, fireworks, clearSky } from './victory.js'
import * as T from 'three'
import * as W from './world.js'
import score from './assets/music.mp3'
const music = new Audio(score)
music.loop = true
const clips = {},
  ctx = new AudioContext(),
  gain = ctx.createGain()
gain.connect(ctx.destination)
const scoreGain = ctx.createGain()
ctx.createMediaElementSource(music).connect(scoreGain).connect(ctx.destination)
export function level(track, value) {
  if (track === 'music') scoreGain.gain.value = value
  else gain.gain.value = value
}
for (const k of ['impact', 'scrape', 'fire', 'shell']) {
  fetch('./' + k + '.mp3')
    .then((r) => r.arrayBuffer())
    .then((buf) => ctx.decodeAudioData(buf))
    .then((c) => (clips[k] = c))
    .catch(console.warn)
}
export function unlock() {
  if (ctx.state === 'suspended') ctx.resume()
  if (music.paused) music.play().catch(() => {})
}
function sound(k, volume, rate = 1) {
  if (!clips[k]) return
  const src = ctx.createBufferSource(),
    g = ctx.createGain()
  src.buffer = clips[k]
  src.playbackRate.value = rate
  g.gain.value = volume
  src.connect(g).connect(gain)
  src.start(0, k === 'scrape' ? 0.31 : k === 'fire' ? 0.17 : 0)
}
const flame = new T.PointLight(0xff5105, 0, 8)
const pit = shaft(W.texture)
const glow = new T.Sprite(
  new T.SpriteMaterial({
    map: W.soft,
    color: 0xff7a10,
    blending: T.AdditiveBlending,
    depthWrite: false,
  }),
)
glow.scale.setScalar(6)
const fire = new T.Group()
fire.add(flame, pit, glow)
fire.visible = false
W.scene.add(fire)
flame.position.z = 0.7
const particles = []
for (let i = 0; i < 110; i++) {
  const sprite = new T.Sprite(
    new T.SpriteMaterial({ map: W.soft, depthWrite: false, transparent: true }),
  )
  sprite.visible = false
  W.scene.add(sprite)
  particles.push(sprite)
}
let cursor = 0
function burst(pos, count, sparks = false) {
  for (let i = 0; i < count; i++) {
    const p = particles[cursor++ % particles.length],
      a = Math.random() * Math.PI * 2
    const u = p.userData,
      scale = Math.random()
    u.life = 0
    u.speed = 0.65 + Math.random()
    u.sparks = sparks
    u.v = new T.Vector3(Math.cos(a), Math.sin(a), 0)
    p.position.copy(pos).addScaledVector(u.v, sparks ? 0.28 : 0.64)
    u.v.multiplyScalar(1 + scale)
    u.v.z = sparks ? 3 + scale * 5 : 0.4 + scale
    p.material.color.set(sparks ? 0xff9a20 : 0xdecbb0)
    p.material.blending = sparks ? T.AdditiveBlending : T.NormalBlending
    p.visible = true
  }
}
export function drift(dt) {
  for (const p of particles)
    if (p.visible) {
      const u = p.userData
      u.life += dt * u.speed
      p.position.addScaledVector(u.v, dt)
      u.v.z -= dt * (u.sparks ? 8 : 1)
      p.scale.setScalar(u.sparks ? 0.18 : 0.48 + u.life * 1.4)
      p.material.opacity = (1 - u.life) * (u.sparks ? 1 : 0.34)
      if (u.life >= 1) p.visible = false
    }
}
const clamp = (x) => Math.max(0, Math.min(1, x))
const smooth = (x) => x * x * (3 - 2 * x)
export function motion({ motions, captured, promotion }) {
  const victim = W.troops.get(captured)
  const at = victim && W.place(captured)
  const movers = motions.map(({ from, to, arc }) => ({
    p: W.troops.get(from),
    a: W.place(from),
    b: W.place(to),
    from,
    to,
    arc,
  }))
  const duration = movers.some((m) => m.arc)
    ? 1.32
    : Math.min(1.54, 0.76 + movers[0].a.distanceTo(movers[0].b) * 0.059)
  const { a, b, arc } = movers[0]
  const slide = victim && !arc
  const stop = b.clone()
  if (slide) {
    // Keep the whole base off the hatch. Approach straight files/ranks
    // slightly off centre so the victim stays visible behind the attacker.
    const dx = Math.sign(a.x - b.x),
      dy = Math.sign(a.y - b.y)
    const gap = dx && dy ? 1.72 : 2.16
    stop.x += dx * gap + (dx ? 0 : -Math.sign(b.x) * 0.95)
    stop.y += dy * gap + (dy ? 0 : -Math.sign(b.y) * 0.95)
  }
  const approach = slide ? 0.32 + 0.054 * a.distanceTo(stop) : 0
  const hatchTime = 1.41
  // Leave a gap behind the fully open leaves so they read against the stone.
  const hatchAngle = 1.34
  const finish = slide ? approach + hatchTime : 0
  const travel = slide ? 0.48 : victim ? hatchTime + 0.32 : duration
  let time = 0,
    opened = false,
    closed = !victim,
    dust = 0
  return (dt, speed) => {
    if (!time) {
      sound('scrape', arc ? 0.28 : 0.9, (1.18 / duration) * speed)
      for (const { a } of movers) burst(a, 12)
    }
    time += dt
    const elapsed = time - approach
    if (!closed && elapsed >= 0) {
      if (!opened) {
        opened = true
        fire.position.copy(at)
        fire.visible = true
        sound('scrape', 0.83, 1.35)
        sound('fire', 1.1)
        burst(at, 42, true)
      }
      const fall = clamp((elapsed - 0.15) / 0.84)
      W.hatch(
        captured,
        hatchAngle *
          smooth(clamp(elapsed / 0.4)) *
          smooth(clamp((hatchTime - elapsed) / 0.46)),
      )
      victim.position.z = at.z - 10 * fall * fall
      victim.rotation.x = fall * 0.56
      victim.userData.shadow.visible = false
      pit.material.uniforms.time.value = elapsed
      const flicker =
        0.94 + 0.1 * Math.sin(31 * elapsed) + 0.07 * Math.sin(53 * elapsed)
      const firelight = flicker * Math.sin(Math.PI * clamp(elapsed / hatchTime))
      flame.intensity = 65 * firelight
      glow.material.opacity = (85 / 110) * firelight
      if (elapsed < 1) burst(at, 2, true)
      if (elapsed >= hatchTime) {
        W.remove(victim)
        W.troops.delete(captured)
        closed = true
        fire.visible = false
        sound('impact', 0.45, 1.1)
        burst(at, 22)
      }
      if (slide && closed) sound('scrape', 0.58, 1.8 * speed)
    }
    const approaching = slide && !closed
    const t = approaching
      ? clamp(time / approach)
      : clamp((time - finish) / travel)
    const landed = !approaching && t === 1
    dust += dt
    for (const { p, a, b, arc, from, to } of movers) {
      p.position.lerpVectors(
        slide && closed ? stop : a,
        approaching ? stop : b,
        smooth(t),
      )
      const lift = arc ? 4 * 5.3 * t * (1 - t) : 0
      p.position.z += lift
      const sh = p.userData.shadow
      sh.position.copy(p.position)
      sh.position.z = 1.332
      sh.scale.setScalar(1 / (1 + lift))
      if (!arc && !(approaching && t === 1) && dust > 0.05) burst(p.position, 3)
      if (landed) {
        p.position.copy(b)
        burst(b, arc ? 38 : 18)
        W.troops.delete(from)
        W.troops.set(to, p)
        if (promotion) {
          W.remove(p)
          W.piece(to, promotion)
        }
      }
    }
    if (dust > 0.05) dust = 0
    W.shadows()
    if (landed)
      sound(
        'impact',
        movers.some((m) => m.arc) ? 0.93 : 0.47,
        0.82 + Math.random() * 0.18,
      )
    return landed
  }
}
export function resetEffects() {
  clearSky()
  for (const source of fireworksAudio) source.stop()
  fireworksAudio.clear()
  fire.visible = false
  particles.forEach((p) => (p.visible = false))
}

// Shape a short crack and a low, rolling tail through the effects mixer.
function boom(volume = 0.6) {
  const length = ctx.sampleRate
  const buffer = ctx.createBuffer(1, length, ctx.sampleRate)
  const samples = buffer.getChannelData(0)
  let rumble = 0
  const pitch = 55 + Math.random() * 30
  for (let i = 0; i < length; i++) {
    const t = i / length
    const noise = Math.random() * 2 - 1
    rumble += 0.035 * (noise - rumble)
    samples[i] =
      volume *
      (noise * Math.exp(-60 * t) +
        2 * rumble * Math.exp(-5 * t) +
        0.5 *
          Math.sin(2 * Math.PI * pitch * t * (1 - 0.4 * t)) *
          Math.exp(-9 * t))
  }
  const source = ctx.createBufferSource()
  source.buffer = buffer
  source.connect(gain)
  source.start()
}
// Layer the recorded report with a launch whistle and scattered after-cracks.
const fireworksAudio = new Set()
function makeLaunch() {
  const buffer = ctx.createBuffer(
    1,
    Math.round(0.64 * ctx.sampleRate),
    ctx.sampleRate,
  )
  const data = buffer.getChannelData(0)
  let phase = 0,
    hiss = 0
  for (let i = 0; i < data.length; i++) {
    const u = i / data.length
    phase +=
      (2 * Math.PI * (780 + 1050 * u + 35 * Math.sin(32 * u))) / ctx.sampleRate
    hiss += 0.27 * (Math.random() * 2 - 1 - hiss)
    data[i] =
      Math.sin(Math.PI * u) * (0.07 * Math.sin(phase) + 0.21 * hiss) +
      0.7 * hiss * Math.exp(-18 * u)
  }
  return buffer
}
function makeCrackle() {
  const buffer = ctx.createBuffer(
    1,
    Math.round(1.55 * ctx.sampleRate),
    ctx.sampleRate,
  )
  const data = buffer.getChannelData(0)
  for (let n = 0; n < 95; n++) {
    const u = Math.random()
    const start = Math.floor((0.18 + u * 1.3) * ctx.sampleRate)
    const volume = (1 - u) * (0.06 + 0.24 * Math.random())
    for (let j = 0; j < 0.035 * ctx.sampleRate; j++)
      data[start + j] +=
        volume * (Math.random() * 2 - 1) * Math.exp((-185 * j) / ctx.sampleRate)
  }
  return buffer
}
function fireworkSound(kind, x, radius, rate) {
  const pan = ctx.createStereoPanner()
  pan.pan.value = x
  pan.connect(gain)
  function play(buffer, speed, volume) {
    const source = ctx.createBufferSource(),
      level = ctx.createGain()
    source.buffer = buffer
    source.playbackRate.value = speed
    level.gain.value = volume
    source.connect(level).connect(pan)
    fireworksAudio.add(source)
    source.onended = () => fireworksAudio.delete(source)
    source.start()
  }
  if (kind === 'launch') {
    clips.launch ??= makeLaunch()
    play(clips.launch, rate, 0.78)
  } else {
    if (clips.shell)
      play(clips.shell, 1.52 - radius * 1.35, 0.54 + radius * 0.45)
    else boom(0.5)
    play(makeCrackle(), Math.sqrt(rate), 0.62)
  }
}
export function victory(square, settled = false) {
  const { pose, impact } = topple(square)
  const flat = Math.PI / 2
  if (settled) {
    pose(flat)
    return null
  }
  let time = 0,
    crashed = false
  sound('scrape', 0.9, 0.7)
  return (dt, rate) => {
    time += dt
    const after = time - 1.25
    if (after < 0) {
      const t = time / 1.25
      pose(flat * t ** 3 + 0.06 * Math.sin(3 * Math.PI * t) * (1 - t))
      return false
    }
    if (!crashed) {
      crashed = true
      sound('impact', 1.25, 0.61)
      boom(0.95)
      burst(impact, 64)
      burst(impact, 44, true)
    }
    if (after < 0.5)
      pose(flat - 0.16 * Math.abs(Math.sin(13 * after)) * Math.exp(-6 * after))
    else if (after - dt < 0.5) pose(flat)
    W.view.finale =
      smooth(clamp(after / 1.15)) * smooth(clamp((5.85 - after) / 0.95))
    fireworks(after - 0.6, fireworkSound, rate)
    return after >= 5.85
  }
}
