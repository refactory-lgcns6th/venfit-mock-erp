// 에이전트가 ERP를 조회하고 카드를 만든다. 외부 쓰기는 카드 버튼으로 실행한다.
import Anthropic from '@anthropic-ai/sdk'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { Card, ChatMessage, Mascot, StreamEvent, User } from '../shared/contract.ts'
import { addMessage, erpConfirmedAt, newId, outbox, quotes, recordWork, save, summary, type StoredSession, syncPending, workOf } from './store.ts'
import { ErpError, vdf } from './vdf.ts'
import { prepareErpRecords } from './erp-records.ts'
import { refreshInbox } from './mail.ts'

const here = dirname(fileURLToPath(import.meta.url))
const MODEL = 'claude-opus-5-5'
const MAX_TOOL_CALLS = 12 // SYS-06 도구 호출 상한
const vendorDb = JSON.parse(readFileSync(join(here, 'data', 'vendor-db.json'), 'utf8'))
const LAW_DIR = join(here, '..', '..', 'docs', 'law_file')

let client: Anthropic | undefined
export const llmReady = () => !!process.env.ANTHROPIC_API_KEY || !!process.env.ANTHROPIC_AUTH_TOKEN
const llm = () => (client ??= new Anthropic())

export type Emit = (e: StreamEvent) => void
export type Ctx = { user: User; s: StoredSession; cards: Card[]; emit: Emit }

export const won = (n: number) => `${Math.round(n).toLocaleString('ko-KR')}원`
export const mmdd = (d: string) => { const [, m, day] = d.slice(0, 10).split('-'); return `${+m}월 ${+day}일` }
const dayKr = (d: string) => `${new Date(d).getFullYear()}년 ${mmdd(d)} (${'일월화수목금토'[new Date(d).getDay()]})`
const pending = (s: StoredSession) => ((s.context as Record<string, unknown>).pending ??= {}) as Record<string, any>

// ---------- 도구 ----------
type Tool = { def: Anthropic.Beta.BetaTool; roles: User['role'][]; status: string; visual?: boolean; run: (input: any, c: Ctx) => Promise<unknown> }
const obj = (properties: Record<string, unknown>, required = Object.keys(properties)) => ({ type: 'object' as const, properties, required, additionalProperties: false })
const str = (description: string) => ({ type: 'string', description })
const num = (description: string) => ({ type: 'integer', description })
const strs = (description: string) => ({ type: 'array', items: { type: 'string' }, description })

async function prLine(user: User, key: string, lineNo: number) {
  const pr = await vdf.pr(user, key)
  const line = pr.lines.find((l) => l.line_no === lineNo)
  if (!line) throw new Error('구매요청 품목행을 찾지 못했어요.')
  return { pr, line }
}

function setTopic(c: Ctx, key: string, lineNo: number, what: string) {
  c.s.context.requestKey = key
  c.s.context.lineNo = lineNo
  c.s.prKey = key
  c.s.title = `${key} ${what}`
  c.emit({ type: 'session', session: summary(c.s) })
}

