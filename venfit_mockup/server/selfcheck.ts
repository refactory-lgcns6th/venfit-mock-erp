// 실제 VDF를 대상으로 목업 HTTP 카드 액션을 검사한다.
import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { randomUUID } from 'node:crypto'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import type { Card, StreamEvent, User } from '../shared/contract.ts'

process.env.VENFIT_STORE ??= join(tmpdir(), `venfit-check-${randomUUID()}.json`)
process.env.VENFIT_DEMO_REPLIES = '1'
process.env.VENFIT_REPLY_MS ??= '300'
delete process.env.ANTHROPIC_API_KEY
delete process.env.ANTHROPIC_AUTH_TOKEN
const { USERS, handleApi } = await import('./api.ts')
const { tools } = await import('./agent.ts')
const { vdf } = await import('./vdf.ts')
const store = await import('./store.ts')
type Session = ReturnType<typeof store.createSession>
type RecordCard = Extract<Card, { type: 'erp_record' }>
type ReceiptCard = Extract<Card, { type: 'erp_receipt' }>

const buyer = USERS.find((u) => u.role === 'buyer')!
const server = createServer((req, res) => { void handleApi(req, res) })
await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve))
const address = server.address()
assert.ok(address && typeof address === 'object')
const base = `http://127.0.0.1:${address.port}/api`
const emit = () => {}

async function click(user: User, s: Session, card: Card, action: string, payload?: unknown, expectedError?: RegExp) {
  const res = await fetch(`${base}/sessions/${s.id}/act`, {
    method: 'POST', headers: { 'X-Venfit-User': user.id, 'Content-Type': 'application/json' },
    body: JSON.stringify({ cardId: card.id, action, payload }),
  })
  assert.equal(res.status, 200)
  const events: StreamEvent[] = (await res.text()).trim().split('\n').map((line) => JSON.parse(line))
  const error = events.find((event) => event.type === 'error')?.text
  if (expectedError) assert.match(error ?? '', expectedError)
  else assert.equal(error, undefined)
}

async function turn(name: string, input: unknown, s: Session, user = buyer) {
  const cards: Card[] = []
  const out = await tools[name].run(input, { user, s, cards, emit })
  assert.ok(!out || typeof out !== 'object' || !('error' in out), JSON.stringify(out))
  store.addMessage(s, { role: 'assistant', text: '', cards })
  store.syncPending(s)
  return cards
}

const cardsOf = (s: Session) => s.messages.flatMap((msg) => msg.cards)
const record = (s: Session, type: RecordCard['recordType']) =>
  cardsOf(s).filter((c): c is RecordCard => c.type === 'erp_record' && c.recordType === type).at(-1)!
const result = (s: Session) => cardsOf(s).find((c): c is ReceiptCard => c.type === 'erp_receipt')!
const topic = { request_key: 'PR-1043', line_no: 10 }

async function waitForQuote(vendor: string, version: number) {
  const end = Date.now() + 10000
  while (Date.now() < end) {
    if (store.quotes().some((q) => q.requestKey === topic.request_key && q.lineNo === topic.line_no && q.vendor === vendor && q.version === version)) return
    await new Promise((resolve) => setTimeout(resolve, 75))
  }
  assert.fail(`${vendor} v${version} 회신 대기 시간 초과`)
}

