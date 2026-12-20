import { randomUUID } from 'node:crypto'
import type { Card, CardAction, ErpRecordType, ReceiptRow, User } from '../shared/contract.ts'
import type { Ctx, Emit } from './agent.ts'
import { addMessage, findCard, firstQuote, newId, now, quotes, recordWork, replaceCard, save, sessionsOf, type Quote, type StoredSession } from './store.ts'
import { ErpError, itemNumber, prNumber, vdf, type AwardWrite, type ErpLine, type ErpReceipt, type QuoteWrite } from './vdf.ts'
import { refreshInbox } from './mail.ts'

type RecordCard = Extract<Card, { type: 'erp_record' }>
type ReceiptCard = Extract<Card, { type: 'erp_receipt' }>
type Scope = {
  id: string; pr: string; line: ErpLine; vendors: string[]; selected: string; reason: string; qty: number
  cards: Record<ErpRecordType, string>; documents: Document[]; receiptId: string; closed?: boolean
  selection?: string[]; moqException?: string
}
type Document = {
  type: ErpRecordType; quote: Quote; row: ReceiptRow
  write?: { body: QuoteWrite | AwardWrite; match?: string; revision: number; snapshotKey?: string }
  attempted?: boolean
  invalidated?: boolean
  receiptItems?: ErpReceipt['Items']
}
type Plan = Record<string, { snapshots: Quote[]; type: ErpRecordType }>
type Context = StoredSession['context'] & { erpScopes?: Scope[]; erpPlans?: Plan; rfqSelection?: Record<string, string[]> }
const scopes = (s: StoredSession) => ((s.context as Context).erpScopes ??= [])
const plans = (s: StoredSession) => ((s.context as Context).erpPlans ??= {})
const types: ErpRecordType[] = ['first', 'final', 'award']
const titles = { first: '최초 유효 견적', final: '최종 유효 견적', award: '업체 선정 결과' }
const approval: CardAction[] = [{ id: 'approve', label: '승인', kind: 'primary' }, { id: 'reject', label: '거절' }]
const refresh: CardAction[] = [{ id: 'refresh', label: '최신 견적판 검토', kind: 'primary' }]
const recovery: CardAction[] = [{ id: 'recheck', label: '접수 다시 조회' }, { id: 'retry', label: '같은 참조로 다시 기록' }]
const date = (value: string) => new Date(value).toLocaleDateString('sv-SE', { timeZone: 'Asia/Seoul' })
const money = (value: number) => `${value.toLocaleString('ko-KR')}원`
const decimal = (value: number) => Number(value.toFixed(3)).toString()
const sameVersion = (a: Quote | undefined, b: Quote) => a?.version === b.version && a.rfq === b.rfq && a.receivedAt === b.receivedAt && !changed(a, b)
const changed = (a: Quote, b: Quote) => a.unit !== b.unit || a.qty !== b.qty || a.leadDate !== b.leadDate
  || a.pay !== b.pay || a.moq !== b.moq || a.leadEstimated !== b.leadEstimated || a.supplierQuoteId !== b.supplierQuoteId
const current = (scope: Scope, vendor: string) =>
  quotes().find((q) => q.requestKey === scope.pr && q.lineNo === scope.line.line_no && q.vendor === vendor)
const snapshots = (scope: Scope, type: ErpRecordType) => (type === 'award' ? [scope.selected] : scope.vendors).flatMap((vendor) => {
  const q = current(scope, vendor)
  return q?.rfq ? [type === 'first' ? firstQuote(q) : q] : []
})
const signal = (scope: Scope) => ({ prKey: scope.pr, scopeId: scope.id, lineNo: scope.line.line_no })
const contextLabel = (scope: Scope) => `${scope.pr} · 품목행 ${scope.line.line_no} · ${scope.line.item_name}`
const selectionKey = (scope: Scope) => `${scope.pr}/${scope.line.line_no}`
const selectionChanged = (s: StoredSession, scope: Scope) =>
  JSON.stringify((s.context as Context).rfqSelection?.[selectionKey(scope)]) !== JSON.stringify(scope.selection)