export const tools: Record<string, Tool> = {
  search_erp_items: {
    roles: ['requester', 'buyer'], status: 'ERP 품목 찾는 중',
    def: { name: 'search_erp_items', description: 'VDF ERP 품목 기준정보를 이름·코드·규격 일부로 찾는다.', input_schema: obj({ query: str('찾을 말. 예: 리프트 핀, MAT-100110') }) },
    run: async ({ query }, c) => (await vdf.items(c.user, query)).slice(0, 8),
  },
  show_request_draft: {
    roles: ['requester'], status: '요청 초안 정리 중', visual: true,
    def: {
      name: 'show_request_draft',
      description: '사용자 요청에서 뽑은 구매요청 초안을 카드로 보여 준다. 품목·수량·용도·규격·희망 입고일 각각 확인 또는 미확인.',
      input_schema: obj({ version: num('초안 버전, 1부터'), rows: { type: 'array', items: obj({ label: str('품목/수량/용도/규격/희망 입고일'), value: str('값, 모르면 "확인이 필요해요"'), note: str('보조 설명, 없으면 빈 문자열'), confirmed: { type: 'boolean' } }) } }),
    },
    run: async ({ version, rows }, c) => {
      c.cards.push({ id: newId('c'), type: 'kv', title: '요청 정보', meta: `초안 v${version}`, rows: rows.map((r: any) => ({ label: r.label, value: r.value, note: r.note || undefined, status: r.confirmed ? '✓ 확인' : '? 미확인' })) })
      return '카드를 보여 줬어요.'
    },
  },
  propose_pr: {
    roles: ['requester'], status: 'ERP 등록 내용 확인 중', visual: true,
    def: {
      name: 'propose_pr',
      description: 'ERP에 구매요청을 등록하기 전 확인 카드를 만든다. 등록은 사용자가 카드의 등록 버튼을 눌러야 일어난다. 품목코드는 search_erp_items 결과에 있는 것만.',
      input_schema: obj({ item_code: str('ERP 품목코드'), qty: num('수량(ERP 단위)'), need_by: str('희망 입고일 YYYY-MM-DD'), equipment: str('사용 설비'), reason: str('구매 사유 한 줄'), note: str('비고, 없으면 빈 문자열') }),
    },
    run: async (i, c) => {
      const item = (await vdf.items(c.user, i.item_code)).find((x) => x.code === i.item_code)
      if (!item) return { error: `ERP에 없는 품목코드예요: ${i.item_code}` }
      const id = newId('c')
      const pack = item.pack_uom_code && item.pack_qty_milli ? `1 ${item.pack_uom_code} = ${item.pack_qty_milli / 1000} ${item.uom_code}` : `ERP 주문 단위 ${item.uom_code}`
      c.cards.push({
        id, type: 'erp_item', title: 'ERP 품목 확인', meta: `ERP 기준정보 조회 · ${new Date().toTimeString().slice(0, 5)}`,
        rows: [
          { label: '품목코드', value: item.code }, { label: '품목명', value: item.name }, { label: '규격', value: item.specification },
          { label: '수량', value: `${i.qty} ${item.uom_code}`, note: pack }, { label: '희망 입고일', value: dayKr(i.need_by) }, { label: '설비', value: i.equipment }, { label: '용도', value: i.reason },
        ],
        actions: [{ id: 'register', label: '등록', kind: 'primary' }, { id: 'edit', label: '고치기' }, { id: 'cancel', label: '취소' }],
      })
      pending(c.s)[id] = { need_by: i.need_by, reason: i.reason, title: `${item.name} ${i.qty}${item.uom_code}`, external_id: `venfit-${c.s.id}-${id}`, lines: [{ item_code: item.code, qty: i.qty, need_by: i.need_by, equipment: i.equipment, note: i.note }] }
      save()
      return '확인 카드를 보여 줬어요. 사용자가 등록을 눌러야 ERP에 올라가요.'
    },
  },
  list_my_requests: {
    roles: ['requester'], status: '내 구매요청 조회 중', visual: true,
    def: { name: 'list_my_requests', description: '내가 ERP에 등록한 구매요청과 진행 상태를 표로 보여 준다.', input_schema: obj({}) },
    run: async (_i, c) => {
      const prs = (await vdf.prs(c.user)).slice(-6).reverse()
      c.cards.push({ id: newId('c'), type: 'table', title: '내 요청 현황', meta: 'VDF ERP 기준', columns: ['PR', '품목', '상태', '희망 입고일'],
        rows: prs.map((p) => ({ cells: [p.request_key, p.title, p.status.label, mmdd(p.need_by)] })) }) // 목록 API는 품목명을 주지 않아 제목을 씀
      return prs.map((p) => ({ key: p.request_key, title: p.title, status: p.status.label }))
    },
  },
  show_request_progress: {
    roles: ['requester', 'buyer'], status: '진행 상황 확인 중', visual: true,
    def: { name: 'show_request_progress', description: '구매요청 하나가 ERP 등록부터 ERP 기록까지 어디까지 왔는지 단계 카드로 보여 준다.', input_schema: obj({ request_key: str('PR 번호') }) },
    run: async ({ request_key }, c) => {
      const pr = await vdf.pr(c.user, request_key)
      const work = workOf(request_key)
      const first = (kind: string) => work.find((e) => e.kind === kind)?.at
      const sent = outbox().filter((o) => o.requestKey === request_key && o.kind === 'rfq')
      const vendors = (list: typeof sent) => new Set(list.map((o) => o.vendor)).size
      const replied = vendors(sent.filter((o) => o.replyAt))
      const lastHold = work.filter((e) => e.kind === 'held' || e.kind === 'resumed').at(-1)
      const held = lastHold?.kind === 'held'
      // 요청자에게는 업체명·보류 사유 같은 구매팀 내부 내용 없이 단계·날짜·곳 수만 보여 줌
      const raw = [
        { label: 'ERP 등록', at: first('registered'), note: request_key },
        { label: '업체 추천', at: first('recommended') },
        { label: '견적 요청', at: first('sent'), note: sent.length ? `${vendors(sent)}곳에 요청` : undefined },
        { label: '업체 회신', at: first('replied'), note: replied ? `${replied}곳 회신` : undefined },
        { label: '견적 비교', at: first('compared') },
        { label: 'ERP 기록', at: erpConfirmedAt(work) },
      ]
      const nowAt = raw.findIndex((step, i) => i > 0 && !step.at)
      const steps = raw.map((step, i) => ({
        label: step.label, at: step.at ? mmdd(step.at) : undefined,
        state: (i === 0 || step.at ? 'done' : i === nowAt ? 'now' : 'todo') as 'done' | 'now' | 'todo',
        note: i === nowAt && held ? `구매팀 확인으로 잠시 멈춤${step.note ? ` · ${step.note}` : ''}` : step.note,
      }))
      if (!c.s.prKey) { c.s.prKey = request_key; c.s.context.requestKey = request_key } // 사이드바에 어느 요청 대화인지 보이게
      c.cards.push({ id: newId('c'), type: 'progress', title: `${request_key} 진행 상황`, meta: `${pr.title} · ${pr.status.label} · 희망 입고일 ${mmdd(pr.need_by)}`, held, steps })
      return { erp_status: pr.status.label, held, steps: steps.map((s) => `${s.label}: ${s.state}${s.at ? ` ${s.at}` : ''}${s.note ? ` (${s.note})` : ''}`) }
    },
  },
  list_purchase_requests: {
    roles: ['buyer'], status: '구매요청 목록 조회 중',
    def: { name: 'list_purchase_requests', description: '내 사업장 구매요청 목록(상태·품목·희망 입고일)을 가져온다. 화면 카드는 만들지 않는다.', input_schema: obj({}) },
    run: async (_i, c) => (await vdf.prs(c.user)).map((p) => ({ key: p.request_key, title: p.title, status: p.status.label, need_by: p.need_by, lines: p.lines.map((l) => `${l.line_no} ${l.item_name} ${l.requested}${l.uom}`) })),
  },
  get_purchase_request: {
    roles: ['buyer'], status: '구매요청 상세 조회 중',
    def: { name: 'get_purchase_request', description: '구매요청 하나의 상세(품목행·잔량·상태)를 가져오고 이 대화의 주제로 정한다.', input_schema: obj({ key: str('PR-1043 형식') }) },
    run: async ({ key }, c) => { const pr = await vdf.pr(c.user, key); setTopic(c, pr.request_key, pr.lines[0]?.line_no ?? 10, pr.lines[0]?.item_name ?? ''); return pr },
  },
  recommend_vendors: {
    roles: ['buyer'], status: '업체 후보와 근거 찾는 중', visual: true,
    def: { name: 'recommend_vendors', description: '구매요청 품목행의 업체 후보를 기존 거래처(ERP 단가·거래 상태)와 신규 추천(공통 업체 DB 근거)으로 판정해 카드로 보여 준다.', input_schema: obj({ request_key: str('PR 번호'), line_no: num('품목행 번호, 예: 10') }) },
    run: async ({ request_key, line_no }, c) => {
      const { pr, line } = await prLine(c.user, request_key, line_no)
      if (!line.item_code) return { error: '미등록 자재라 ERP 단가가 없어요. 신규 업체 탐색만 가능해요.' }
      const [prices, suppliers] = await Promise.all([vdf.prices(c.user, line.item_code), vdf.suppliers(c.user)])
      setTopic(c, pr.request_key, line.line_no, '업체 추천')
      const existing = prices.map((p) => {
        const sup = suppliers.find((s) => s.code === p.supplier)
        const active = !!sup?.active
        return { code: p.supplier, name: p.supplier_name, sub: `${p.supplier} · 기존 거래처`, verdict: active ? 'ok' as const : 'fail' as const, selectable: active,
          cells: ['기존', won(p.unit_minor), `${p.lead_days}일`, active ? 'ERP 단가표 등록, 거래 중' : '거래 중지 업체'], unit: p.unit_minor }
      }).sort((a, b) => a.unit - b.unit)
      const fresh = vendorDb.candidates.filter((v: any) => v.items.includes(line.item_code)).map((v: any) => {
        const verdict = v.evidence.some((e: any) => e.verdict === 'fail') ? 'fail' : v.evidence.every((e: any) => e.verdict === 'ok') ? 'ok' : 'unknown'
        const first = v.evidence.find((e: any) => e.verdict !== 'ok') ?? v.evidence[0]
        return { code: v.name, name: v.name, sub: '신규 추천 · ERP 거래처 등록 필요', verdict, selectable: false, evidence: v.evidence,
          summary: `국세청 ${v.bizStatus} (${v.bizCheckedAt} 확인)`, cells: ['신규', '-', '-', first?.quote ?? ''] }
      })
      let picked = 0
      const rows = [...existing, ...fresh].map((r) => ({ ...r, selected: r.sub.includes('기존') && r.selectable && picked++ < 2 }))
      const id = newId('c')
      pending(c.s)[id] = { request_key: pr.request_key, line_no: line.line_no }
      save()
      c.cards.push({ id, type: 'vendors', title: `업체 후보 ${rows.length}곳`, meta: `${line.item_name} ${line.requested}${line.uom} · ERP 단가표 · 공통 업체 DB`,
        columns: ['구분', '단가', '납기', '근거 요약'], rows: rows.map(({ unit: _u, ...r }: any) => r), actions: [{ id: 'rfq', label: '선택한 곳에 견적 요청', kind: 'primary' }] })
      return { line, existing: existing.map(({ name, cells }) => ({ name, cells })), fresh: fresh.map(({ name, verdict, evidence }: any) => ({ name, verdict, evidence })), note: '기존 거래처 중 단가 낮은 2곳을 미리 골라 뒀어요.' }
    },
  },
  draft_rfq_mails: {
    roles: ['buyer'], status: '업체별 메일 초안 쓰는 중', visual: true,
    def: { name: 'draft_rfq_mails', description: '고른 ERP 거래처마다 견적요청 메일 초안 카드를 만든다. 발송은 사용자가 승인해야 한다.', input_schema: obj({ request_key: str('PR 번호'), line_no: num('품목행'), vendors: strs('업체 코드(예: V14)'), due: str('회신 기한 ISO 8601, 예: 2026-12-24T18:00:00+09:00') }) },
    run: async ({ request_key, line_no, vendors, due }, c) => {
      const { pr, line } = await prLine(c.user, request_key, line_no)
      if (pr.status.label !== '2차 승인(구매팀)') return { error: '구매요청 2차 승인 뒤에 견적을 요청할 수 있어요.' }
      if (!/^\d{4}-\d{2}-\d{2}T/.test(due) || !(Date.parse(due) > Date.now())) return { error: '회신 기한을 미래의 ISO 8601 시각으로 지정해 주세요.' }
      const suppliers = await vdf.suppliers(c.user)
      for (const v of vendors as string[]) {
        const sup = suppliers.find((s) => s.code === v || s.name === v) // 모델이 코드 대신 이름을 줄 때도 찾음
        if (!sup?.active) continue
        const name = sup.name
        const [contact] = await vdf.contacts(c.user, sup.code)
        const to = contact?.EmailAddress
        if (!to) continue
        const earlier = c.s.messages.flatMap((message) => message.cards).filter((card) => {
          const target = pending(c.s)[card.id]
          return card.type === 'mail' && card.kind === 'rfq' && target?.requestKey === request_key
            && target?.lineNo === line.line_no && target?.vendor === (sup?.code ?? name)
        }).filter((card) => card.type === 'mail').sort((a, b) => b.version - a.version)[0]
        const version = (earlier?.version ?? 0) + 1
        const previousApproval = earlier?.previousApproval
          ? { ...earlier.previousApproval, nextVersion: version }
          : earlier?.status === 'sent' ? { version: earlier.version, nextVersion: version } : undefined
        const id = newId('c')
        const subject = `[VDF디스플레이] ${line.item_name} 견적 요청 (${request_key})`
        const body = `${name} 견적 담당자님께,\n\n안녕하세요. VDF디스플레이 아산 제1공장 구매팀 ${c.user.name}입니다. 아래 품목의 견적을 요청드립니다.\n\n품목: ${line.item_name}\n규격: ${line.specification}\n수량: ${line.requested} ${line.uom}\n희망 입고일: ${line.need_by ?? ''}\n납품처: VDF디스플레이 아산 제1공장 자재창고\n\n견적서에 단가, 납기, 결제 조건, 최소 주문 수량을 적어 ${due}까지 회신 부탁드립니다.\n\n감사합니다.\n${c.user.name} 드림`
        c.cards.push({ id, type: 'mail', title: `${name} · 메일 초안 v${version}`, vendor: name, to, subject, body, version, previousApproval, kind: 'rfq', status: 'draft',
          actions: [{ id: 'approve', label: '승인', kind: 'primary' }, { id: 'edit', label: '수정' }, { id: 'reject', label: '거절' }] })
        pending(c.s)[id] = { vendor: sup.code, requestKey: pr.request_key, lineNo: line.line_no, contactCode: contact.ContactCode, due }
      }
      save()
      return `메일 초안 ${c.cards.filter((x) => x.type === 'mail').length}건을 만들었어요. 업체마다 승인해야 보내져요.`
    },
  },
  draft_followup_mail: {
    roles: ['buyer'], status: '후속 메일 초안 쓰는 중', visual: true,
    def: { name: 'draft_followup_mail', description: '독촉·재문의·협상·기한 연장 메일 초안 카드를 만든다. 발송은 사용자 승인 후. 협상 메일에 다른 업체 견적 금액을 적지 않는다.', input_schema: obj({ request_key: str('PR 번호'), line_no: num('품목행'), vendor: str('업체 코드 또는 이름'), kind: { type: 'string', enum: ['reminder', 'inquiry', 'negotiation', 'extension'] }, subject: str('제목'), body: str('본문 전체') }) },
    run: async (i, c) => {
      const sent = outbox().slice().reverse().find((o) => o.requestKey === i.request_key && o.lineNo === i.line_no && o.rfq && o.kind === 'rfq' && (o.vendor === i.vendor || o.vendorName === i.vendor))
      if (!sent) return { error: '이 업체에 보낸 견적요청이 없어요.' }
      const id = newId('c')
      c.cards.push({ id, type: 'mail', title: `${sent.vendorName} · ${({ reminder: '독촉', inquiry: '재문의', negotiation: '협상', extension: '기한 연장' } as any)[i.kind]} 메일 초안 v1`, vendor: sent.vendorName, to: sent.to, subject: i.subject, body: i.body, version: 1, kind: i.kind, status: 'draft',
        actions: [{ id: 'approve', label: '승인', kind: 'primary' }, { id: 'edit', label: '수정' }, { id: 'reject', label: '거절' }] })
      pending(c.s)[id] = { vendor: sent.vendor, requestKey: sent.requestKey, lineNo: sent.lineNo, rfq: sent.rfq }
      save()
      return '초안 카드를 보여 줬어요.'
    },
  },
  get_rfq_status: {
    roles: ['buyer'], status: '발송·회신 현황 확인 중',
    def: { name: 'get_rfq_status', description: '구매요청의 견적요청 발송 이력과 업체별 회신 여부를 가져온다.', input_schema: obj({ request_key: str('PR 번호') }) },
    run: async ({ request_key }, c) => {
      await refreshInbox(c.user, request_key)
      return outbox().filter((o) => o.requestKey === request_key).map((o) => ({ vendor: o.vendorName, kind: o.kind, rfq: o.rfq, sentAt: o.sentAt, replied: !!o.replyAt }))
    },
  },
  compare_quotes: {
    roles: ['buyer'], status: '견적 비교표 만드는 중', visual: true,
    def: { name: 'compare_quotes', description: '받은 견적을 요청 수량 기준으로 비교표 카드로 보여 준다. 금액·납기는 이 도구 결과만 쓴다.', input_schema: obj({ request_key: str('PR 번호'), line_no: num('품목행') }) },
    run: async ({ request_key, line_no }, c) => {
      await refreshInbox(c.user, request_key)
      const { line } = await prLine(c.user, request_key, line_no)
      const qs = quotes().filter((q) => q.requestKey === request_key && q.lineNo === line.line_no).sort((a, b) => a.unit - b.unit)
      if (!qs.length) return { error: '아직 받은 견적이 없어요.' }
      const due = line.need_by ?? ''
      const diff = (d: string) => { const days = Math.round((Date.parse(due) - Date.parse(d)) / 864e5); return days >= 0 ? `${days}일 빠름` : `${-days}일 늦음` }
      setTopic(c, request_key, line.line_no, '견적 비교')
      const waiting = outbox().filter((o) => o.requestKey === request_key && o.kind === 'rfq' && !o.replyAt).map((o) => o.vendorName)
      c.cards.push({ id: newId('c'), type: 'table', title: `견적 비교 · 품목행 ${line.line_no}`, meta: `요청 수량 ${line.requested} ${line.uom} 기준`,
        columns: ['업체', '단가', `물품 금액 (${line.requested} ${line.uom})`, '총액(부가세 10%)', '납기', '희망일 대비', '결제 · 최소 수량'],
        rows: qs.map((q) => ({ cells: [`${q.vendorName}${q.version > 1 ? ` v${q.version}` : ''}`, won(q.unit), won(q.unit * line.requested), won(q.unit * line.requested * 1.1), `${mmdd(q.leadDate)}${q.leadEstimated ? ' (추정)' : ''}`, diff(q.leadDate), `${q.pay} · 최소 ${q.moq} ${line.uom}${q.moq > line.requested ? ' (요청 수량보다 많음)' : ''}`], source: q.source })),
        notes: [`물품 금액: 단가 × 요청 수량, 부가세·배송비 제외`, waiting.length ? `미회신: ${waiting.join(', ')}` : '요청한 곳 모두 회신했어요.'] })
      return { quotes: qs.map(({ source: _s, ...q }) => q), waiting }
    },
  },
  prepare_erp_records: {
    roles: ['buyer'], status: 'ERP 기록 승인 카드 만드는 중', visual: true,
    def: { name: 'prepare_erp_records', description: '최종 검토 후 최초·최종 유효 견적과 업체 선정 결과의 ERP 기록 승인 카드를 만든다. 선정 업체·수량·사유는 구매 담당자에게 확인한 값만 쓴다.',
      input_schema: obj({ request_key: str('PR 번호'), line_no: num('품목행'), vendors: strs('기록할 견적 업체 코드'), selected_vendor: str('구매 담당자가 선정한 업체 코드'), awarded_qty: { type: ['number', 'null'], description: '담당자가 수량을 따로 정한 경우 그 값. 기본 요청 수량은 null' }, reason: str('구매 담당자가 확인한 선정 사유') }) },
    run: prepareErpRecords,
  },
  search_law: {
    roles: ['buyer'], status: '법령 근거 찾는 중',
    def: { name: 'search_law', description: '저장소에 받아 둔 하도급법·민법 등 공식 조문에서 관련 조문을 찾는다. 결과 원문만 인용한다.', input_schema: obj({ keywords: strs('찾을 낱말 2~5개') }) },
    run: async ({ keywords }) => {
      const index = JSON.parse(readFileSync(join(LAW_DIR, 'index.json'), 'utf8')) as { id: string; title: string; date: string; file: string; keywords: string[] }[]
      const scored = index.map((d) => ({ d, n: (keywords as string[]).filter((k) => d.keywords.some((x) => x.includes(k) || k.includes(x)) || d.title.includes(k)).length })).filter((x) => x.n).sort((a, b) => b.n - a.n).slice(0, 3)
      return scored.map(({ d }) => ({ title: d.title, 기준일: d.date, text: readFileSync(join(LAW_DIR, d.file), 'utf8') }))
    },
  },
  show_legal_review: {
    roles: ['buyer'], status: '법률 검토 정리 중', visual: true,
    def: { name: 'show_legal_review', description: 'search_law로 찾은 조문으로 판정 카드를 보여 준다. quote는 조문 원문 그대로. 최종 판단은 구매 담당자가 한다.', input_schema: obj({ items: { type: 'array', items: obj({ level: { type: 'string', enum: ['위험', '주의', '판단 불가', '해당 없음'] }, article: str('법령명 조항'), why: str('이 거래에 왜 해당하는지 한두 문장'), quote: str('조문 발췌, 없으면 빈 문자열'), source: str('출처 · 기준일') }) } }) },
    run: async ({ items }, c) => { c.cards.push({ id: newId('c'), type: 'legal', title: '법률 검토 · AI 제안', items: items.map((x: any) => ({ ...x, quote: x.quote || undefined })), note: '판정은 제안이에요. 적용 여부는 구매 담당자가 정해요.' }); return '카드를 보여 줬어요.' },
  },
  // 보류·재개는 밖으로 나가는 일이 아니라 되돌릴 수 있어서 승인 카드 없이 말로 바로 처리함
  hold_work: {
    roles: ['buyer'], status: '보류 처리 중',
    def: { name: 'hold_work', description: '이 대화의 구매 업무를 보류한다. 보류 중에는 메일 발송·ERP 기록 승인이 막히고, 업체 회신은 기록만 한다.', input_schema: obj({ reason: str('사용자가 말한 보류 사유') }) },
    run: async ({ reason }, c) => {
      if (c.s.hold) return `이미 보류 중이에요(사유: ${c.s.hold.reason}).`
      c.s.hold = { reason, at: new Date().toISOString() }
      recordWork(c.s, { kind: 'held', label: `보류 · ${reason}`, at: c.s.hold.at })
      c.emit({ type: 'message', message: addMessage(c.s, { role: 'event', text: `${c.user.name} 님이 보류했어요 · ${reason}`, cards: [] }) })
      c.emit({ type: 'session', session: summary(c.s) })
      return '보류했어요.'
    },
  },
  resume_work: {
    roles: ['buyer'], status: '재개 처리 중',
    def: { name: 'resume_work', description: '보류한 구매 업무를 다시 진행한다.', input_schema: obj({}) },
    run: async (_i, c) => {
      if (!c.s.hold) return '보류 중이 아니에요.'
      c.s.hold = null
      recordWork(c.s, { kind: 'resumed', label: '업무 재개' })
      c.emit({ type: 'message', message: addMessage(c.s, { role: 'event', text: `${c.user.name} 님이 업무를 재개했어요.`, cards: [] }) })
      c.emit({ type: 'session', session: summary(c.s) })
      return '재개했어요.'
    },
  },
  request_human_check: {
    roles: ['requester', 'buyer'], status: '확인 요청 정리 중', visual: true,
    def: { name: 'request_human_check', description: '근거가 부족하거나 진행이 막혀 사람 판단이 필요할 때 멈추고 선택지를 보여 준다.', input_schema: obj({ stage: str('멈춘 단계'), reason: str('멈춘 이유'), found: str('지금까지 찾은 것') }) },
    run: async (i, c) => { c.cards.push(humanCheck(i.stage, i.reason, i.found)); return '사람 확인 카드를 보여 줬어요.' },
  },
}

