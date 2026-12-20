// /api/* 라우터. Vite 개발 서버(vite.config.ts)와 배포용 server/index.ts가 같이 쓴다.
import type { IncomingMessage, ServerResponse } from 'node:http'
import type { Home, StreamEvent, User, WorkEventKind } from '../shared/contract.ts'
import { act, resumeReplies } from './actions.ts'
import { llmReady, mmdd, runTurn } from './agent.ts'
import { addMessage, createSession, getSession, ownWork, requestWork, reset, save, sessionsOf, setNotice, summary, syncPending } from './store.ts'
import { ErpError, vdf } from './vdf.ts'
import { BUYER, USERS } from './accounts.ts'
import { queueRecommendation, resumeRecommendations } from './recommendations.ts'
import { refreshInbox } from './mail.ts'

export { USERS } from './accounts.ts'

resumeReplies()
resumeRecommendations()
const busy = new Set<string>() // 한 세션에서 턴이 겹치지 않게
let pollingInbox = false
const requesterLabels: Partial<Record<WorkEventKind, string>> = {
  recommended: '업체 추천', approved: '승인', sent: '메일 발송', replied: '업체 회신', held: '업무 보류',
  resumed: '업무 재개', erp_recorded: 'ERP 문서 접수', erp_rejected: 'ERP 문서 거절', erp_failed: 'ERP 기록 실패',
  approval_invalidated: '승인 무효', draft_cancelled: '초안 취소',
}
setInterval(async () => {
  if (pollingInbox) return
  pollingInbox = true
  try { await refreshInbox(BUYER) } catch (e) { console.warn('[VDF 받은 메일]', e instanceof Error ? e.message : e) }
  finally { pollingInbox = false }
}, 15000).unref()

const json = (res: ServerResponse, status: number, body: unknown) => {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' })
  res.end(JSON.stringify(body))
}

const readBody = (req: IncomingMessage) => new Promise<any>((ok, fail) => {
  let raw = ''
  req.on('data', (c) => { raw += c; if (raw.length > 1e6) req.destroy() })
  req.on('end', () => { try { ok(raw ? JSON.parse(raw) : {}) } catch { fail(new Error('JSON 형식이 아니에요.')) } })
  req.on('error', fail)
})

// NDJSON으로 흘려보낸다. 끝나면 done
async function stream(res: ServerResponse, sessionId: string, work: (emit: (e: StreamEvent) => void) => Promise<void>) {
  res.writeHead(200, { 'Content-Type': 'application/x-ndjson; charset=utf-8', 'Cache-Control': 'no-cache' })
  const emit = (e: StreamEvent) => res.write(JSON.stringify(e) + '\n')
  if (busy.has(sessionId)) { emit({ type: 'error', text: '앞의 요청을 처리하고 있어요. 잠시 뒤에 다시 해 주세요.' }); emit({ type: 'done' }); return res.end() }
  busy.add(sessionId)
  try { await work(emit) } catch (e) {
    emit({ type: 'error', text: e instanceof ErpError ? `ERP 오류: ${e.message}` : e instanceof Error ? e.message : String(e) })
  } finally {
    busy.delete(sessionId)
    save()
    emit({ type: 'done' })
    res.end()
  }
}

