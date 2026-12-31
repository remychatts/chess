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
  const raf = window.requestAnimationFrame
  window.requestAnimationFrame = (f) => {
    if (f.name === 'frame') window.next = f
    else raf(f)
  }
})
await p.route('**/world.js*', async (r) => {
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
      .find((e) => e.name.includes('/world.js')).name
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
  tick(700)
  const end = document.getElementById('status').textContent
  click('play')
  return [capture, before, end, W.troops.size, W.troops.get('e4')?.userData.key]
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