async function flow(vendor: string, negotiated: boolean) {
  const s = store.createSession(buyer.id)
  const due = new Date(Date.now() + 2 * 86400000).toISOString()
  const [draft] = await turn('draft_rfq_mails', { ...topic, vendors: [vendor], due }, s)
  assert.equal(draft.type, 'mail')
  assert.equal(s.noticeText, '승인 대기 1')
  await click(buyer, s, draft, 'edit', { subject: '견적요청 · 확인한 제목', version: 1 })
  await click(buyer, s, draft, 'approve', { version: 1 }, /초안이 바뀌었어요/)
  s.hold = { reason: '시연용 보류', at: store.now() }
  await click(buyer, s, draft, 'approve', { version: 2 }, /보류 중이라/)
  s.hold = null
  await click(buyer, s, draft, 'approve', { version: 2 })
  const sent = store.outbox().find((o) => o.sessionId === s.id)!
  assert.match(sent.rfq ?? '', /^\d{10}$/)
  assert.ok(sent.messageId)
  s.hold = { reason: '회신만 기록', at: store.now() }
  await waitForQuote(vendor, 1)
  assert.ok(s.messages.some((m) => m.text.includes('시연 견적 도착 (보류 중이라 기록만)')))
  s.hold = null
  await turn('compare_quotes', topic, s)

  await turn('prepare_erp_records', { ...topic, vendors: [vendor], selected_vendor: vendor, awarded_qty: 1, reason: '검토한 단가와 납기 조건' }, s)
  assert.equal(record(s, 'final').status, 'skipped')
  assert.equal(record(s, 'award').status, 'waiting')
  await click(buyer, s, record(s, 'award'), 'approve', undefined, /처리할 수 없는 버튼/)
  s.hold = { reason: '승인 보류', at: store.now() }
  await click(buyer, s, record(s, 'first'), 'approve', undefined, /보류 중이라/)
  s.hold = null

  if (negotiated) {
    // VDF가 기록한 뒤 응답이 유실되고 첫 조회도 타임아웃인 상황을 재현한다.
    const original = globalThis.fetch
    let dropped = 0
    globalThis.fetch = async (input, init) => {
      const response = await original(input, init)
      if (String(input).includes('SupplierQuotationS4Request_In') && dropped === 0
        || String(input).includes('A_IntegrationDocument') && dropped === 1) {
        dropped++
        await response.body?.cancel()
        throw new Error('selfcheck response loss')
      }
      return response
    }
    try { await click(buyer, s, record(s, 'first'), 'approve') }
    finally { globalThis.fetch = original }
    assert.equal(dropped, 2)
    assert.equal(result(s).rows[0].status, 'pending')
    s.hold = { reason: '접수 조회만 허용', at: store.now() }
    await click(buyer, s, result(s), 'retry', undefined, /보류 중이라/)
    await click(buyer, s, result(s), 'recheck')
    s.hold = null
    assert.equal(result(s).rows[0].status, 'accepted')
    const [followup] = await turn('draft_followup_mail', { ...topic, vendor, kind: 'negotiation', subject: '단가 협의', body: '단가를 조정해 주세요.' }, s)
    await click(buyer, s, followup, 'approve', { version: 1 })
    await waitForQuote(vendor, 2)
    await click(buyer, s, record(s, 'award'), 'approve')
    assert.ok(s.work?.some((e) => e.kind === 'approval_invalidated'))
    assert.equal(result(s).rows.length, 1, '이전 견적판 승인으로 선정이 기록되면 안 됨')
    assert.equal(record(s, 'final').status, 'draft')
    await click(buyer, s, record(s, 'final'), 'approve')
  } else {
    await click(buyer, s, record(s, 'first'), 'approve')
  }
  await click(buyer, s, record(s, 'award'), 'approve')
  const confirmed = result(s)
  assert.ok(confirmed.allConfirmedAt, JSON.stringify(confirmed.rows))
  assert.equal(confirmed.rows.length, negotiated ? 3 : 2)
  assert.deepEqual(confirmed.rows.map((row) => row.revision), negotiated ? [1, 2, 2] : [1, 1])
  const refs = new Set(confirmed.rows.map((row) => row.externalRef))
  assert.equal(refs.size, confirmed.rows.length)
  for (const row of confirmed.rows) {
    assert.equal(row.status, 'accepted')
    assert.match(row.supplierQuotation ?? '', /^\d{10}$/)
    assert.equal(row.supplierQuotation, confirmed.rows[0].supplierQuotation)
    assert.equal((await vdf.receipt(buyer, row.externalRef))?.Status, 'accepted')
  }
  const head = await vdf.quote(buyer, confirmed.rows[0].supplierQuotation!)
  assert.equal(head.data.QTNLifecycleStatus, 'Awarded')
  await click(buyer, s, record(s, 'award'), 'approve', undefined, /이미 처리한 카드/)
  assert.equal(store.summary(s).stage?.completed?.at(-1), true)
  console.log(`${negotiated ? '협상 있음' : '협상 생략'} · 세션 ${s.id}`)
  for (const row of confirmed.rows) console.log(`${row.vendor} | ERP ${row.supplierQuotation} | 차수 ${row.revision} | ${row.status} | ${row.externalRef}`)
}

try {
  assert.equal(await vdf.ping(buyer), true)
  const recommendation = store.createSession(buyer.id)
  const [vendors] = await turn('recommend_vendors', topic, recommendation)
  assert.equal(vendors.type, 'vendors')
  const picked = vendors.rows.filter((row) => row.selected).map((row) => row.code)
  assert.deepEqual(picked, ['V14', 'V16'])
  await flow(picked[0], true)
  await flow(picked[1], false)

  const requester = USERS.find((u) => u.role === 'requester')!
  const rs = store.createSession(requester.id)
  const needBy = new Date(Date.now() + 5 * 86400000).toISOString().slice(0, 10)
  const [item] = await turn('propose_pr', { item_code: 'MAT-100110', qty: 20, need_by: needBy, equipment: 'TFE 증착기 A', reason: '정기 교체', note: '' }, rs, requester)
  await click(requester, rs, item, 'register')
  assert.match(rs.prKey ?? '', /^PR-\d+$/)
  assert.equal((await vdf.pr(requester, rs.prKey!)).lines[0].requested, 20)
  assert.ok(store.sessionsOf(buyer.id).some((s) => s.prKey === rs.prKey && s.recommendation))
  console.log(`PR 등록 ${rs.prKey}\nselfcheck ok\nVENFIT_STORE=${process.env.VENFIT_STORE}`)
} finally {
  server.close()
}
