import './style.css'
import {
  createElement,
  ChessKing,
  ChessKnight,
  Volume2,
  VolumeX,
  Scan,
  CircleHelp,
  Play,
  Landmark,
  X,
  Undo2,
  RotateCcw,
  Pause,
  ChevronLeft,
  ChevronRight,
  ChessQueen,
  ChessRook,
  ChessBishop,
} from 'lucide'
import * as W from './world.js'
import { names, roles } from './models.js'
import {
  motion,
  victory,
  drift,
  resetEffects,
  unlock,
  level,
} from './effects.js'
import { Match, opera } from './game.js'

const icons = {
  ChessKing,
  ChessKnight,
  Volume2,
  Scan,
  CircleHelp,
  Play,
  Landmark,
  X,
  Undo2,
  RotateCcw,
  Pause,
  ChevronLeft,
  ChevronRight,
  ChessQueen,
  ChessRook,
  ChessBishop,
}
const $ = (id) => document.getElementById(id)
for (const el of document.querySelectorAll('[data-icon]')) {
  el.prepend(createElement(icons[el.dataset.icon]))
  if (el.ariaLabel) el.title = el.ariaLabel
}
let manual = new Match(),
  game = manual,
  demo = false,
  paused = false,
  speed = 1,
  delay = 0
let selected,
  choices = [],
  animate,
  portrait = null,
  ready = false,
  lastMove = ''
function kingSquare() {
  return game.chess.findPiece({ type: 'k', color: game.chess.turn() })[0]
}
function select(s) {
  selected = s
  choices = s ? game.chess.moves({ square: s, verbose: true }) : []
  W.clearMarks()
  if (s) {
    W.mark(s, 0xffc444)
    for (const m of choices)
      W.mark(
        m.to,
        m.captured ? 0xff5522 : 0xffce40,
        !m.captured && !m.isEnPassant(),
      )
  } else if (game.chess.inCheck()) {
    W.mark(kingSquare(), 0xff4821)
  }
  update()
}
function update() {
  const count = game.history.length,
    done = game.chess.isGameOver()
  $('number').textContent = demo
    ? 'Opera Game · ' + Math.max(1, Math.ceil(count / 2)) + ' / 17'
    : 'Move ' + String(game.chess.moveNumber()).padStart(2, '0')
  $('status').textContent =
    demo && !done
      ? paused
        ? 'Paused'
        : lastMove || 'Morphy · 1858'
      : game.status
  $('coin').classList.toggle('black', game.chess.turn() === 'b')
  $('cancel').hidden = !selected
  $('undo').disabled = !count || !!animate
  $('play').classList.toggle('active', !demo)
  $('demo').classList.toggle('active', demo)
  $('manual').hidden = demo
  $('replay').hidden = !demo
  $('pause').replaceChildren(createElement(paused ? Play : Pause))
  $('pause').title = $('pause').ariaLabel = paused ? 'Resume' : 'Pause'
  $('pause').disabled = done && !animate
}
function start(replay) {
  demo = replay
  game = demo ? new Match() : manual
  animate = null
  delay = 0.85
  paused = false
  lastMove = ''
  resetEffects()
  W.restore(game.board)
  if (game.chess.isCheckmate()) victory(kingSquare(), true)
  select()
}
function move(input) {
  const plan = game.move(input)
  const advance = motion(plan)
  animate = (dt, rate) => {
    if (!advance(dt, rate)) return false
    if (!game.chess.isCheckmate()) return true
    animate = victory(kingSquare())
    update()
    return false
  }
  lastMove = plan.san
  selected = null
  choices = []
  W.clearMarks()
  $('cancel').hidden = true
  $('undo').disabled = true
  if (demo) update()
}
function tap(x, y) {
  if (!ready || demo || animate || game.chess.isGameOver()) return
  const s = W.pick(
    x,
    y,
    choices.map((m) => m.to),
  )
  const choice = choices.find((m) => m.to === s)
  if (choice) {
    if (choice.promotion) {
      $('promote').showModal()
      for (const b of document.querySelectorAll('[data-piece]'))
        b.onclick = () => {
          $('promote').close()
          move({ from: selected, to: s, promotion: b.dataset.piece })
        }
    } else move({ from: selected, to: s })
  } else
    select(
      s && s !== selected && game.chess.get(s)?.color === game.chess.turn()
        ? s
        : null,
    )
}
function gallery(n) {
  portrait = n === null ? null : (n + 13) % 13
  document.body.classList.toggle('gallery', portrait !== null)
  $('exhibit').hidden = portrait === null
  W.show(portrait)
  if (portrait === null) return
  $('name').textContent = names[portrait]
  $('role').textContent =
    (portrait < 6 ? 'Black' : 'White') + ' ' + roles[portrait]
  $('dots').innerHTML = names
    .map((_, i) => '<i class="' + (i === portrait ? 'on' : '') + '"></i>')
    .join('')
}
$('gallery').onclick = () => gallery(12)
$('close').onclick = () => gallery(null)
$('prev').onclick = () => gallery(portrait - 1)
$('next').onclick = () => gallery(portrait + 1)
$('play').onclick = () => (demo ? start(false) : select())
$('demo').onclick = () => {
  if (!demo) start(true)
}
$('back').onclick = () => start(true)
$('pause').onclick = () => {
  paused = !paused
  update()
}
$('speed').onclick = () => {
  speed = speed === 1 ? 2 : speed === 2 ? 0.5 : 1
  $('speed').textContent = speed + '×'
}
$('undo').onclick = () => {
  game.undo()
  start(false)
}
$('restart').onclick = () => $('confirm').showModal()
$('new').onclick = () => {
  $('confirm').close()
  manual = new Match()
  start(false)
}
$('cancel').onclick = () => select()
$('center').onclick = () => {
  W.view.angle = Math.round(W.view.angle / (2 * Math.PI)) * 2 * Math.PI
  W.view.zoom = 1
}
$('help').onclick = () => $('info').showModal()
for (const el of document.querySelectorAll('.dismiss'))
  el.onclick = () => el.closest('dialog').close()
