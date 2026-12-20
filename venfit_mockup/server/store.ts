// 세션·대화·발송함·회신 견적을 JSON 파일 하나에 둔다.
// shortcut: 파일 하나에 통째로 쓰므로 사용자 몇 명의 시연용. 여러 사람이 동시에 쓰면 DB로 바꾼다.
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import type Anthropic from '@anthropic-ai/sdk'
import type { Card, ChatMessage, Notice, Session, SessionSummary, WorkEvent } from '../shared/contract.ts'

import { USERS } from './accounts.ts'

const FILE = process.env.VENFIT_STORE ?? join(dirname(fileURLToPath(import.meta.url)), 'data', 'store.json')

export type Quote = {
  vendor: string // 업체 코드(V14) 또는 신규 업체 이름
  vendorName: string
  requestKey: string
  lineNo: number
  qty: number
  unit: number // 원, 부가세 별도
  leadDate: string // YYYY-MM-DD
  leadEstimated: boolean
  pay: string
  moq: number
  receivedAt: string
  source: { title: string; lines: string[] }
  version: number
  rfq?: string
  sourceId?: string
  supplierQuoteId?: string
}

export type Outbox = {
  id: string
  sessionId: string
  cardId: string
  vendor: string
  vendorName: string
  kind: string
  to: string
  subject: string
  body: string
  version: number
  requestKey: string
  lineNo: number
  sentAt: string
  replyAt?: string
  rfq?: string
  messageId?: string
}

export type StoredSession = Session & {
  owner: string
  api: Anthropic.Beta.BetaMessageParam[] // 모델에 그대로 다시 보내는 대화 (블록을 고치지 않음)
  context: { requestKey?: string; lineNo?: number; erpExternalId?: string }
}

type Db = { sessions: StoredSession[]; outbox: Outbox[]; quotes: Quote[]; quoteHistory?: Quote[]; seq: number }

let db: Db = existsSync(FILE) ? JSON.parse(readFileSync(FILE, 'utf8')) : { sessions: [], outbox: [], quotes: [], seq: 1 }

export function save() {
  mkdirSync(dirname(FILE), { recursive: true })
  writeFileSync(FILE + '.tmp', JSON.stringify(db))
  renameSync(FILE + '.tmp', FILE)
}

export const newId = (p: string) => `${p}${(db.seq++).toString(36)}${Date.now().toString(36).slice(-4)}`
export const now = () => new Date().toISOString()

export function summary(s: StoredSession): SessionSummary {
  const { id, title, updatedAt, notice, noticeText, prKey, archived } = s
  const work = requestWork(s)
  const latestWork = work.at(-1)?.at ?? updatedAt
  return { id, title, updatedAt: latestWork > updatedAt ? latestWork : updatedAt, notice, noticeText, prKey, archived, recommendation: s.recommendation, hold: s.hold ?? null, stage: stageOf(s, work) }
}

export function ownWork(s: StoredSession): WorkEvent[] {
  const legacy: WorkEvent[] = []
  const record = (kind: WorkEvent['kind'], label: string, at: string, cardId: string) => {
    if (s.work?.some((event) => event.kind === kind && event.cardId === cardId)) return
    legacy.push({ id: `legacy-${kind}-${cardId}-${at}`, kind, label, at, cardId, prKey: s.prKey })
  }
  for (const message of s.messages) {
    for (const card of message.cards) {
      if (card.type === 'erp_item' && card.done?.action === 'register') record('registered', `${s.prKey ?? ''} ERP 등록`, message.at, card.id)
      if (card.type === 'vendors') record('recommended', card.title, message.at, card.id)
      if (card.type === 'table' && card.title.startsWith('견적 비교')) record('compared', card.title, message.at, card.id)
      if (card.type === 'result' && card.tone === 'ok' && card.title === 'ERP 전송 결과' && !s.work?.some((event) => event.kind === 'handed_off')) {
        record('handed_off', card.title, message.at, card.id)
      }
    }
  }
  for (const mail of db.outbox.filter((entry) => entry.sessionId === s.id)) {
    if (!s.work?.some((event) => event.kind === 'sent' && event.cardId === mail.cardId && event.at === mail.sentAt)) {
      legacy.push({ id: `legacy-sent-${mail.id}`, kind: 'sent', label: `${mail.vendorName} 메일 발송`, at: mail.sentAt, cardId: mail.cardId, prKey: mail.requestKey })
    }
    if (mail.replyAt && !s.work?.some((event) => event.kind === 'replied' && (event.sourceId === mail.id || event.cardId === mail.cardId))) {
      legacy.push({ id: `legacy-replied-${mail.id}`, kind: 'replied', label: `${mail.vendorName} 회신 도착`, at: mail.replyAt, cardId: mail.cardId, prKey: mail.requestKey })
    }
  }
  return [...legacy, ...(s.work ?? [])].sort((a, b) => a.at.localeCompare(b.at))
}

export function requestWork(s: StoredSession): WorkEvent[] {
  return s.prKey ? workOf(s.prKey) : ownWork(s)
}

// 한 구매요청에 대해 모든 세션(요청자·구매 담당)에 남은 업무 기록
export const workOf = (prKey: string): WorkEvent[] => db.sessions.flatMap((other) => ownWork(other).filter((event) => event.prKey === prKey))
  .sort((a, b) => a.at.localeCompare(b.at))

