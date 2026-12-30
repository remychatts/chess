import test from 'node:test'
import assert from 'node:assert/strict'
import { Match, opera } from '../src/game.js'
import { keys } from '../src/models.js'
function checkBoard(g) {
  const positions = g.chess.board().flat().filter(Boolean)
  assert.equal(Object.keys(g.board).length, positions.length)
  for (const { square, type, color } of positions) {
    const i = keys.indexOf(g.board[square])
    assert.equal('prnbqkprnbbqk'[i], type)
    assert.equal(i < 6 ? 'b' : 'w', color)
  }
}
test('Opera Game, including queenside castling and undo to original sculpture identities', () => {
  const g = new Match(),
    start = { ...g.board }
  for (const san of opera) {
    const plan = g.move(san)
    checkBoard(g)
    if (san === 'O-O-O')
      assert.deepEqual(plan.motions[1], { from: 'a1', to: 'd1', arc: true })
  }
  assert.equal(g.status, 'White wins · Checkmate')
  for (const _ of opera) {
    g.undo()
    checkBoard(g)
  }
  assert.deepEqual(g.board, start)
})
test('en passant opens the captured pawn’s hatch', () => {
  const g = new Match()
  for (const m of ['e4', 'a6', 'e5', 'd5']) g.move(m)
  assert.equal(g.move('exd6').captured, 'd5')
  checkBoard(g)
})
test('promotion choices for both sides', () => {
  for (const type of 'qrbn') {
    const g = new Match()
    for (const m of ['a4', 'h5', 'a5', 'h4', 'a6', 'h3', 'axb7', 'hxg2'])
      g.move(m)
    g.move({ from: 'b7', to: 'a8', promotion: type })
    g.move({ from: 'g2', to: 'h1', promotion: type })
    checkBoard(g)
  }
})
test('illegal moves leave manual history intact and threefold repetition draws', () => {
  const g = new Match()
  assert.throws(() => g.move('e5'))
  assert.equal(g.history.length, 0)
  for (const m of 'Nf3 Nf6 Ng1 Ng8 Nf3 Nf6 Ng1 Ng8'.split(' ')) g.move(m)
  assert.equal(g.status, 'Draw')
})
test('only obstructed knight paths require a leap', () => {
  const g = new Match()
  assert.ok(g.move('Nf3').motions[0].arc)
  g.move('e5')
  assert.equal(g.move('Ng5').motions[0].arc, false)
})
