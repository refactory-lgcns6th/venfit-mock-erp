// 카드 버튼에서 승인된 쓰기를 실행한다.
import type { Card, User } from '../shared/contract.ts'
import { mmdd, runTurn, tools, won, type Emit } from './agent.ts'
import { addMessage, addOutbox, findCard, findSession, newId, now, outbox, quotes, replaceCard, recordWork, type Outbox, type StoredSession } from './store.ts'
import { ErpError, prKey, vdf } from './vdf.ts'
import { actErpRecord, setRfqSelection } from './erp-records.ts'
import { demoReplies, recordReply, sendMail } from './mail.ts'
import { BUYER } from './accounts.ts'
import { queueRecommendation } from './recommendations.ts'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const vendorDb = JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'data', 'vendor-db.json'), 'utf8'))
const REPLY_MS = Number(process.env.VENFIT_REPLY_MS ?? 20000) // 업체 회신이 오기까지 걸리는 시간(시연용)
const hhmm = () => new Date().toTimeString().slice(0, 5)
const pending = (s: StoredSession) => ((s.context as any).pending ??= {}) as Record<string, any>
type Done = { action: string; label: string; by: string; at: string }

export async function act(user: User, s: StoredSession, cardId: string, action: string, payload: any, emit: Emit) {
  const hit = findCard(s, cardId)
  if (!hit) throw new Error('카드를 찾지 못했어요.')
  const { msg, card } = hit
  if (card.type === 'mail' && (action === 'approve' || action === 'retry_mail')) {
    if (user.role !== 'buyer') throw new Error('구매 담당자만 승인할 수 있어요.')
    if (s.hold) throw new Error('보류 중이라 보낼 수 없어요.')
  }
  const changingSelection = card.type === 'vendors' && !!card.done && action === 'rfq'
  const editingSent = card.type === 'mail' && card.status === 'sent' && action === 'edit'
  if ('done' in card && card.done && !changingSelection && !editingSent && action !== 'retry_mail') throw new Error('이미 처리한 카드예요.')
  if (!('actions' in card) || !card.actions.some((button) => button.id === action)) throw new Error('처리할 수 없는 버튼이에요.')
  if (card.type === 'erp_record' || card.type === 'erp_receipt') return actErpRecord(user, s, card, action, emit)
  const label = ({ register: '등록함', edit: '고치기', cancel: '취소함', rfq: '업체 선택함', approve: '승인함', reject: '거절함', stop: '종료함', continue: '계속 진행함' } as Record<string, string>)[action] ?? action
  const done: Done = { action, label, by: user.name, at: hhmm() }
  const update = (c: Card) => { replaceCard(s, msg.id, c); emit({ type: 'card', messageId: msg.id, card: c }) }
  const event = (text: string) => emit({ type: 'message', message: addMessage(s, { role: 'event', text, cards: [] }) })
  const p = pending(s)[cardId]

  if (card.type === 'erp_item') {
    if (action === 'register') {
      try {
        const pr = await vdf.createPr(user, p)
        update({ ...card, done })
        s.context.requestKey = pr.request_key
        s.prKey = pr.request_key
        s.title = `${pr.request_key} ${pr.lines[0]?.item_name ?? ''}`.trim()
        recordWork(s, { kind: 'registered', label: `${pr.request_key} ERP 등록`, cardId })
        queueRecommendation(pr.request_key, pr.title)
        event(`${user.name} 님이 '등록'을 눌렀어요.`)
        return runTurn(user, s, `[화면 조작] 사용자가 등록을 눌러 ERP에 ${pr.request_key}(품목행 ${pr.lines.map((l) => l.line_no).join(', ')}, 상태 ${pr.status.label})로 등록됐어요. 구매 담당 박민수 님께는 브리핑으로 알려져요. 접수 결과를 짧게 알리고 다음 할 일을 제안해 주세요.`, emit)
      } catch (e) {
        const number = e instanceof ErpError && e.status === 409 ? e.body?.error?.details?.PurchaseRequisition : undefined
        if (number) {
          const dup = prKey(number)
          s.prKey = dup
          s.context.requestKey = dup
          update({ ...card, done })
          if (!s.work?.some((entry) => entry.kind === 'registered' && entry.prKey === dup)) {
            recordWork(s, { kind: 'registered', label: `${dup} ERP 등록`, cardId })
          }
          queueRecommendation(dup)
          return runTurn(user, s, `[화면 조작] 같은 요청이 이미 ${dup}로 등록돼 있어요. 그 번호로 이어서 안내해 주세요.`, emit)
        }
        throw e
      }
    }
    update({ ...card, done })
    return runTurn(user, s, action === 'edit' ? '[화면 조작] 사용자가 고치기를 눌렀어요. 무엇을 고칠지 물어봐 주세요.' : '[화면 조작] 사용자가 취소를 눌렀어요. ERP에는 아무것도 올라가지 않았어요.', emit)
  }

  if (card.type === 'vendors') {
    if (user.role !== 'buyer') throw new Error('구매 담당자만 업체를 선택할 수 있어요.')
    const requested = Array.isArray(payload?.selected) ? payload.selected : card.rows.filter((r) => r.selected).map((r) => r.code)
    const selected = card.rows.filter((r) => r.selectable && requested.includes(r.code)).map((r) => r.code)
    if (!selected.length && !changingSelection) throw new Error('업체를 하나 이상 골라 주세요.')
    const previous = card.rows.filter((row) => row.selected).map((row) => row.code)
    const newCodes = changingSelection ? selected.filter((code) => !previous.includes(code)) : selected
    const drafts: Card[] = []
    if (newCodes.length) {
      const due = new Date(Date.now() + 3 * 86400000).toISOString()
      await tools.draft_rfq_mails.run({ request_key: p.request_key, line_no: p.line_no, vendors: newCodes, due }, { user, s, cards: drafts, emit })
      if (drafts.length !== newCodes.length) throw new Error('일부 업체의 수신 정보를 확인하지 못했어요.')
    }
    if (changingSelection) {
      const removed = previous.filter((code) => !selected.includes(code))
      for (const message of s.messages) {
        for (const mail of message.cards) {
          const target = pending(s)[mail.id]
          if (mail.type !== 'mail' || target?.requestKey !== p?.request_key || target?.lineNo !== p?.line_no || !removed.includes(target?.vendor)) continue
          if (mail.status === 'rejected' || mail.status === 'cancelled') continue
          const approved = mail.status === 'sent' || mail.status === 'approved'
          const next = { ...mail, status: approved ? mail.status : 'cancelled' as const, actions: [],
            previousApproval: approved ? { version: mail.version } : mail.previousApproval,
            done: approved ? mail.done ?? done : { ...done, label: '취소됨' } }
          replaceCard(s, message.id, next)
          emit({ type: 'card', messageId: message.id, card: next })
          recordWork(s, { kind: approved ? 'approval_invalidated' : 'draft_cancelled', label: `${mail.vendor} v${mail.version} ${approved ? '승인 무효' : '초안 취소'}`, cardId: mail.id })
        }
      }
    }
    update({ ...card, rows: card.rows.map((r) => ({ ...r, selected: selected.includes(r.code) })), done })
    // 모델을 거치지 않고 처리했으니 다음 턴이 어느 품목행 얘기인지 알게 주제와 메모를 남김
    s.context.requestKey = p.request_key
    s.context.lineNo = p.line_no
    setRfqSelection(s, p.request_key, p.line_no, selected)
    const names = card.rows.filter((r) => selected.includes(r.code)).map((r) => r.name).join(', ')
    ;((s.context as any).notes ??= []).push(`[화면 조작] 사용자가 ${p.request_key} 품목행 ${p.line_no}에서 ${names || '업체 없음'}을 골랐어요.${drafts.length ? ` 견적요청 메일 초안 ${drafts.length}건을 만들었어요.` : ''}`)
    if (drafts.length) emit({ type: 'message', message: addMessage(s, {
      role: 'assistant', text: '견적요청 메일 초안을 준비했어요. 수신자와 내용을 확인해 주세요.', mascot: 'awaiting-approval', cards: drafts,
    }) })
    return
  }

  if (card.type === 'mail') {
    if (card.status === 'cancelled') throw new Error('취소된 초안이에요.')
    if ((action === 'approve' || action === 'retry_mail') && payload?.version !== card.version) throw new Error('초안이 바뀌었어요. 최신 버전을 다시 확인해 주세요.')
    if (action === 'edit') {
      if (payload?.version !== card.version) throw new Error('초안이 바뀌었어요. 최신 버전을 다시 확인해 주세요.')
      const next = { ...card, to: payload.to ?? card.to, subject: payload.subject ?? card.subject, body: payload.body ?? card.body, version: card.version + 1 }
      const previousApproval = editingSent ? { version: card.version, nextVersion: next.version }
        : card.previousApproval && { ...card.previousApproval, nextVersion: next.version }
      update({ ...next, title: card.title.replace(/v\d+$/, `v${next.version}`), status: 'draft', done: undefined, previousApproval,
        deliveryNote: undefined, actions: [{ id: 'approve', label: '승인', kind: 'primary' }, { id: 'edit', label: '수정' }, { id: 'reject', label: '거절' }] })
      if (editingSent) recordWork(s, { kind: 'approval_invalidated', label: `${card.vendor} v${card.version} 승인 무효 · v${next.version} 재승인 필요`, cardId })
      event(`${user.name} 님이 ${card.vendor} 초안을 고쳐 v${next.version}로 저장했어요. 다시 승인해야 보내져요.`)
      return
    }
    if (action === 'reject') { update({ ...card, status: 'rejected', done }); event(`${card.vendor} 메일은 보내지 않아요.`) }
    if (action === 'approve' || action === 'retry_mail') {
      if (action === 'approve') {
        update({ ...card, status: 'approved', done, actions: [{ id: 'retry_mail', label: '발송 다시 확인' }] })
        recordWork(s, { kind: 'approved', label: `${card.vendor} v${card.version} 승인 · ${user.name}`, cardId, prKey: p.requestKey })
      }
      let document
      try {
        document = await sendMail(user, s, card, p)
      } catch (e) {
        if (!(e instanceof ErpError)) throw e
        const correction = e.status === 400 || e.status === 422
        update({ ...card, status: correction ? 'draft' : 'approved', done: correction ? undefined : card.done ?? done,
          actions: correction ? [{ id: 'approve', label: '승인', kind: 'primary' }, { id: 'edit', label: '수정' }, { id: 'reject', label: '거절' }]
            : [{ id: 'retry_mail', label: '발송 다시 확인' }], deliveryNote: e.message })
        return
      }
      if (document.delivery_status !== 'accepted' || !document.request_for_quotation) {
        update({ ...card, status: 'approved', done: card.done ?? done, actions: [{ id: 'retry_mail', label: '발송 다시 확인' }],
          deliveryNote: document.delivery_status === 'failed' ? `ERP 발송 실패 · ${document.last_error ?? '발송을 다시 확인해 주세요.'}` : 'ERP 발송 확인 대기' })
        return
      }
      const existing = outbox().find((entry) => entry.cardId === cardId && entry.version === card.version)
      const o: Outbox = existing ?? { id: newId('o'), sessionId: s.id, cardId, vendor: p.vendor, vendorName: card.vendor, kind: card.kind, to: card.to, subject: card.subject, body: card.body, version: card.version, requestKey: p.requestKey, lineNo: p.lineNo, sentAt: now(),
        rfq: document.request_for_quotation, messageId: document.message_id ?? undefined }
      if (!existing) addOutbox(o)
      if (!s.work?.some((e) => e.kind === 'sent' && e.sourceId === o.id)) {
        recordWork(s, { kind: 'sent', label: `${card.vendor} ERP 메일 발송`, cardId, prKey: p.requestKey, sourceId: o.id, at: o.sentAt })
      }
      update({ ...card, status: 'sent', done: card.done ?? done, actions: [{ id: 'edit', label: '수정' }], deliveryNote: `VDF ERP 발송 확인 · RFQ ${document.request_for_quotation}` })
      if (!o.replyAt) scheduleReply(o)
      event(`${card.vendor}에 ${({ rfq: '견적요청', reminder: '독촉', inquiry: '재문의', negotiation: '협상', extension: '기한 연장' } as Record<string, string>)[card.kind] ?? ''} 메일을 보냈어요 · ${hhmm()}`)
    }
    const openMails = s.messages.find((m) => m.id === msg.id)!.cards.filter((c) => c.type === 'mail' && !c.done)
    if (!openMails.length) event('메일 처리를 마쳤어요. ERP 받은 메일에서 회신을 확인할 수 있어요.')
    return
  }

  if (card.type === 'human_check') {
    update({ ...card, done })
    return runTurn(user, s, action === 'stop' ? '[화면 조작] 사용자가 여기서 종료를 골랐어요. 지금까지 찾은 것으로 마무리해 주세요.' : '[화면 조작] 사용자가 계속 진행을 골랐어요. 이어서 진행해 주세요.', emit)
  }
  throw new Error('처리할 수 없는 버튼이에요.')
}