const humanCheck = (stage: string, reason: string, found: string): Card => ({
  id: newId('c'), type: 'human_check', title: '사람 확인이 필요해요',
  rows: [{ label: '멈춘 단계', value: stage }, { label: '멈춘 이유', value: reason, danger: true }, { label: '찾은 것', value: found }],
  options: [{ label: '여기서 종료', desc: '지금까지 찾은 것으로 마쳐요.' }, { label: '계속 진행', desc: '같은 상한을 한 번 더 써서 더 찾아요.' }],
  actions: [{ id: 'stop', label: '여기서 종료', kind: 'primary' }, { id: 'continue', label: '계속 진행' }],
})

// ---------- 프롬프트 ----------
const RESPONSE_FORMAT = {
  type: 'json_schema' as const,
  schema: obj({
    text: str('사용자에게 보일 답. 해요체, 1~2문장, 결과 먼저. 카드에 있는 값(규격·금액 등)을 다시 늘어놓지 않음. 질문은 next_question에만'),
    title: str('이 대화 제목 18자 이내. 예: PR-1043 업체 추천, 글라스 리프트 핀 요청'),
    next_question: str('다음에 할 일을 묻는 한 줄 질문. 없으면 빈 문자열'),
    next_actions: strs('다음 할 일 버튼 문구 1~3개, 첫째가 추천. 사용자가 누르면 그대로 메시지로 보내짐. 예: 선택한 2곳에 견적 요청'),
    chips: strs('사용자가 다음에 보낼 법한 문장 2~3개, 사용자 말투. 부탁은 "~해 줘", 대답은 "네, 12월 24일까지 필요해요"처럼 자연스럽게. Tab 자동완성 후보로도 씀'),
    mascot: { type: 'string', enum: ['idle', 'awaiting-approval', 'completed', 'needs-review', 'error'] },
  }),
}

