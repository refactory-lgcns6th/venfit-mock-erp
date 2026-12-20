import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { ChatMessage, Role, Session, SessionSummary, StreamEvent } from '../../shared/contract'
import { ChatScreen } from '../components/ChatScreen'
import type { SidebarProps } from '../components/Sidebar'
import { NextStep } from '../components/ui'
import { api, stamp } from './api'
import { CardView, panelFor, type PanelRef } from './cards'
import { FlowText } from './FlowText'
import { StageBar, TraceSummary, WorkLive, type LiveStep } from './Work'

type Props = {
  id: string
  role?: Role
  sidebar: SidebarProps
  stampFromList?: string // 사이드바 목록의 updatedAt. 바뀌면 다른 계정·업체 회신 변화로 보고 다시 불러옴
  takePending: (id: string) => string | undefined // 첫 화면에서 넘어온 첫 문장
  onSummary: (s: SessionSummary) => void
  onBusy: (busy: boolean) => void // 사이드바에 '일하는 중' 표시
  refresh: () => void // 사이드바 세션 목록 다시 불러오기
}

let seq = 0
const local = (role: ChatMessage['role'], text: string, mascot?: ChatMessage['mascot']): ChatMessage =>
  ({ id: `local-${role}-${++seq}`, role, text, cards: [], mascot, at: new Date().toISOString() })