export function setRfqSelection(s: StoredSession, pr: string, lineNo: number, selected: string[]) {
  const context = s.context as Context
  ;(context.rfqSelection ??= {})[`${pr}/${lineNo}`] = selected.slice().sort()
}
const previous = (scope: Scope, q: Quote) => scope.documents.slice().reverse().find((d) => d.type !== 'award' && d.quote.rfq === q.rfq && d.row.status === 'accepted')
const cardFor = (s: StoredSession, scope: Scope, type: ErpRecordType) => findCard(s, scope.cards[type])?.card as RecordCard | undefined

function makeCard(s: StoredSession, scope: Scope, type: ErpRecordType, ready = false, linked = false, reapplied = false): RecordCard {
  const id = newId('c')
  scope.cards[type] = id
  const qs = snapshots(scope, type)
  plans(s)[id] = { snapshots: qs, type }
  const skipped = type === 'final' && !linked && qs.every((q) => sameVersion(firstQuote(q), q))
  const status = linked ? 'recorded' : skipped ? 'skipped' : ready ? 'draft' : 'waiting'
  const moq = qs[0]?.moq
  return {
    id, type: 'erp_record', recordType: type, scopeId: scope.id, lineNo: scope.line.line_no,
    title: titles[type], meta: contextLabel(scope) + (reapplied ? ' · 재반영 승인(HOF-05)' : ''),
    status, actions: status === 'draft' ? approval : [],
    note: linked ? '기존 접수 연결' : skipped ? '최초와 같음 · 추가 기록 없음' : ready ? undefined : '이전 기록의 ERP 접수를 기다리고 있어요.',
    moqWarning: type === 'award' && scope.qty < moq ? `선정 수량이 최소 주문 수량 ${moq} ${scope.line.uom}보다 적어요. 담당자 예외 사유를 입력해 주세요.` : undefined,
    rows: skipped ? [] : qs.map((q) => ({ label: `${q.vendorName} · 견적 v${q.version}`,
      value: `${money(q.unit)} × ${q.qty} ${scope.line.uom} · ${q.leadDate} 납기${q.leadEstimated ? ' (추정)' : ''}`,
      note: `${q.pay} · 최소 주문 ${q.moq} ${scope.line.uom} · 출처 ${q.sourceId?.startsWith('vdf-mail-') ? `ERP 받은 메일 #${q.sourceId.slice(9)}` : '시연'}`,
    })).concat(type === 'award' ? [{ label: '선정 수량', value: `${scope.qty} ${scope.line.uom}`, note: scope.reason }] : []),
  }
}

function publish(s: StoredSession, cards: Card[], emit: Emit, text = '') {
  emit({ type: 'message', message: addMessage(s, { role: 'assistant', text, cards }) })
}

function update(s: StoredSession, card: Card, emit: Emit) {
  const hit = findCard(s, card.id)
  if (!hit) return
  replaceCard(s, hit.msg.id, card)
  emit({ type: 'card', messageId: hit.msg.id, card })
}

