// Drive the game clock without GPU rasterization for deterministic interaction checks.
import { chromium } from 'playwright'
import assert from 'node:assert/strict'
const b = await chromium.launch({
  executablePath: process.env.CHROMIUM,
  args: ['--no-sandbox', '--enable-unsafe-swiftshader'],
})
const p = await b.newPage({ viewport: { width: 1280, height: 850 } })
p.on('pageerror', console.error)
await p.addInitScript(() => {
  // Track the crash, launches, recorded reports and crackles separately.
  const start = AudioBufferSourceNode.prototype.start
  window.booms = 0
  window.launches = window.reports = window.crackles = 0
  AudioBufferSourceNode.prototype.start = function (...args) {
    if (
      this.buffer?.duration === 1 &&
      this.buffer.getChannelData(0).some(Math.abs)
    )
      window.booms++
    const duration = this.buffer?.duration
    if (Math.abs(duration - 0.64) < 0.001) window.launches++
    if (!args.length && Math.abs(duration - 2.6) < 0.01) window.reports++
    if (Math.abs(duration - 1.55) < 0.001) window.crackles++
    return start.apply(this, args)
  }
  const raf = window.requestAnimationFrame
  window.requestAnimationFrame = (f) => {
    if (f.name === 'frame') window.next = f
    else raf(f)
  }
})
await p.route('**/src/world.js*', async (r) => {
  const res = await r.fetch()
  await r.fulfill({
    response: res,
    body: (await res.text()).replace(
      /renderer\.render\(scene,\s*camera\)/,
      'camera.updateMatrixWorld();scene.updateMatrixWorld(true)',
    ),
  })
})
await p.goto('http://localhost:5173')
await p.waitForFunction(() => window.next, null, { polling: 200 })
const status = await p.evaluate(async () => {
  const W = await import(
    performance
      .getEntriesByType('resource')
      .find((e) => e.name.includes('/src/world.js')).name
  )
  let t = 0
  const tick = (n) => {
    for (let i = 0; i < n; i++) window.next((t += 100))
  }
  tick(1)
  W.camera.updateMatrixWorld()
  W.scene.updateMatrixWorld(true)
  const click = (id) => document.getElementById(id).click()
  function tap(s) {
    const v = W.place(s).project(W.camera)
    const init = {
      clientX: (1 + v.x) * 640,
      clientY: (1 - v.y) * 425,
      pointerId: 1,
      button: 0,
    }
    W.canvas.setPointerCapture = () => {}
    W.canvas.onpointerdown(new PointerEvent('pointerdown', init))
    W.canvas.onpointerup(new PointerEvent('pointerup', init))
  }
  for (const s of ['e2', 'e4', 'd7', 'd5', 'e4', 'd5']) {
    tap(s)
    if (s === 'd5' && W.troops.has('d5')) {
      const pawn = W.troops.get('e4'),
        victim = W.troops.get('d5')
      tick(3)
      if (
        pawn.position.equals(W.place('e4')) ||
        !victim.position.equals(W.place('d5'))
      )
        throw Error('Slider must approach before the hatch opens')
      tick(3)
      const stop = pawn.position.clone()
      tick(7)
      if (!pawn.position.equals(stop) || victim.position.z >= 1.32)
        throw Error('Slider must wait for the victim to fall')
      tick(6)
      if (W.troops.has('d5') || pawn.position.equals(stop))
        throw Error('Final slide must follow hatch closure')
    }
    tick(32)
    W.scene.updateMatrixWorld(true)
  }
  const capture = [W.troops.size, W.troops.get('d5')?.userData.key]
  click('undo')
  click('demo')
  click('speed')
  tick(20)
  click('pause')
  const before = document.getElementById('status').textContent
  tick(100)
  click('pause')
  for (let i = 0; i < 700 && !W.view.finale; i++) tick(1)
  const king = W.troops.get('e8')
  if (!W.view.finale || king.position.z < 1.9)
    throw Error('Missing king impact')
  tick(10)
  const visibleShells = () => {
    let count = 0
    W.scene.traverseVisible((obj) => {
      if (obj.isLineSegments) count++
    })
    return count
  }
  const playing = window.reports
  if (!visibleShells() || playing < 1) throw Error('Missing fireworks or boom')
  const pitch = W.view.finale
  click('pause')
  tick(30)
  if (pitch !== W.view.finale || playing !== window.reports)
    throw Error('Finale failed to pause')
  click('pause')
  tick(40)
  if (
    visibleShells() ||
    window.booms !== 1 ||
    window.launches !== 8 ||
    window.reports !== 8 ||
    window.crackles !== 8
  )
    throw Error('Expected one crash and eight launches, reports and crackles')
  if (W.view.finale || Math.abs(king.matrixWorld.elements[10]) > 0.001)
    throw Error('King must remain horizontal after fireworks')
  const end = document.getElementById('status').textContent
  click('play')
  const result = [
    capture,
    before,
    end,
    W.troops.size,
    W.troops.get('e4')?.userData.key,
  ]
  click('undo')
  click('undo')
  tick(1)
  for (const square of ['f2', 'f3', 'e7', 'e5', 'g2', 'g4', 'd8', 'h4']) {
    tap(square)
    tick(20)
  }
  tick(70)
  const whiteKing = W.troops.get('e1')
  if (
    Math.abs(whiteKing.matrixWorld.elements[10]) > 0.001 ||
    document.getElementById('status').textContent !== 'Black wins · Checkmate'
  )
    throw Error('White king should fall in Fool’s Mate')
  click('demo')
  click('play')
  tick(1)
  if (W.troops.get('e1').position.z !== whiteKing.position.z)
    throw Error('Returning to match must restore the fallen king')
  click('undo')
  if (W.troops.get('e1').position.z !== W.place('e1').z)
    throw Error('Undo must stand the king back up')
  const { motion } = await import('./src/effects.js')
  const knight = W.troops.get('b1')
  const target = W.piece('c3', 'a7')
  const advance = motion({
    motions: [{ from: 'b1', to: 'c3', arc: true }],
    captured: 'c3',
  })
  advance(0.6, 1)
  if (knight.position.z < 5 || target.position.z >= 1.32)
    throw Error('Knight and victim must move together')
  advance(0.9, 1)
  if (W.troops.has('c3') || knight.position.z <= 1.32)
    throw Error('Hatch must close before landing')
  if (
    !advance(0.3, 1) ||
    W.troops.get('c3') !== knight ||
    !knight.position.equals(W.place('c3'))
  )
    throw Error('Knight failed to land')
  return result
})
console.log(status)
await b.close()
assert.deepEqual(status, [
  [31, 'a2'],
  'Paused',
  'White wins · Checkmate',
  32,
  'a2',
])