function stageOf(s: StoredSession, work: WorkEvent[]): SessionSummary['stage'] {
  const steps = ['업체 추천', '견적 요청', '업체 회신', '견적 비교', 'ERP 기록']
  const completed = (['recommended', 'sent', 'replied', 'compared'] as const)
    .map((kind) => work.some((event) => event.kind === kind))
  completed.push(!!erpConfirmedAt(work))
  if (USERS.some((user) => user.id === s.owner && user.role === 'requester')) {
    // 요청자 머리줄은 요청 처리 절차(ERP 등록까지)만. 구매 진행은 물으면 진행 상황 카드로 보여 줌
    const cards = s.messages.flatMap((message) => message.cards)
    if (!cards.some((card) => card.type === 'kv' || card.type === 'erp_item')) return
    const registered = work.some((event) => event.kind === 'registered') || cards.some((card) => card.type === 'erp_item' && card.done?.action === 'register')
    const done = [true, cards.some((card) => card.type === 'erp_item'), registered]
    return { steps: ['요청 정리', '등록 확인', 'ERP 등록'], at: done.lastIndexOf(true), completed: done }
  } else if (!s.prKey && !completed.some(Boolean)) return
  return { steps, at: completed.lastIndexOf(true), completed }
}

export const sessionsOf = (owner: string) => db.sessions.filter((s) => s.owner === owner).sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
export const getSession = (owner: string, id: string) => db.sessions.find((s) => s.id === id && s.owner === owner)
export const findSession = (id: string) => db.sessions.find((s) => s.id === id)

export function createSession(owner: string, title = '새 대화'): StoredSession {
  const s: StoredSession = { id: newId('s'), owner, title, updatedAt: now(), messages: [], api: [], context: {} }
  db.sessions.push(s)
  save()
  return s
}

export function recordWork(s: StoredSession, event: Omit<WorkEvent, 'id' | 'at'> & { at?: string }) {
  const entry = { prKey: s.prKey, at: now(), ...event, id: newId('w') }
  ;(s.work ??= []).push(entry)
  if (entry.at > s.updatedAt) s.updatedAt = entry.at
  save()
}

export function addMessage(s: StoredSession, m: Omit<ChatMessage, 'id' | 'at'>): ChatMessage {
  const msg: ChatMessage = { ...m, id: newId('m'), at: now() }
  s.messages.push(msg)
  s.updatedAt = msg.at
  for (const card of msg.cards) {
    const kind = card.type === 'vendors' ? 'recommended'
      : card.type === 'table' && card.title.startsWith('견적 비교') ? 'compared' : undefined
    if (kind) recordWork(s, { kind, label: card.title, cardId: card.id, at: msg.at })
    if (card.type === 'erp_record' && card.recordType === 'first' && !s.work?.some((e) => e.kind === 'erp_prepared' && e.scopeId === card.scopeId)) {
      recordWork(s, { kind: 'erp_prepared', label: 'ERP 기록 승인 준비', cardId: card.id, scopeId: card.scopeId, lineNo: card.lineNo, at: msg.at })
    }
  }
  save()
  return msg
}

export function findCard(s: StoredSession, cardId: string): { msg: ChatMessage; card: Card } | undefined {
  for (const msg of s.messages) {
    const card = msg.cards.find((c) => c.id === cardId)
    if (card) return { msg, card }
  }
}

export function replaceCard(s: StoredSession, msgId: string, card: Card) {
  const msg = s.messages.find((m) => m.id === msgId)
  if (msg) msg.cards = msg.cards.map((c) => (c.id === card.id ? card : c))
  save()
}

export function setNotice(s: StoredSession, notice?: Notice, text?: string) {
  s.notice = notice
  s.noticeText = text
  save()
}

// 아직 처리하지 않은 카드로 알림을 맞춤: ERP 등록·메일 발송·ERP 기록 승인은 '승인 대기',
// 사람 확인 카드는 '확인 필요'. 안 읽은 업체 회신 알림은 덮지 않음
const APPROVAL = new Set<Card['type']>(['erp_item', 'mail', 'erp_record'])
export function syncPending(s: StoredSession) {
  if (s.notice === 'reply') return
  const open = s.messages.flatMap((m) => m.cards).filter((c) => 'actions' in c && !('done' in c && c.done) && c.actions.length)
  const wait = open.filter((c) => APPROVAL.has(c.type) && (c.type !== 'erp_record' || c.status === 'draft')).length
  const check = open.filter((c) => c.type === 'human_check').length
  if (wait) setNotice(s, 'wait', `승인 대기 ${wait}`)
  else if (check) setNotice(s, 'check', `확인 필요 ${check}`)
  else if (s.notice) setNotice(s)
}

export const outbox = () => db.outbox
export const quotes = () => db.quotes
export const firstQuote = (q: Quote) => (db.quoteHistory ?? []).find((old) =>
  old.requestKey === q.requestKey && old.lineNo === q.lineNo && old.vendor === q.vendor && old.rfq === q.rfq) ?? q
export function addOutbox(o: Outbox) { db.outbox.push(o); save() }
export function addQuote(q: Quote) {
  const previous = db.quotes.find((x) => x.vendor === q.vendor && x.requestKey === q.requestKey && x.lineNo === q.lineNo)
  if (previous) (db.quoteHistory ??= []).push(previous)
  db.quotes = db.quotes.filter((x) => !(x.vendor === q.vendor && x.requestKey === q.requestKey && x.lineNo === q.lineNo))
  db.quotes.push(q)
  save()
}

export function erpConfirmedAt(work: WorkEvent[]) {
  const scopes = new Map(work.filter((e) => e.scopeId && e.kind === 'erp_prepared').map((e) => [e.lineNo, e.scopeId]))
  const confirmed = work.filter((e) => e.kind === 'erp_confirmed')
  return scopes.size && [...scopes.values()].every((id) => confirmed.some((e) => e.scopeId === id)) ? confirmed.at(-1)?.at : undefined
}

export function reset() {
  db = { sessions: [], outbox: [], quotes: [], seq: 1 }
  save()
}