export async function prepareErpRecords(input: { request_key: string; line_no: number; vendors: string[]; selected_vendor: string; reason: string; awarded_qty?: number | null }, c: Ctx) {
  const pr = await vdf.pr(c.user, input.request_key)
  const line = pr.lines.find((l) => l.line_no === input.line_no)
  if (!line || pr.status.label !== '2차 승인(구매팀)') return { error: '2차 승인된 구매요청 품목행을 확인해 주세요.' }
  await refreshInbox(c.user, pr.request_key)
  const vendors = [...new Set(input.vendors)]
  const history = sessionsOf(c.user.id).flatMap((s) => scopes(s).filter((scope) => findCard(s, scope.cards.first)))
    .concat(scopes(c.s).filter((scope) => c.cards.some((card) => card.id === scope.cards.first)))
    .filter((s) => s.pr === pr.request_key && s.line.line_no === line.line_no)
  if (history.some((s) => !s.closed)) return { error: '이 품목행에는 진행 중인 ERP 기록 카드가 있어요.' }
  const scope: Scope = { id: randomUUID(), pr: pr.request_key, line, vendors, selected: input.selected_vendor, reason: input.reason.trim(),
    qty: input.awarded_qty ?? line.requested, cards: { first: '', final: '', award: '' }, documents: [], receiptId: '' }
  scope.selection = (c.s.context as Context).rfqSelection?.[selectionKey(scope)]
  const currentQuotes = snapshots(scope, 'final')
  const selected = current(scope, scope.selected)
  if (!vendors.length || !vendors.includes(scope.selected) || !scope.reason || currentQuotes.length !== vendors.length
    || scope.selection && vendors.some((vendor) => !scope.selection?.includes(vendor))
    || !selected || !Number.isFinite(scope.qty) || scope.qty <= 0 || scope.qty > Math.min(selected.qty, line.requested)
    || Number(decimal(scope.qty)) !== scope.qty) {
    return { error: 'ERP RFQ에 연결된 업체 견적, 담당자가 고른 업체·선정 수량·사유를 확인해 주세요.' }
  }
  const oldDocuments = history.flatMap((s) => s.documents).filter((doc) =>
    doc.type !== 'award' && doc.row.status === 'accepted' && currentQuotes.some((q) => q.rfq === doc.quote.rfq))
  scope.documents = [...new Map(oldDocuments.map((doc) => [doc.row.externalRef, doc])).values()]
  c.s.prKey = pr.request_key
  c.s.context.requestKey = pr.request_key
  c.s.context.lineNo = line.line_no
  scopes(c.s).push(scope)
  const first = makeCard(c.s, scope, 'first', true, currentQuotes.every((q) => !!previous(scope, q)))
  const final = makeCard(c.s, scope, 'final', first.status === 'recorded',
    scope.documents.some((doc) => doc.type === 'final') && finalOnErp(scope))
  const award = makeCard(c.s, scope, 'award', first.status === 'recorded' && ['recorded', 'skipped'].includes(final.status))
  c.cards.push(first, final, award)
  return '확인할 ERP 기록 승인 카드를 준비했어요.'
}

function matchesPlan(scope: Scope, plan: Plan[string]) {
  const latest = snapshots(scope, plan.type)
  return latest.length === plan.snapshots.length && latest.every((q, i) => sameVersion(q, plan.snapshots[i]))
}

function finalOnErp(scope: Scope) {
  return snapshots(scope, 'final').every((q) => {
    const prior = previous(scope, q)
    return prior && !changed(prior.quote, q)
  })
}

function finalIsCurrent(s: StoredSession, scope: Scope) {
  return matchesPlan(scope, plans(s)[scope.cards.final]) && finalOnErp(scope)
}

function isCurrent(s: StoredSession, scope: Scope, plan: Plan[string]) {
  if (selectionChanged(s, scope) || !matchesPlan(scope, plan)) return false
  if (plan.type !== 'award') return true
  return finalIsCurrent(s, scope)
}

function logInvalidated(s: StoredSession, scope: Scope, card: RecordCard) {
  if (!s.work?.some((event) => event.kind === 'approval_invalidated' && event.cardId === card.id)) {
    recordWork(s, { ...signal(scope), kind: 'approval_invalidated', label: `${card.title} 승인 무효 · 견적 변경`, cardId: card.id })
  }
}

export function markNewQuote(owner: string, quote: Quote) {
  for (const s of sessionsOf(owner)) {
    for (const scope of scopes(s).filter((scope) => scope.pr === quote.requestKey && scope.line.line_no === quote.lineNo && scope.vendors.includes(quote.vendor))) {
      for (const type of types) {
        const card = cardFor(s, scope, type)
        if (!card) continue
        const plan = plans(s)[card.id]
        const changed = !matchesPlan(scope, plan) || type === 'award' && !matchesPlan(scope, plans(s)[scope.cards.final])
        if (!changed) continue
        if (card.status === 'recorded') update(s, { ...card, note: '기록 뒤 새 판 도착' }, () => {})
        if (card.status === 'draft') update(s, {
          ...card, note: s.hold ? '새 판 도착 · 보류 해제 후 재검토해 주세요.' : '새 판 도착 · 최신 견적판을 검토해 주세요.',
          actions: refresh,
        }, () => {})
      }
    }
  }
}