async function home(user: User): Promise<Home> {
  let erpOk = false
  let items: Home['items'] = []
  try {
    erpOk = await vdf.ping(user)
    const prs = (await vdf.prs(user)).sort((a, b) => b.request_key.localeCompare(a.request_key, 'en', { numeric: true }))
    if (user.role === 'buyer') {
      if (user.id === BUYER.id) {
        for (const pr of prs.filter((entry) => entry.status.label === '2차 승인(구매팀)' && entry.lines.some((line) => line.requested > 0))) {
          if (!sessionsOf(user.id).some((session) => session.prKey === pr.request_key)) queueRecommendation(pr.request_key, pr.title)
        }
      }
      const activeSessions = sessionsOf(user.id).filter((session) => !session.archived)
      items = prs.filter((p) => p.status.label === '2차 승인(구매팀)' && p.lines.some((l) => l.requested > 0)).map((p) => {
        const session = activeSessions.find((entry) => entry.prKey === p.request_key)
        return {
          title: `${p.request_key} ${p.title}${p.lines.length > 1 ? ` · 품목 ${p.lines.length}건` : ''}`,
          sub: `${p.status.label} · 희망 입고일 ${mmdd(p.need_by)}`,
          action: session ? '업무 열기' : '업체 추천 보기',
          send: session ? `#/c/${session.id}` : `${p.request_key} 업체 추천 보여 줘`,
        }
      })

    } else {
      // 진행 상황은 대화로 물어 단계 카드로 받음(show_request_progress)
      items = prs.slice(-3).reverse().map((p) => ({ title: `${p.request_key} ${p.title}`, sub: `${p.status.label} · 희망 입고일 ${mmdd(p.need_by)}`, action: '진행 보기', send: `${p.request_key} 진행 상황 알려 줘` }))
    }
  } catch { erpOk = false }
  if (user.role === 'buyer') {
    const sessions = sessionsOf(user.id).filter((session) => !session.archived)
    const recommendations: Home['items'] = sessions.filter((session) => session.recommendation).map((session) => {
      const result = session.recommendation!
      const title = result.status === 'ready' ? `추천 준비됨 · ${result.count}곳`
        : result.status === 'pending' ? '추천 준비 중' : '확인 필요'
      return { title: `${session.prKey} ${title}`, sub: session.noticeText ?? session.title, action: '열기', send: `#/c/${session.id}` }
    })
    const alerts = sessions.filter((session) => session.notice && !session.recommendation).map((session) => ({
      title: `${session.title} · ${session.noticeText ?? ''}`, sub: '새 알림', action: '열기', send: `#/c/${session.id}`,
    }))
    const recommendedKeys = new Set(sessions.filter((session) => session.recommendation).map((session) => session.prKey))
    items = [...alerts, ...recommendations, ...items.filter((item) => !recommendedKeys.has(item.title.split(' ')[0]))]
  }
  const buyer = user.role === 'buyer'
  return {
    user, erpOk, llmOk: llmReady(), items: items.slice(0, 5),
    greeting: buyer ? `${user.name} 님, 오늘 볼 일이 ${items.length}건 있어요` : `${user.name} 님, 어떤 품목이 필요하세요?`,
    chips: buyer ? [items[0]?.send.startsWith('#') ? '오늘 볼 일 정리해 줘' : items[0]?.send ?? '구매요청 목록 보여 줘', '구매요청 목록 보여 줘', '회신 기한 다가온 견적요청 알려 줘'] : ['글라스 리프트 핀 20개 필요해요', '내 요청 진행 상황 알려 줘', '지난번이랑 같은 품목 또 필요해요'],
  }
}

export async function handleApi(req: IncomingMessage, res: ServerResponse): Promise<boolean> {
  const url = new URL(req.url ?? '/', 'http://x')
  if (!url.pathname.startsWith('/api/')) return false
  const path = url.pathname.slice(4)
  try {
    if (req.method === 'GET' && path === '/users') return json(res, 200, USERS), true
    if (req.method === 'POST' && path === '/reset') { reset(); return json(res, 200, { ok: true }), true }
    const user = USERS.find((u) => u.id === req.headers['x-venfit-user'])
    if (!user) return json(res, 401, { error: '로그인이 필요해요.' }), true

    if (req.method === 'GET' && path === '/home') return json(res, 200, await home(user)), true
    if (req.method === 'GET' && path === '/sessions') return json(res, 200, sessionsOf(user.id).map(summary)), true
    if (req.method === 'POST' && path === '/sessions') { const s = createSession(user.id); return json(res, 200, { ...summary(s), messages: [] }), true }

    const m = path.match(/^\/sessions\/([^/]+)(\/(messages|act|read|archive))?$/)
    const s = m && getSession(user.id, m[1])
    if (!m || !s) return json(res, 404, { error: '대화를 찾지 못했어요.' }), true
    if (req.method === 'GET' && !m[3]) {
      const ownIds = new Set(ownWork(s).map((event) => event.id))
      const work = requestWork(s).map((event) => ownIds.has(event.id) ? event : {
        ...event, cardId: undefined, messageId: undefined, sourceId: undefined,
        label: user.role === 'requester' ? requesterLabels[event.kind] ?? event.label : event.label,
      })
      return json(res, 200, { ...summary(s), messages: s.messages, work }), true
    }
    if (req.method === 'POST' && m[3] === 'read') { setNotice(s); return json(res, 200, summary(s)), true }
    const body = await readBody(req)
    // 보관은 대화 내용을 그대로 두고 표시만 바꿈. updatedAt은 건드리지 않아 목록 순서가 유지됨
    if (req.method === 'POST' && m[3] === 'archive') { s.archived = body.archived !== false; save(); return json(res, 200, summary(s)), true }
    if (req.method === 'POST' && m[3] === 'messages') {
      const text = String(body.text ?? '').trim().slice(0, 2000)
      if (!text) return json(res, 400, { error: '보낼 말이 없어요.' }), true
      await stream(res, s.id, async (emit) => {
        emit({ type: 'message', message: addMessage(s, { role: 'user', text, cards: [] }) })
        await runTurn(user, s, text, emit)
      })
      return true
    }
    if (req.method === 'POST' && m[3] === 'act') {
      await stream(res, s.id, (emit) => act(user, s, String(body.cardId), String(body.action), body.payload, emit).then(() => { syncPending(s); emit({ type: 'session', session: summary(s) }) }))
      return true
    }
    return json(res, 405, { error: '지원하지 않는 요청이에요.' }), true
  } catch (e) {
    if (!res.headersSent) json(res, 500, { error: e instanceof Error ? e.message : String(e) })
    return true
  }
}