export function Conversation({ id, role, sidebar, stampFromList, takePending, onSummary, onBusy, refresh }: Props) {
  const [session, setSession] = useState<Session | null>(null)
  const [busy, setBusy] = useState(false)
  const [steps, setSteps] = useState<LiveStep[]>([]) // 이번 답을 만드는 동안 받은 진행 문구와 받은 시각
  const [panel, setPanel] = useState<PanelRef | null>(null)
  const [showWork, setShowWork] = useState(false)
  const end = useRef<HTMLDivElement>(null)
  const busyRef = useRef(false)
  const abort = useRef<AbortController | null>(null)
  const fresh = useRef(new Set<string>()) // 이 화면에서 방금 도착한 답: 글자를 흘려 보여 줌
  const [flowed, setFlowed] = useState<Set<string>>(new Set())

  // 맨 아래에 붙어 있기: 아래를 보고 있으면(위로 올려 읽는 중이 아니면) 대화 열이 자랄 때마다 바로 맨 아래로.
  // 부드러운 스크롤은 내용이 계속 자라면 중간에 멈춰 작업 표시가 입력창 밑에 걸치므로 쓰지 않음
  const stick = useRef(true)
  const scroller = () => end.current?.closest('.thread') as HTMLElement | null
  const toBottom = () => { const el = scroller(); if (el) el.scrollTop = el.scrollHeight }
  useEffect(() => {
    const el = scroller()
    const col = el?.firstElementChild
    if (!el || !col) return
    // 따라가기는 사용자가 직접 위로 많이(80px 넘게) 올릴 때만 풀림. 내용이 줄거나 늘며 생기는 스크롤 이벤트로는 풀리지 않음
    const near = () => el.scrollHeight - el.scrollTop - el.clientHeight < 80
    let last = { top: el.scrollTop, height: el.scrollHeight }
    const onScroll = () => {
      const userUp = el.scrollTop < last.top && el.scrollHeight === last.height
      if (near()) stick.current = true
      else if (userUp) stick.current = false
      last = { top: el.scrollTop, height: el.scrollHeight }
    }
    const ro = new ResizeObserver(() => { if (stick.current) toBottom() })
    el.addEventListener('scroll', onScroll, { passive: true })
    ro.observe(col)
    ro.observe(el) // 답이 끝나 추천 문장 줄이 생기면 대화 창이 줄어듦. 그때도 마지막 줄이 가려지지 않게
    return () => { el.removeEventListener('scroll', onScroll); ro.disconnect() }
  }, [])
  const append = (m: ChatMessage) => setSession((s) => s && { ...s, messages: [...s.messages, m] })
  const fail = (text: string) => append(local('assistant', text, 'error'))

  const onEvent = (e: StreamEvent) => {
    if (e.type === 'status') setSteps((s) => (s[s.length - 1]?.text === e.text ? s : [...s, { text: e.text, at: Date.now(), visual: e.visual }]))
    else if (e.type === 'error') fail(e.text)
    else if (e.type === 'message') {
      // 답이 도착하면 기다리는 동안 위를 보고 있었어도 다시 맨 아래를 따라가며 생성되는 모습을 보여 줌
      if (e.message.role === 'assistant') { fresh.current.add(e.message.id); stick.current = true }
      setSession((s) => {
        if (!s) return s
        // 서버가 사용자 말을 되돌려 주면 먼저 붙여 둔 말풍선과 바꿈
        const i = e.message.role === 'user' ? s.messages.findIndex((m) => m.id.startsWith('local-user') && m.text === e.message.text) : -1
        const messages = i < 0 ? [...s.messages, e.message] : s.messages.map((m, j) => (j === i ? e.message : m))
        return { ...s, messages }
      })
    } else if (e.type === 'card') {
      setSession((s) => s && {
        ...s,
        messages: s.messages.map((m) => (m.id !== e.messageId ? m : { ...m, cards: m.cards.map((c) => (c.id === e.card.id ? e.card : c)) })),
      })
    } else if (e.type === 'session') {
      setSession((s) => s && { ...s, ...e.session })
      onSummary(e.session)
    }
  }

  const run = async (go: (signal: AbortSignal) => Promise<void>) => {
    busyRef.current = true
    setBusy(true)
    onBusy(true)
    setSteps([{ text: '요청을 읽는 중', at: Date.now() }])
    const ctl = new AbortController()
    abort.current = ctl
    try { await go(ctl.signal); setSession(await api.session(id)) } catch (err) {
      if (ctl.signal.aborted) append(local('event', '기다리기를 멈췄어요 · 이미 시작한 일은 끝나면 여기에 나타나요'))
      else fail((err as Error).message)
    }
    abort.current = null
    busyRef.current = false
    setBusy(false)
    onBusy(false)
  }
  // 멈추기: 이 화면이 답을 기다리는 것만 그만둠(서버가 하던 일은 끝까지 가고, 목록 폴링으로 다시 불러옴)
  const stop = () => abort.current?.abort()

  const send = (text: string) => {
    if (busyRef.current || !text.trim()) return
    stick.current = true // 보내면 다시 맨 아래를 따라감
    append(local('user', text))
    run((signal) => api.send(id, text, onEvent, signal))
  }
  const act = (cardId: string, action: string, payload?: unknown) => {
    if (busyRef.current) return
    stick.current = true
    run((signal) => api.act(id, { cardId, action, payload }, onEvent, signal))
  }

  // 열어 본 세션은 알림을 지우고 사이드바에도 바로 반영
  const markRead = (s: Session, always = false) => {
    if (always || s.notice) api.read(id).then(refresh).catch(() => {})
  }

  // 보고 있는 대화에 알림(승인 대기 등)이 붙으면 바로 읽음 처리. 다른 앱을 보던 중이면 이 창으로 돌아올 때 처리
  useEffect(() => {
    if (!session?.notice) return
    const read = () => { markRead(session); setSession((x) => x && { ...x, notice: undefined, noticeText: undefined }) }
    if (document.hasFocus()) { read(); return }
    addEventListener('focus', read, { once: true })
    return () => removeEventListener('focus', read)
  }, [session?.notice, session?.noticeText])

  // 처음 열 때: 불러오고, 알림 지우고, 첫 화면에서 넘어온 문장이 있으면 보냄
  useEffect(() => {
    let live = true
    api.session(id).then((s) => {
      if (!live) return
      setSession(s)
      markRead(s, true)
      const first = takePending(id)
      if (first) send(first)
    }).catch((e: Error) => live && setSession({ id, title: '', updatedAt: '', messages: [local('assistant', e.message, 'error')] }))
    return () => { live = false; abort.current?.abort(); onBusy(false) }
  }, [id])

  // 폴링으로 목록의 updatedAt이 바뀌었는데 지금 보내는 중이 아니면 다시 불러옴
  useEffect(() => {
    if (!session || !stampFromList || busyRef.current || stampFromList === session.updatedAt) return
    let live = true
    api.session(id).then((s) => { if (live && !busyRef.current) { setSession(s); markRead(s) } }).catch(() => {})
    return () => { live = false }
  }, [stampFromList])

  const count = session?.messages.length ?? 0
  // 세션을 열면 스크롤 없이 바로 마지막 대화에서 시작
  useLayoutEffect(() => { if (stick.current) toBottom() }, [count, busy])

  const msgs = session?.messages ?? []
  const last = [...msgs].reverse().find((m) => m.role === 'assistant' && !m.id.startsWith('local-'))
  const chips = busy ? [] : last?.chips ?? []
  const predictions = [...new Set([...(last?.chips ?? []), ...(last?.next?.actions ?? [])])]

  const panelCard = panel && msgs.flatMap((m) => m.cards).find((c) => c.id === panel.cardId)
  const panelSpec = panel ? panelFor(panelCard ?? undefined, panel.key) : null
  const jumpTo = (id: string) => {
    const target = document.getElementById(id)
    stick.current = false
    if (matchMedia('(max-width: 760px)').matches) setShowWork(false)
    target?.focus({ preventScroll: true })
    target?.scrollIntoView({ block: 'center' })
  }
  const workPanel = {
    title: '업무 기록',
    body: session?.work?.length ? <ol className="work-records">
      {session.work.map((event) => {
        const target = event.cardId ? `card-${event.cardId}` : event.messageId ? `message-${event.messageId}` : undefined
        return <li key={event.id}>
          <time dateTime={event.at}>{stamp(event.at)}</time>
          {target ? <button type="button" className="link" onClick={() => jumpTo(target)}>{event.label}</button> : <span>{event.label}</span>}
        </li>
      })}
    </ol> : <p>아직 기록된 업무가 없어요.</p>,
  }

  return (
    <ChatScreen
      sidebar={sidebar}
      header={<><h1>{session?.title || '새 대화'}</h1>{session?.prKey && <span className="mono muted">{session.prKey}</span>}</>}
      stages={session?.stage ? <StageBar key={id} stage={session.stage} live={busy} held={!!session.hold} /> : undefined}
      note={role === 'requester' ? '등록 버튼을 누르기 전에는 ERP에 아무것도 올라가지 않아요.' : '메일 발송과 ERP 기록은 승인한 뒤에만 실행돼요.'}
      chips={chips}
      predictions={predictions}
      working={busy}
      placeholder={busy ? '벤핏이 일하는 동안에도 다음 요청을 쓸 수 있어요' : undefined}
      composerDisabled={busy || !session}
      onSend={send}
      onStop={busy ? stop : undefined}
      panel={showWork ? workPanel : panelSpec}
      onClosePanel={() => { setShowWork(false); setPanel(null) }}
      // 패널 단추: 닫혀 있으면 업무 기록을 엶. 카드의 근거·전문 보기는 같은 자리에 그 카드 상세를 띄움
      onTogglePanel={session ? () => { if (showWork || panelSpec) { setShowWork(false); setPanel(null) } else setShowWork(true) } : undefined}
    >
      {session?.recommendation?.status === 'pending' && !msgs.length && <div className="msg-event" role="status">업체 추천을 준비하고 있어요</div>}
      {msgs.map((m) => {
        if (m.role === 'user') return <div key={m.id} className="msg-user enter">{m.text}</div>
        if (m.role === 'event') return <div key={m.id} id={`message-${m.id}`} tabIndex={-1} className="msg-event enter">{m.text}</div>
        const isFresh = fresh.current.has(m.id)
        const flowing = isFresh && !flowed.has(m.id)
        const lead = isFresh
          ? <FlowText text={m.text} onDone={() => setFlowed((f) => new Set(f).add(m.id))} />
          : m.text
        return (
          <div key={m.id} id={`message-${m.id}`} tabIndex={-1} className={`msg-ai enter${m.mascot === 'error' ? ' error' : ''}`}>
            <span className="ai-mark" data-m={m.mascot} aria-hidden="true" />
            <div className="ai-body">
              {m.trace && m.cards.length > 0 && <TraceSummary trace={m.trace} took={m.took} />}
              {m.text && <p>{lead}</p>}
              {!flowing && (
                <>
                  {m.cards.map((c) => <div key={c.id} id={`card-${c.id}`} tabIndex={-1}><CardView card={c} busy={busy} held={!!session?.hold} panel={panel} onAct={act} onSend={send} onPanel={(p) => { setShowWork(false); setPanel(p) }} /></div>)}
                  {m.next && m.next.actions.length > 0 && <NextStep question={m.next.question} actions={m.next.actions} busy={busy} onSend={send} />}
                </>
              )}
            </div>
          </div>
        )
      })}
      <div ref={end} aria-live="polite">
        {busy && <WorkLive steps={steps} />}
      </div>
    </ChatScreen>
  )
}
