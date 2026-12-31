import { Chess } from 'chess.js'
import { keys } from './models.js'
export const opera =
  'e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 Bxb5+ Nbd7 O-O-O Rd8 Rxd7 Rxd7 Rd1 Qe6 Bxd7+ Nxd7 Qb8+ Nxb8 Rd8#'.split(
    ' ',
  )
export class Match {
  constructor() {
    this.chess = new Chess()
    this.board = {}
    for (const [rank, list] of [
      [1, 'a1 b1 c1 d1 e1 f1 b1 a1'],
      [2, 'a2 '.repeat(8)],
      [7, 'a7 '.repeat(8)],
      [8, 'a8 b8 c8 d8 e8 c8 b8 a8'],
    ]) {
      list
        .trim()
        .split(' ')
        .forEach((k, i) => (this.board['abcdefgh'[i] + rank] = k))
    }
    this.history = []
  }
  undo() {
    if (!this.history.length) return
    this.board = this.history.pop()
    this.chess.undo()
  }
  move(input) {
    const m = this.chess.move(input)
    const { from, to, color, promotion } = m
    this.history.push({ ...this.board })
    const captured = m.isEnPassant() ? to[0] + from[1] : m.captured ? to : null
    if (captured) delete this.board[captured]
    const motions = []
    const shift = (a, b, arc) => {
      motions.push({ from: a, to: b, arc })
      this.board[b] = this.board[a]
      delete this.board[a]
    }
    // Test the physical clearance of the sliding bases in square units.
    // A knight may slide when both squares beside its diagonal path are free.
    const dx = to.charCodeAt(0) - from.charCodeAt(0),
      dy = to[1] - from[1]
    const blocked = Object.keys(this.board).some((s) => {
      const x = s.charCodeAt(0) - from.charCodeAt(0),
        y = s[1] - from[1]
      const t = (x * dx + y * dy) / (dx * dx + dy * dy)
      return t > 0 && t < 1 && Math.hypot(x - t * dx, y - t * dy) < 0.55
    })
    shift(from, to, blocked)
    if (m.isKingsideCastle()) shift('h' + to[1], 'f' + to[1], true)
    if (m.isQueensideCastle()) shift('a' + to[1], 'd' + to[1], true)
    if (promotion)
      this.board[to] =
        keys[
          (color === 'w' ? 6 : 0) +
            'prnbq'.indexOf(promotion) +
            (color === 'w' && promotion === 'q' ? 1 : 0)
        ]
    return {
      motions,
      captured,
      promotion: promotion && this.board[to],
      san: m.san,
    }
  }
  get status() {
    const c = this.chess,
      white = c.turn() === 'w'
    if (c.isCheckmate())
      return (white ? 'Black' : 'White') + ' wins · Checkmate'
    if (c.isStalemate()) return 'Stalemate'
    if (c.isDraw()) return 'Draw'
    return (
      (white ? 'White' : 'Black') + (c.inCheck() ? ' in check' : ' to move')
    )
  }
}
