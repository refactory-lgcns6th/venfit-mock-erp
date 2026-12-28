import assert from 'node:assert/strict'
import test from 'node:test'
import { isChatVisible } from '../src/app/enterprisePlayback.ts'

function entry(viewHeight, ratio) {
  return {
    isIntersecting: ratio > 0,
    intersectionRatio: ratio,
    rootBounds: { height: viewHeight - 130 },
    boundingClientRect: { height: 365 },
  }
}

test('높이 300px에서 채팅이 보이면 재생함', () => {
  assert.equal(isChatVisible(entry(300, 170 / 365)), true)
  assert.equal(isChatVisible(entry(300, .2)), false)
  assert.equal(isChatVisible(entry(300, 0)), false)
})

test('일반 화면에서는 채팅창의 절반이 보일 때 재생함', () => {
  assert.equal(isChatVisible(entry(720, .49)), false)
  assert.equal(isChatVisible(entry(720, .5)), true)
})