function system(user: User) {
  const today = new Date().toLocaleDateString('ko-KR', { year: 'numeric', month: 'long', day: 'numeric', weekday: 'short' })
  return `너는 벤핏(Ven:Fit)이야. VDF디스플레이 아산 제1공장의 구매 업무를 채팅으로 처리하는 AI 업무 도구야.
지금 사용자: ${user.name} (${user.role === 'requester' ? '요청 부서 요청자' : '구매 담당자'}, ${user.dept}). 오늘: ${today}.

일하는 방식
- 진행 상황을 물으면 show_request_progress로 단계 카드를 보여 주고, 답은 지금 단계와 다음에 일어날 일만 한두 문장으로 쓴다.
- 요청자는 대화로 구매요청 초안을 만들고(show_request_draft), 빠진 규격·희망 입고일만 되묻고, ERP 품목을 찾아(search_erp_items) 등록 확인 카드(propose_pr)를 보여 준다.
- 구매 담당자는 업체 추천(recommend_vendors), 견적요청(draft_rfq_mails), 회신 비교(compare_quotes), 후속 메일(draft_followup_mail), 법률 검토(search_law → show_legal_review)를 한다. 구매 담당자가 선정 업체·사유를 정하면 ERP 기록 승인 카드(prepare_erp_records)를 만든다.
- 구매 담당자가 "멈춰·보류해" 같이 말하면 hold_work, "다시 진행해"면 resume_work를 부른다. 보류 사유가 말에 없으면 먼저 묻는다.
- ERP 등록·메일 발송·ERP 기록은 카드를 만들고 사용자가 버튼을 누르게 한다. 발주서 생성은 ERP 직원 업무다. "[화면 조작]"으로 시작하는 메시지는 사용자가 카드 버튼을 눌러 이미 일어난 일이다.
- 숫자·날짜·판정·업체 정보는 도구 결과에만 근거한다. 모르면 지어내지 말고 묻거나 request_human_check로 멈춘다.
- 사용자 역할에 없는 업무를 요청받으면 권한이 없다고 말하고 할 수 있는 일을 알려 준다. 구매 업무와 상관없는 요청은 정중히 범위를 알려 준다.
- 카드가 보여 주는 내용을 답에 다시 늘어놓지 않는다.
- 카드에 버튼(등록·승인 등)이 있으면 next_actions에 같은 동작을 넣지 않는다. 그때 next_actions는 카드 밖에서 할 수 있는 다른 일만, 없으면 빈 배열.

말투: 해요체, 짧게, 한 문장에 한 가지. 숫자·날짜는 구체적으로(12월 24일, 98,000원). "AI가 ~했다" 대신 결과를 먼저. 이모지 금지.
마지막 답은 정해진 JSON 형식으로만 쓴다.`
}