function replaceStale(s: StoredSession, scope: Scope, card: RecordCard, emit: Emit) {
  const from = card.recordType === 'award' && !finalIsCurrent(s, scope) ? 'final' : card.recordType
  const reapplied = from === 'final' && (cardFor(s, scope, 'final')?.status === 'recorded' || scope.documents.some((d) => d.type === 'final' && d.row.status === 'accepted'))
  const affected = types.slice(types.indexOf(from))
  const complete = snapshots(scope, 'final').length === scope.vendors.length
  for (const type of affected) {
    const old = cardFor(s, scope, type)
    if (old?.status === 'recorded') update(s, { ...old, note: '기록 뒤 새 판 도착' }, emit)
    if (old?.status === 'draft' || old?.status === 'waiting') {
      update(s, { ...old, status: 'invalidated', actions: [], note: '승인 무효 · 최신 견적판을 다시 확인해 주세요.' }, emit)
      logInvalidated(s, scope, old)
    }
  }
  const selected = current(scope, scope.selected)
  if (selectionChanged(s, scope) || !complete || !selected || scope.qty > selected.qty || from === 'first' && scope.documents.some((d) => d.row.status === 'accepted')
    || (from !== 'first' && snapshots(scope, 'final').some((q) => !previous(scope, q)))) {
    scope.closed = true
    save()
    publish(s, [], emit, '견적 기록 범위 또는 선정 수량이 바뀌었어요. 내용을 다시 선택해 ERP 기록을 준비해 주세요.')
    return
  }
  const cards = affected.map((type) => makeCard(s, scope, type, type === from, false, type === 'final' && reapplied))
  if (cards[0]?.status === 'skipped' && cards[1]) Object.assign(cards[1], { status: 'draft', actions: approval, note: undefined })
  publish(s, cards, emit, '최신 견적판으로 다시 승인해 주세요.')
}

async function prepareWrite(user: User, scope: Scope, doc: Document, approvalId: string): Promise<NonNullable<Document['write']>> {
  const q = doc.quote
  const rfq = q.rfq!
  const pr = prNumber(scope.pr)
  const lineNo = itemNumber(q.lineNo)
  const isAward = doc.type === 'award'
  const prior = previous(scope, q)
  const external = { ExternalReference: doc.row.externalRef, ApprovalReference: approvalId }
  if (prior) {
    const no = prior.row.supplierQuotation!
    const [header, history] = await Promise.all([vdf.quote(user, no), vdf.quoteHistory(user, prior.row.externalRef)])
    if (header.data.QTNLifecycleStatus !== 'Submitted' || header.etag !== `"rev-${prior.row.revision}"`
      || !history.some((entry) => entry.SupplierQuotation === no && entry.Revision === prior.row.revision && entry.SnapshotKey === prior.row.snapshotKey)) {
      throw new ErpError(409, 'ERP 견적판이 바뀌었어요. 현재 견적을 확인하고 다시 승인해 주세요.', { error: { code: 'STALE_REVISION' } })
    }
    if (isAward) {
      const items = prior.write?.body.Items
      const item = items?.find((entry) => entry.PurchaseRequisition === pr && entry.PurchaseRequisitionItem === lineNo)
      if (!item || !('RequestForQuotationItem' in item)) throw new Error('선정에 필요한 접수 품목을 확인하지 못했어요.')
      return { revision: prior.row.revision!, match: header.etag, snapshotKey: prior.row.snapshotKey, body: {
        ...external, SupplierQuotation: no, Revision: prior.row.revision!, Note: scope.reason,
        Items: [{ PurchaseRequisition: pr, PurchaseRequisitionItem: lineNo,
          SupplierQuotationItem: item.RequestForQuotationItem, AwardedQuantity: decimal(scope.qty) }],
      } }
    }
  }
  const [head, items] = await Promise.all([vdf.rfq(user, rfq), vdf.rfqItems(user, rfq, pr)])
  const requested = items.find((item) => item.PurchaseRequisitionItem === lineNo)
  if (head.data.RFQLifecycleStatus !== 'Published' || !requested) throw new ErpError(422, '발행된 RFQ의 품목을 확인하지 못했어요.')
  const submission = date(q.receivedAt)
  return { revision: (prior?.row.revision ?? 0) + 1, match: prior ? `"rev-${prior.row.revision}"` : undefined, body: {
    ...external, RequestForQuotation: rfq, Supplier: q.vendor,
    SupplierQuotationExternalID: `Q${rfq.slice(-9)}`,
    ...(prior ? { SupplierQuotation: prior.row.supplierQuotation } : {}),
    Currency: 'KRW', QuotationSubmissionDate: submission, SourceReference: q.sourceId,
    Items: [{
      ExternalItemID: lineNo, RequestForQuotationItem: requested.RequestForQuotationItem,
      PurchaseRequisition: pr, PurchaseRequisitionItem: lineNo, OrderQuantityUnit: scope.line.uom,
      ScheduleLineDeliveryDate: q.leadDate, ScheduleLineOrderQuantity: decimal(q.qty),
      PriceBasisQuantity: '1', NetPriceAmount: String(q.unit), QuotedTotalAmount: String(Math.round(q.unit * q.qty)),
    }],
  } }
}

