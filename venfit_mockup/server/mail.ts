import { markNewQuote } from './erp-records.ts'
import type { Card, User } from '../shared/contract.ts'
import { addMessage, addQuote, findSession, now, outbox, quotes, recordWork, save, setNotice, type Outbox, type Quote, type StoredSession } from './store.ts'
import { ErpError, itemNumber, prNumber, vdf, type ErpMail, type InboxMail } from './vdf.ts'

type MailCard = Extract<Card, { type: 'mail' }>
type MailTarget = {
  vendor: string; requestKey: string; lineNo: number; contactCode?: string; due?: string;
  rfq?: string; mail?: { version: number; document: ErpMail }
}
export const demoReplies = process.env.VENFIT_DEMO_REPLIES === '1'

export async function sendMail(user: User, s: StoredSession, card: MailCard, target: MailTarget) {
  const ref = `vf-mail-${s.id}-${card.id}-v${card.version}`
  // 연장 메일은 ERP 계약의 재문의 유형으로 기록한다.
  const kind = card.kind === 'extension' ? 'INQUIRY' : card.kind.toUpperCase()
  let document = target.mail?.version === card.version ? target.mail.document : undefined
  if (!document) {
    document = await vdf.createMail(user, {
      external_ref: ref, kind, recipient: card.to, subject: card.subject, body: card.body, attachments: [],
      ...(kind === 'RFQ' ? { purchase_requisition: prNumber(target.requestKey), items: [itemNumber(target.lineNo)],
        supplier: target.vendor, contact_code: target.contactCode, currency: 'KRW', submission_deadline: target.due }
        : { request_for_quotation: target.rfq }),
    })
    target.mail = { version: card.version, document }
    save()
  }
  const approval = { approval_key: ref, revision: document.revision }
  try {
    await vdf.approveMail(user, document.id, approval)
    document = await vdf.dispatchMail(user, document.id, approval)
  } catch (e) {
    if (!(e instanceof ErpError) || (e.status > 0 && e.status < 500)) throw e
    document = await vdf.mail(user, document.id)
    // RFQ 발행은 dispatch가 확인한다. 메일 조회만으로 발행을 간주하지 않는다.
    if (document.delivery_status === 'accepted') {
      const rfq = document.request_for_quotation
      if (rfq && (await vdf.rfq(user, rfq)).data.RFQLifecycleStatus !== 'Published') {
        return { ...document, delivery_status: 'pending' as const }
      }
    }
  }
  target.mail = { version: card.version, document }
  save()
  return document
}

export function recordReply(s: StoredSession, o: Outbox, sourceId: string, sourceLabel: string, quote?: Quote, mail?: InboxMail) {
  if (quote) {
    addQuote(quote)
    markNewQuote(s.owner, quote)
  }
  o.replyAt = mail?.received_at ?? now()
  const replied = new Set(outbox().filter((x) => x.sessionId === s.id && x.replyAt).map((x) => x.vendor)).size
  setNotice(s, 'reply', `회신 ${replied}`)
  const found = quote ? ` · 단가 ${quote.unit.toLocaleString('ko-KR')}원 · 납기 ${quote.leadDate}` : ' · 견적 조건 확인 필요'
  const held = s.hold ? ' (보류 중이라 기록만)' : ''
  const message = addMessage(s, {
    role: s.hold ? 'event' : 'assistant', text: `${o.vendorName} ${sourceLabel} 도착${held}${s.hold ? '' : found}`,
    cards: mail ? [{ id: `inbox-${mail.id}`, type: 'kv', title: mail.subject, meta: `VDF 받은 메일 · RFQ ${o.rfq}`,
      rows: [{ label: '보낸 사람', value: mail.sender }, { label: '본문', value: mail.body },
        ...(mail.attachments.length ? [{ label: '첨부', value: mail.attachments.map((file) => file.filename).join(', ') }] : [])],
    }] : [],
    chips: s.hold ? [] : [`${o.requestKey} 견적 비교해 줘`, '회신 현황 알려 줘'],
  })
  recordWork(s, { kind: 'replied', label: `${o.vendorName} ${sourceLabel}${held}`, messageId: message.id,
    sourceId, cardId: o.cardId, prKey: o.requestKey, lineNo: o.lineNo, at: message.at })
}

// 정형 본문의 조건만 자동 반영한다. 자유 형식·첨부 회신은 원문을 열어 확인한다.
function quoteFromMail(mail: InboxMail, o: Outbox): Quote | undefined {
  const field = (key: string) => {
    const values = mail.body.split(/\r?\n/).filter((line) => line.startsWith(key + ':'))
    return values.length === 1 ? values[0].slice(key.length + 1).trim() : undefined
  }
  const amount = (key: string) => {
    const value = field(key)
    return value && /^[0-9]{1,9}(\.[0-9]{1,3})?$/.test(value) ? Number(value) : NaN
  }
  const unit = amount('단가'), qty = amount('수량'), moq = amount('최소 주문 수량')
  const leadDate = field('납기'), pay = field('결제 조건')
  if (!Number.isSafeInteger(unit) || !(qty > 0) || !(moq > 0) || !pay || !leadDate
    || !/^\d{4}-\d{2}-\d{2}$/.test(leadDate) || !Number.isFinite(Date.parse(leadDate))
    || new Date(leadDate).toISOString().slice(0, 10) !== leadDate) return
  const supplierQuoteId = field('공급사 견적번호') || field('견적번호')
  if (supplierQuoteId && [...supplierQuoteId].length > 10) return
  const prev = quotes().find((q) => q.requestKey === o.requestKey && q.lineNo === o.lineNo && q.vendor === o.vendor)
  return { vendor: o.vendor, vendorName: o.vendorName, requestKey: o.requestKey, lineNo: o.lineNo, rfq: o.rfq,
    qty, unit, leadDate, pay, moq, supplierQuoteId, leadEstimated: false, receivedAt: mail.received_at, sourceId: `vdf-mail-${mail.id}`,
    version: (prev?.version ?? 0) + 1, source: { title: mail.subject, lines: mail.body.split(/\r?\n/) } }
}

export async function refreshInbox(user: User, requestKey?: string) {
  const sent = outbox().filter((o) => o.rfq && findSession(o.sessionId)?.owner === user.id && (!requestKey || o.requestKey === requestKey))
  if (!sent.length) return
  const known = new Map(sent.map((o) => [o.rfq, o]))
  const latestRfq = new Map(sent.filter((o) => o.kind === 'rfq').map((o) => [`${o.requestKey}/${o.lineNo}/${o.vendor}`, o.rfq]))
  const inbox = await vdf.inbox(user)
  for (const entry of inbox.slice().reverse()) {
    const o = known.get(entry.request_for_quotation ?? undefined)
    if (!o || entry.link_state !== 'linked' || entry.supplier !== o.vendor) continue
    const s = findSession(o.sessionId)
    const sourceId = `vdf-mail-${entry.id}`
    if (!s || s.work?.some((e) => e.sourceId === sourceId)) continue
    const mail = await vdf.inboxMail(user, entry.id)
    if (mail.link_state !== 'linked' || mail.request_for_quotation !== o.rfq || mail.supplier !== o.vendor
      || s.work?.some((e) => e.sourceId === sourceId)) continue
    const target = sent.find((x) => x.messageId === mail.in_reply_to) ?? o
    const quote = latestRfq.get(`${target.requestKey}/${target.lineNo}/${target.vendor}`) === target.rfq ? quoteFromMail(mail, target) : undefined
    recordReply(s, target, sourceId, 'ERP 받은 메일', quote, mail)
  }
}