// 진행 문구에 무엇을 보고 있는지 붙임. 예: '업체 후보와 근거 찾는 중 · PR-1043 10행'
function stepLabel(status: string, input: any) {
  const key = input?.request_key ?? input?.key
  const what = key ? `${key}${input?.line_no ? ` ${input.line_no}행` : ''}`
    : input?.query ? `'${input.query}'`
    : Array.isArray(input?.keywords) ? input.keywords.slice(0, 3).join('·')
    : Array.isArray(input?.vendors) ? `${input.vendors.length}곳` : ''
  return what ? `${status} · ${what}` : status
}

// ---------- 한 턴 실행 ----------
export async function runTurn(user: User, s: StoredSession, text: string, emit: Emit) {
  const ctx: Ctx = { user, s, cards: [], emit }
  if (!llmReady()) {
    emit({ type: 'message', message: addMessage(s, { role: 'assistant', text: 'Claude API 키가 없어 답할 수 없어요. venfit_mockup/.env에 ANTHROPIC_API_KEY를 넣고 다시 띄워 주세요.', cards: [], mascot: 'error' }) })
    return
  }
  const notes: string[] = (s.context as any).notes ?? []
  ;(s.context as any).notes = []
  const hold = s.hold ? ` · 보류 중(사유: ${s.hold.reason})` : ''
  const state = s.context.requestKey ? `<업무 상태>지금 대화 주제: ${s.context.requestKey} 품목행 ${s.context.lineNo}${hold}</업무 상태>\n` : ''
  const start = s.api.length
  s.api.push({ role: 'user', content: [...notes, state + text].join('\n') })
  const allowed = Object.values(tools).filter((t) => t.roles.includes(user.role))
  let calls = 0
  const trace: { text: string; ms: number }[] = []
  const began = Date.now()
  let final: any
  try {
    for (;;) {
      const capped = calls >= MAX_TOOL_CALLS
      const res = await llm().beta.messages.create({
        model: MODEL,
        max_tokens: 16000,
        betas: ['server-side-fallback-2026-07-01', 'thinking-binding-controls-2026-08-01'],
        // 프롬프트를 고친 뒤에도 예전 대화가 400으로 깨지지 않게, 맞지 않는 생각 블록은 버린다
        thinking: { type: 'adaptive', block_binding: { prefix_mismatch_behavior: 'drop_block' } },
        fallbacks: 'default',
        cache_control: { type: 'ephemeral' },
        output_config: { effort: 'low', format: RESPONSE_FORMAT }, // 채팅 응답 속도 우선
        system: system(user),
        tools: allowed.map((t) => ({ ...t.def, strict: true })),
        tool_choice: capped ? { type: 'none' } : { type: 'auto' },
        messages: s.api,
      })
      if (res.stop_reason === 'refusal') throw new Error('이 요청은 처리할 수 없어요.')
      s.api.push({ role: 'assistant', content: res.content })
      const uses = res.content.filter((b): b is Anthropic.Beta.BetaToolUseBlock => b.type === 'tool_use')
      if (!uses.length) {
        const t = res.content.find((b): b is Anthropic.Beta.BetaTextBlock => b.type === 'text')?.text ?? ''
        try { final = JSON.parse(t) } catch { final = { text: t } }
        break
      }
      const results: Anthropic.Beta.BetaToolResultBlockParam[] = []
      for (const u of uses) {
        calls++
        const tool = allowed.find((t) => t.def.name === u.name)
        const label = stepLabel(tool?.status ?? '처리 중', u.input)
        emit({ type: 'status', text: label, visual: !!tool?.visual })
        const t0 = Date.now()
        let out: unknown
        let isError = false
        if (!tool) { out = '이 사용자 역할로는 쓸 수 없는 도구예요.'; isError = true }
        else if (calls > MAX_TOOL_CALLS) { out = '도구 호출 상한에 닿았어요. 지금까지 찾은 것으로 답해 주세요.'; isError = true }
        else {
          try { out = await tool.run(u.input, ctx) } catch (e) { isError = true; out = e instanceof ErpError ? `ERP 오류: ${e.message}` : String(e) }
        }
        trace.push({ text: label.replace(/ 중$/, ''), ms: Date.now() - t0 })
        results.push({ type: 'tool_result', tool_use_id: u.id, content: typeof out === 'string' ? out : JSON.stringify(out), is_error: isError })
      }
      if (calls >= MAX_TOOL_CALLS && !ctx.cards.some((c) => c.type === 'human_check')) ctx.cards.push(humanCheck(ctx.s.title, `도구 호출이 상한 ${MAX_TOOL_CALLS}회에 닿았어요`, '아래 답에 정리했어요'))
      s.api.push({ role: 'user', content: results })
    }
  } catch (e) {
    s.api.length = start // 실패한 턴은 모델 대화에서 통째로 빼서 다음 요청이 깨지지 않게
    ;(s.context as any).notes = [...notes, ...(text.startsWith('[화면 조작]') ? [text] : [])] // 버튼으로 이미 일어난 일은 다음 턴에 알린다
    const msg = e instanceof Anthropic.AuthenticationError ? 'Claude API 키가 없거나 틀렸어요. ANTHROPIC_API_KEY를 확인해 주세요.'
      : e instanceof Anthropic.RateLimitError ? '요청이 많아 잠시 뒤에 다시 해 주세요.'
      : e instanceof Anthropic.APIError ? `Claude API 오류(${e.status}): ${e.message}` : e instanceof Error ? e.message : String(e)
    final = { text: msg, mascot: 'error', chips: [] }
  }
  if (final.title && (s.title === '새 대화' || !s.prKey)) s.title = final.title
  const m: Omit<ChatMessage, 'id' | 'at'> = {
    role: 'assistant', text: final.text ?? '', cards: ctx.cards, mascot: (final.mascot as Mascot) ?? 'idle',
    next: final.next_question && final.next_actions?.length ? { question: final.next_question, actions: final.next_actions.slice(0, 3) } : undefined,
    chips: (final.chips ?? []).slice(0, 3),
    trace: trace.length ? trace : undefined, took: Date.now() - began,
  }
  emit({ type: 'message', message: addMessage(s, m) })
  syncPending(s)
  emit({ type: 'session', session: summary(s) })
}
