import type { Card } from '../shared/contract.ts'
import { BUYER } from './accounts.ts'
import { tools } from './agent.ts'
import { addMessage, createSession, save, sessionsOf, type StoredSession } from './store.ts'
import { vdf } from './vdf.ts'

const running = new Set<string>()

export function queueRecommendation(prKey: string, title = '') {
  const existing = sessionsOf(BUYER.id).find((session) => session.prKey === prKey && session.recommendation)
  if (existing) return existing
  const session = createSession(BUYER.id, [prKey, title].filter(Boolean).join(' '))
  session.prKey = prKey
  session.context.requestKey = prKey
  session.recommendation = { status: 'pending' }
  save()
  void recommend(session)
  return session
}

export function resumeRecommendations() {
  for (const session of sessionsOf(BUYER.id)) {
    if (session.recommendation?.status === 'pending' && session.prKey) void recommend(session)
  }
}

async function recommend(session: StoredSession) {
  const key = session.prKey!
  if (running.has(key)) return
  running.add(key)
  try {
    const pr = await vdf.pr(BUYER, key)
    const lines = pr.lines.filter((line) => line.requested > 0)
    const cards: Card[] = []
    const missing: string[] = []
    const ready: string[] = []
    for (const line of lines) {
      const lineCards: Card[] = []
      try {
        await tools.recommend_vendors.run({ request_key: key, line_no: line.line_no }, { user: BUYER, s: session, cards: lineCards, emit: () => {} })
        if (lineCards.some((card) => card.type === 'vendors' && card.rows.length)) { cards.push(...lineCards); ready.push(`품목행 ${line.line_no} ${line.item_name}`) }
        else missing.push(`${line.line_no}행 ${line.item_name}`)
      } catch {
        missing.push(`${line.line_no}행 ${line.item_name}`)
      }
    }
    const detail = missing.length ? ` 확인 필요 품목: ${missing.join(', ')}.` : ''
    const count = new Set(cards.flatMap((card) => card.type === 'vendors' ? card.rows.map((row) => row.code) : [])).size
    if (!count) throw new Error(`추천할 업체 후보를 확인하지 못했어요.${detail}`)
    session.recommendation = { status: 'ready', count }
    // 추천은 모델을 거치지 않으므로 첫 대화 때 모델이 알게 메모를 남김
    ;((session.context as any).notes ??= []).push(`[알림] ${key} 업체 추천을 미리 준비해 카드로 보여 줬어요: ${ready.join(', ')}.${detail}`)
    addMessage(session, { role: 'assistant', text: `${key} 업체 추천을 준비했어요.${detail}`, mascot: 'completed', cards })
  } catch (error) {
    session.recommendation = { status: 'failed' }
    addMessage(session, { role: 'assistant', text: `업체 추천 확인 필요 · ${error instanceof Error ? error.message : '추천 결과를 확인하지 못했어요.'}`, mascot: 'needs-review', cards: [] })
  } finally {
    running.delete(key)
  }
}