function applyReceipt(doc: Document, receipt: ErpReceipt) {
  const write = doc.write!
  const body = write.body
  const award = 'Revision' in body
  if (receipt.ExternalReference !== body.ExternalReference || receipt.Operation !== (award ? 'AWARD' : 'QUOTE')) return false
  if (receipt.Status === 'accepted') {
    const item = receipt.Items[0]
    if (receipt.SupplierQuotation !== (award ? body.SupplierQuotation : body.SupplierQuotation ?? body.RequestForQuotation)
      || receipt.Revision !== write.revision || !receipt.SnapshotKey || (award && receipt.SnapshotKey !== write.snapshotKey)
      || receipt.Items.length !== 1 || !Object.entries(body.Items[0]).every(([k, value]) => Reflect.get(item, k) === value)) {
      doc.row.note = '접수 품목·견적판을 승인본과 대조하지 못했어요.'
      return false
    }
  }
  Object.assign(doc.row, { status: receipt.Status, supplierQuotation: receipt.SupplierQuotation ?? undefined,
    revision: receipt.Revision ?? undefined, snapshotKey: receipt.SnapshotKey ?? undefined, receivedAt: receipt.ReceivedAt,
    note: receipt.LogMessage.map((log) => log.LogMessageText).join(' · ') })
  return true
}

async function verify(user: User, doc: Document) {
  if (!doc.write) return false
  try {
    const result = await vdf.receipt(user, doc.row.externalRef)
    return result ? applyReceipt(doc, result) : false
  } catch (e) {
    if (!(e instanceof ErpError)) throw e
    doc.row.note = e.status === 404 ? 'ERP 조회에서 접수를 아직 찾지 못했어요.' : e.message
    return false
  }
}

async function send(user: User, doc: Document) {
  const write = doc.write!
  doc.attempted = true
  save()
  let receipt: ErpReceipt | undefined
  let failure: ErpError | undefined
  try {
    receipt = 'Revision' in write.body
      ? await vdf.recordAward(user, write.body, write.match!)
      : await vdf.recordQuote(user, write.body, write.match)
  } catch (e) {
    if (!(e instanceof ErpError)) throw e
    failure = e
    receipt = e.body?.error?.details?.receipt
  }
  // 참조 충돌 응답은 같은 키의 기존 문서가 현재 승인본이라는 증거가 아니다.
  if (failure && failure.status >= 400 && failure.status < 500 && !receipt && failure.status !== 404) {
    doc.row.status = 'failed'
    doc.row.note = failure.message
    doc.invalidated = failure.body?.error?.code === 'STALE_REVISION'
  } else if (!await verify(user, doc) && receipt) {
    applyReceipt(doc, receipt)
  }
  save()
}