// ---------- 업체 회신 시뮬레이션 ----------
// 시연 모드에서만 단가표를 이용해 견적 데이터를 주입한다.

function scheduleReply(o: ReturnType<typeof outbox>[number]) {
  if (!demoReplies || !o.rfq || !['rfq', 'negotiation', 'reminder'].includes(o.kind)) return
  setTimeout(() => reply(o).catch((e) => console.error('[reply]', e)), REPLY_MS)
}

async function reply(o: ReturnType<typeof outbox>[number]) {
  const s = findSession(o.sessionId)
  if (!s || o.replyAt) return
  const prev = quotes().find((q) => q.vendor === o.vendor && q.requestKey === o.requestKey && q.lineNo === o.lineNo)
  if (o.kind === 'reminder' && prev) return
  const pr = await vdf.pr(BUYER, o.requestKey)
  const line = pr.lines.find((l) => l.line_no === o.lineNo)!
  const price = line.item_code ? (await vdf.prices(BUYER, line.item_code)).find((p) => p.supplier === o.vendor) : undefined
  const cand = vendorDb.candidates.find((c: any) => c.name === o.vendor)
  if (!price && !cand?.quote) return // 회신하지 않는 업체
  const base = price?.unit_minor ?? Math.round((await vdf.prices(BUYER, line.item_code ?? '')).reduce((a, p) => Math.min(a, p.unit_minor), Infinity) * cand.quote.unitRate / 100) * 100
  const unit = o.kind === 'negotiation' && prev ? Math.round(prev.unit * 0.98 / 100) * 100 : base
  const days = price?.lead_days ?? cand.quote.leadDays
  const lead = new Date(); lead.setDate(lead.getDate() + days + 1)
  const terms = vendorDb.terms[o.vendor] ?? cand?.quote ?? { pay: '납품 후 30일 현금', moq: 1 }
  const estimated = o.vendor === 'V16' // 발주 후 기간으로만 답하는 업체
  const version = (prev?.version ?? 0) + 1
  const source = estimated
    ? { title: `${o.vendorName} 회신 메일 본문`, lines: [`요청하신 ${line.item_name} ${line.requested} ${line.uom} 견적 드립니다.`, `단가 ${won(unit)}(VAT 별도), 총 ${won(unit * line.requested)}입니다.`, `납기는 발주 후 ${days}일 이내 납품 가능합니다.`, `결제는 ${terms.pay} 조건입니다.`, `최소 주문은 ${terms.moq} ${line.uom}부터 가능합니다.`] }
    : { title: `${o.vendorName} 견적서 · 1쪽`, lines: [`품명: ${line.item_name}, ${line.specification}`, `수량 ${line.requested} ${line.uom} · 단가 ${won(unit)} · 공급가액 ${won(unit * line.requested)}`, `부가세 ${won(unit * line.requested * 0.1)} · 배송비 별도`, `납기: ${mmdd(lead.toISOString())} · 결제: ${terms.pay}`, `최소 주문 수량 ${terms.moq} ${line.uom} · 견적 유효기간 30일`] }
  if (o.replyAt || (o.kind !== 'negotiation' && quotes().some((q) => q.rfq === o.rfq && q.sourceId?.startsWith('vdf-mail-')))) return
  recordReply(s, o, o.id, '시연 견적', { vendor: o.vendor, vendorName: o.vendorName, requestKey: o.requestKey, lineNo: o.lineNo, rfq: o.rfq,
    qty: line.requested, unit, leadDate: lead.toISOString().slice(0, 10), leadEstimated: estimated, pay: terms.pay, moq: terms.moq,
    receivedAt: now(), source: { ...source, title: `시연 · ${source.title}` }, version })
}

// 서버가 다시 뜨면 아직 회신 전인 발송 건의 타이머를 다시 건다
export const resumeReplies = () => outbox().filter((o) => !o.replyAt).forEach(scheduleReply)