$('audio').onclick = () => {
  $('mixer').hidden = !$('mixer').hidden
}
for (const id of ['music', 'effects']) {
  const slider = $(id)
  slider.value = localStorage.getItem(id) ?? slider.value
  slider.oninput = () => {
    level(id, slider.value / 100)
    localStorage.setItem(id, slider.value)
    $('audio').replaceChildren(
      createElement(
        +$('music').value || +$('effects').value ? Volume2 : VolumeX,
      ),
    )
  }
  slider.oninput()
}
addEventListener(
  'pointerdown',
  (e) => {
    unlock()
    if (!e.target.closest('#audio,#mixer')) $('mixer').hidden = true
  },
  true,
)
addEventListener('keydown', (e) => {
  if (document.querySelector('dialog[open]')) return
  if (e.key === 'Escape') {
    if (portrait !== null) gallery(null)
    else if (!$('mixer').hidden) $('mixer').hidden = true
    else if (!animate && ready) select()
  }
  if (portrait !== null && ['ArrowRight', 'ArrowLeft'].includes(e.key))
    gallery(portrait + (e.key === 'ArrowRight' ? 1 : -1))
})
const pointers = new Map(),
  canvas = W.canvas
let origin,
  drag = false
function zoom(factor) {
  W.view.zoom = Math.max(0.59, Math.min(1.95, W.view.zoom * factor))
}
function span() {
  const [a, b] = pointers.values()
  return Math.max(1, Math.hypot(a.x - b.x, a.y - b.y))
}
canvas.onpointerdown = (e) => {
  if (e.button !== 0) return
  canvas.setPointerCapture(e.pointerId)
  pointers.set(e.pointerId, e)
  if (pointers.size === 1) {
    origin = e
    drag = false
  } else drag = true
}
canvas.onpointermove = (e) => {
  const prev = pointers.get(e.pointerId)
  if (!prev) return
  const dist = pointers.size === 2 ? span() : 0
  pointers.set(e.pointerId, e)
  if (Math.hypot(origin.x - e.x, origin.y - e.y) > 7) drag = true
  if (portrait !== null) return
  if (dist) zoom(span() / dist)
  else if (drag) W.view.angle -= ((e.x - prev.x) * 5) / innerWidth
}
canvas.onpointerup = (e) => {
  if (!pointers.delete(e.pointerId) || pointers.size) return
  if (portrait !== null) {
    if (Math.abs(e.x - origin.x) > 38)
      gallery(portrait + Math.sign(origin.x - e.x))
  } else if (!drag) tap(e.x, e.y)
}
canvas.onpointercancel = (e) => {
  pointers.delete(e.pointerId)
  drag = true
}
canvas.onwheel = (e) => {
  e.preventDefault()
  if (portrait === null)
    zoom(Math.exp(-e.deltaY * (e.deltaMode ? 0.035 : 0.0012)))
}
let last = 0,
  activeUntil = 0
function frame(ms) {
  const dt = Math.min(0.1, (ms - last) / 1000)
  last = ms
  if (portrait === null && !paused && !document.querySelector('dialog[open]')) {
    const rate = demo ? speed : 1
    if (animate) {
      if (animate(dt * rate, rate)) {
        animate = null
        delay = 0.69
        select()
      }
    } else if (
      demo &&
      game.history.length < opera.length &&
      (delay -= dt * rate) <= 0
    )
      move(opera[game.history.length])
    drift(dt * rate)
  }
  if ((animate && !paused) || pointers.size) activeUntil = ms + 1400
  W.draw(dt, ms * 0.001, ms < activeUntil || ms < 2000)
  requestAnimationFrame(frame)
}
W.load()
  .then(() => {
    start(false)
    ready = true
    $('loading').hidden = true
    document.querySelector('footer').hidden = false
    requestAnimationFrame(frame)
  })
  .catch((err) => {
    console.error(err)
    $('loading').textContent = 'Could not load the summit. Reload to retry.'
  })