function receiptCard(s: StoredSession, scope: Scope, emit: Emit) {
  const rows = scope.documents.map((d) => ({ ...d.row }))
  const pending = rows.some((r) => r.status === 'pending')
  const confirmed = rows.length > 0 && rows.every((r) => r.status === 'accepted')
    && cardFor(s, scope, 'award')?.status === 'recorded'
  const existing = findCard(s, scope.receiptId)?.card as ReceiptCard | undefined
  const card: ReceiptCard = { id: existing?.id ?? newId('c'), type: 'erp_receipt', title: 'ERP 기록 접수 확인', meta: contextLabel(scope),
    rows, actions: pending ? recovery : [], allConfirmedAt: confirmed ? existing?.allConfirmedAt ?? now() : undefined }
  scope.receiptId = card.id
  if (existing) update(s, card, emit)
  else publish(s, [card], emit)
  return card
}

function settle(s: StoredSession, scope: Scope, type: ErpRecordType, emit: Emit) {
  const card = cardFor(s, scope, type)!
  const docs = scope.documents.filter((d) => d.type === type)
  const failed = docs.some((d) => d.row.status === 'failed' || d.row.status === 'rejected')
  const pending = docs.some((d) => d.row.status === 'pending')
  const invalidated = docs.some((d) => d.invalidated)
  const status = invalidated ? 'invalidated' : pending || failed ? 'partial' : 'recorded'
  update(s, { ...card, status, actions: [], note: invalidated ? '승인 무효 · 견적판을 다시 확인해 주세요.'
    : pending ? '문서별 접수를 다시 확인해 주세요.' : failed ? '오류를 확인한 뒤 정정본을 다시 준비해 주세요.' : undefined }, emit)
  if (invalidated && !s.work?.some((e) => e.kind === 'approval_invalidated' && e.cardId === card.id)) {
    recordWork(s, { ...signal(scope), kind: 'approval_invalidated', label: `${card.title} 승인 무효 · 견적 변경`, cardId: card.id })
  }
  if (!pending && (failed || invalidated)) scope.closed = true
  if (status === 'recorded') {
    const next = types.slice(types.indexOf(type) + 1).map((entry) => cardFor(s, scope, entry)).find((entry) => entry?.status !== 'skipped')
    if (next) update(s, { ...next, status: 'draft', actions: approval, note: undefined }, emit)
    else scope.closed = true
  }
  const result = receiptCard(s, scope, emit)
  for (const { row } of docs) {
    if (row.status === 'pending' || s.work?.some((e) => e.sourceId === row.externalRef)) continue
    const kind = row.status === 'accepted' ? 'erp_recorded' : row.status === 'rejected' ? 'erp_rejected' : 'erp_failed'
    recordWork(s, { ...signal(scope), kind, label: `${row.vendor} · ${row.supplierQuotation ?? row.note}`, cardId: result.id, sourceId: row.externalRef })
  }
  if (result.allConfirmedAt && !s.work?.some((e) => e.kind === 'erp_confirmed' && e.scopeId === scope.id)) {
    recordWork(s, { ...signal(scope), kind: 'erp_confirmed', label: `품목행 ${scope.line.line_no} ERP 접수 완료`, cardId: result.id })
  }
  save()
}

export async function actErpRecord(user: User, s: StoredSession, card: RecordCard | ReceiptCard, action: string, emit: Emit) {
  if (user.role !== 'buyer') throw new Error('구매 담당자만 ERP 기록을 처리할 수 있어요.')
  if (s.hold && action !== 'recheck') throw new Error('보류 중이라 ERP에 기록할 수 없어요.')
  const scope = scopes(s).find((item) => card.type === 'erp_record' ? item.id === card.scopeId : item.receiptId === card.id)
  if (!scope || scope.closed) throw new Error('지금 처리할 수 있는 ERP 기록 범위가 아니에요.')
  if (card.type === 'erp_receipt') {
    const pending = scope.documents.filter((d) => d.row.status === 'pending')
    const type = pending[0]?.type
    if (!type) return
    for (const doc of pending) await verify(user, doc)
    if (action === 'retry' && pending.some((doc) => doc.row.status === 'pending')) {
      await refreshInbox(user, scope.pr)
      const approved = plans(s)[scope.cards[type]]
      if (!isCurrent(s, scope, approved)) {
        // 이미 실행했을 수 있는 문서는 조회로만 대사한다.
        for (const doc of pending.filter((entry) => entry.row.status === 'pending')) {
          doc.invalidated = true
          if (doc.attempted) doc.row.note = '견적 변경으로 재실행이 중지됐어요. 이전 접수를 조회해 주세요.'
          else {
            doc.row.status = 'failed'
            doc.row.note = '견적 변경으로 승인 무효 · 재승인 필요'
          }
        }
        if (!s.work?.some((e) => e.kind === 'approval_invalidated' && e.cardId === scope.cards[type])) {
          recordWork(s, { ...signal(scope), kind: 'approval_invalidated', label: `${titles[type]} 재실행 승인 무효`, cardId: scope.cards[type] })
        }
      } else {
        for (const doc of pending.filter((entry) => entry.row.status === 'pending')) {
          try {
            doc.write ??= await prepareWrite(user, scope, doc, scope.cards[type])
            if (!isCurrent(s, scope, approved)) break
            await send(user, doc)
          } catch (e) {
            if (!(e instanceof ErpError)) throw e
            doc.row.note = e.message
            if (e.body?.error?.code === 'STALE_REVISION') {
              doc.invalidated = true
              doc.row.status = 'failed'
              break
            }
          }
        }
      }
    }
    settle(s, scope, type, emit)
    return
  }
  if (card.status !== 'draft' || scope.cards[card.recordType] !== card.id) throw new Error('최신 승인 카드를 확인해 주세요.')
  const type = card.recordType
  if (action === 'reject') {
    scope.closed = true
    update(s, { ...card, status: 'rejected', actions: [], note: '거절함' }, emit)
    for (const nextType of types.slice(types.indexOf(type) + 1)) {
      const next = cardFor(s, scope, nextType)
      if (next) update(s, { ...next, status: 'invalidated', actions: [], note: '앞 단계의 승인이 거절됐어요.' }, emit)
    }
    return
  }
  await refreshInbox(user, scope.pr)
  const plan = plans(s)[card.id]
  if (!isCurrent(s, scope, plan)) return replaceStale(s, scope, card, emit)
  const pr = await vdf.pr(user, scope.pr)
  if (pr.status.code !== '30') throw new Error('구매요청의 ERP 승인 상태를 다시 확인해 주세요.')
  const documents = plan.snapshots.filter((q) => {
    const prior = previous(scope, q)
    return type === 'award' || (type === 'first' ? !prior : !!prior && changed(prior.quote, q))
  }).map((q): Document => ({ type, quote: q, row: { vendor: `${titles[type]} · ${q.vendorName}`, externalRef: `vf-${randomUUID()}`, status: 'pending' } }))
  for (const doc of documents) {
    try {
      doc.write = await prepareWrite(user, scope, doc, card.id)
    } catch (e) {
      if (!(e instanceof ErpError)) throw e
      doc.row.status = e.status > 0 && e.status < 500 ? 'failed' : 'pending'
      doc.row.note = e.message
      doc.invalidated = e.body?.error?.code === 'STALE_REVISION'
    }
  }
  // I/O 동안 들어온 새 회신까지 대조한 다음 승인본을 동결한다.
  if (!isCurrent(s, scope, plan)) return replaceStale(s, scope, card, emit)
  if (documents.some((d) => d.invalidated)) {
    scope.documents.push(...documents.filter((d) => d.invalidated))
    settle(s, scope, type, emit)
    return
  }
  scope.documents.push(...documents)
  update(s, { ...card, status: 'approved', actions: [],
    done: { action, label: '승인함', by: user.name, at: new Date().toTimeString().slice(0, 5) } }, emit)
  recordWork(s, { ...signal(scope), kind: 'approved', label: `${card.title} 승인 · ${user.name}`, cardId: card.id })
  receiptCard(s, scope, emit)
  for (const doc of documents.filter((entry) => entry.write)) {
    if (!isCurrent(s, scope, plan) || documents.some((d) => d.invalidated)) {
      doc.row.status = 'failed'
      doc.row.note = '견적 변경으로 승인 무효'
      doc.invalidated = true
      continue
    }
    await send(user, doc)
  }
  settle(s, scope, type, emit)
}
