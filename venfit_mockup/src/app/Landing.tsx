import { useEffect, useId, useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { flushSync } from 'react-dom'
import type { Card } from '../../shared/contract'
import { CardView, panelFor, type PanelRef } from './cards'
import { MASCOT } from './intro-svg'
import { flowMode, savedMode, type Mode } from './mode'
import { KV } from '../components/ui'
import { IconMoon, IconSun } from '../components/Icons'
import '../styles/landing.css'

const steps = [
  {
    title: '추천 업체와 근거 확인',
    problem: '구매 담당자는 기존 거래처의 공급 이력과 신규 후보의 자료를 따로 찾아봐요. 확인한 사실과 아직 물어봐야 할 조건을 따로 정리해야 해요.',
    text: '벤핏은 품목별 공급사 후보와 추천에 사용한 근거를 함께 보여줘요. 확인이 필요한 납기나 인증 조건은 해당 항목에 표시해요.',
  },
  {
    title: '견적요청 메일 검토',
    problem: '품목과 수량은 구매요청서에 있고, 수신자와 발송 이력은 공급사별 발송 건에 있어요. 메일을 작성할 때 두 정보를 오가며 확인해요.',
    text: '벤핏은 요청 품목과 회신 기한을 담아 업체별 메일 초안을 준비해요. 구매 담당자는 수신자와 본문을 확인하고 발송을 승인해요.',
  },
  {
    title: '같은 수량으로 견적 비교',
    problem: '공급사마다 단가, 납기, 최소주문수량을 쓰는 방식이 달라요. 단가만 보고 고르면 요청량보다 많이 주문해야 하거나 납기가 늦을 수 있어요.',
    text: '벤핏은 같은 요청 수량을 기준으로 견적을 나란히 보여줘요. 수량을 충족하는 업체만 골라 보거나, 비교표에서 회신 원본을 열 수 있어요.',
  },
  {
    title: '업체별 최종 견적을 ERP로 전송',
    problem: '업체마다 최종 견적을 찾아 수량과 단가를 ERP에 옮기고, 제대로 접수됐는지 하나씩 확인해요.',
    text: '구매 담당자가 업체를 선정하면서 ERP 전송을 승인해요. 벤핏은 선정 결과를 보관하고, 전송 대상 업체마다 최종 유효 견적 한 건을 ERP로 보내요.',
  },
]

function useReducedMotion() {
  const [reduced, setReduced] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  useEffect(() => {
    const media = window.matchMedia('(prefers-reduced-motion: reduce)')
    const update = () => setReduced(media.matches)
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [])
  return reduced
}

type ScriptMessage = { text: string; kind?: 'user' | 'assistant' | 'draft' | 'action'; stage?: string }
const scriptKind = (message: ScriptMessage, index: number) => message.kind ?? (index % 2 === 0 ? 'user' : 'assistant')

function useScriptedChat(messages: readonly ScriptMessage[], { reduced, paused = false, repeat = false }: {
  reduced: boolean; paused?: boolean; repeat?: boolean
}) {
  const [step, setStep] = useState(0)
  const [typed, setTyped] = useState(0)
  const current = messages[step]
  const kind = current && scriptKind(current, step)
  const typing = !reduced && (kind === 'user' || kind === 'draft')
  const characters = typing ? Array.from(current.text) : []
  const draft = characters.slice(0, typed).join('')
  const typingMore = typing && typed < characters.length

  useEffect(() => {
    if (reduced || paused || (!current && !repeat)) return
    const delay = !current ? 5500 : typingMore ? (typed === 0 ? 450 : 37) : typing ? 320 : kind === 'action' ? 850 : 560
    const timer = window.setTimeout(() => {
      if (typingMore) {
        setTyped(typed + 1)
        return
      }
      setTyped(0)
      setStep(current ? step + 1 : 0)
    }, delay)
    return () => window.clearTimeout(timer)
  }, [current, paused, reduced, repeat, step, typed, typing, typingMore])

  return {
    shown: reduced ? messages.length : step,
    complete: reduced || step >= messages.length,
    waiting: !reduced && kind === 'assistant' && messages[step - 1]?.kind !== 'assistant',
    draft,
    typing,
  }
}

function ScriptMessages({ messages, shown }: { messages: readonly ScriptMessage[]; shown: number }) {
  return messages.slice(0, shown).map((message, index) => {
    const { text } = message
    const kind = scriptKind(message, index)
    if (kind === 'draft') return null
    if (kind === 'action') return <p className="msg-event" key={text}>{text}</p>
    if (kind === 'user') return <p className="msg-user" key={text}><span className="sr">사용자 </span>{text}</p>
    return (
      <div className="msg-ai" key={text}>
        <span className="ai-mark" data-m="idle" aria-hidden="true" />
        <div className="ai-body"><p><span className="sr">벤핏 </span>{text}</p></div>
      </div>
    )
  })
}

// 조직 README의 demo.gif에 실제로 표시된 말풍선과 조작만 순서대로 재생한다.
const heroDialogue: ScriptMessage[] = [
  { kind: 'user', stage: '글라스 리프트 핀 요청', text: 'TFE 증착기 A 정기 교체용으로 글라스 리프트 핀 20개 필요해요. 12월 24일까지 받아야 해요.' },
  { kind: 'assistant', stage: '글라스 리프트 핀 요청', text: 'ERP에서 글라스 리프트 핀 품목(MAT-100110)을 1건 찾았어요. 이 품목은 CVD 서셉터용으로 등록돼 있어서 TFE 증착기 A에 맞는지 확인이 필요해요.\n\nTFE 증착기 A에 MAT-100110 규격을 써도 되나요?' },
  { kind: 'draft', stage: '글라스 리프트 핀 요청', text: '네, 그 규격 맞아요' },
  { kind: 'assistant', stage: 'PR-1044 업체 추천', text: '세 곳에 보낼 견적요청 메일 초안은 회신 기한만 정해지면 바로 만들 수 있어요. 희망 입고일이 12월 24일이고 기존 거래처 납기가 10~12일이라서, 회신 기한은 짧게 잡는 게 좋아요.\n\n회신 기한을 언제로 할까요?' },
  { kind: 'action', stage: 'PR-1044 업체 추천', text: '회신 기한 12월 14일 (월) 18:00으로 초안 작성' },
  { kind: 'assistant', stage: 'PR-1044 업체 추천', text: '유니진공, 진공그립텍, 세라원테크에 보낼 견적요청 메일 초안 3건을 만들었어요. 회신 기한은 12월 14일 (월) 18:00이에요. 메일은 업체마다 카드에서 승인해야 발송돼요. 세라원테크는 신규 업체라서 납기 대응을 회신에서 꼭 확인해야 해요.' },
  { kind: 'user', stage: 'PR-1044 견적 비교', text: 'ERP로 보낼 최종 견적 묶음 만들어 줘' },
  { kind: 'assistant', stage: 'PR-1044 견적 비교', text: 'ERP 전송 묶음 승인 카드를 만들었어요. 1순위는 유니진공, 2순위는 진공그립텍이에요. 세라원테크는 ERP에 등록되지 않은 업체라 묶음에서 빠졌어요. 카드에서 승인하면 ERP로 보내요.' },
  { kind: 'action', stage: 'PR-1044 견적 비교', text: '승인함' },
  { kind: 'assistant', stage: 'PR-1044 견적 비교', text: 'VDF ERP에 보냈어요.' },
  { kind: 'assistant', stage: 'PR-1044 견적 비교', text: 'PR-1044 견적 묶음을 ERP로 보냈고, 접수번호는 QH-20261211-001이에요. 이번 건은 여기서 마무리됐어요. 수고하셨어요.\n\n다른 구매요청도 이어서 볼까요?' },
]

const requestHeroDialogue = heroDialogue.slice(0, 3)

export function HeroChatDemo({ requestOnly = false }: { requestOnly?: boolean }) {
  const messages = requestOnly ? requestHeroDialogue : heroDialogue
  const reduced = useReducedMotion()
  const [paused, setPaused] = useState(false)
  const [visible, setVisible] = useState(false)
  const stage = useRef<HTMLDivElement>(null)
  const thread = useRef<HTMLDivElement>(null)
  const { shown, waiting, draft, typing } = useScriptedChat(messages, { reduced, paused: paused || !visible, repeat: true })
  const stageTitle = messages[Math.min(shown, messages.length - 1)].stage

  useEffect(() => {
    const element = stage.current
    if (!element) return
    const observer = new IntersectionObserver(([entry]) => setVisible(entry.isIntersecting), { threshold: 0.2 })
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  useLayoutEffect(() => {
    const element = thread.current
    if (element && !reduced) element.scrollTop = element.scrollHeight
  }, [reduced, shown, waiting])

  return (
    <div className="landing-hero-stage" ref={stage}>
      <div className="landing-hero-frame">
        <section className="landing-hero-media landing-hero-chat" aria-label={requestOnly ? '벤핏 구매요청 채팅 시연' : '벤핏 견적 비교 채팅 시연'}>
          <aside className="landing-hero-chat-sidebar" aria-label="시연 대화 목록">
            <b><img src="/brand/logo/venfit-favicon-32.svg" width="24" height="24" alt="" />Ven:Fit</b>
            <span>구매 브리핑</span>
            <strong>{stageTitle}</strong>
          </aside>
          <div className="landing-hero-chat-main">
            <div className="landing-hero-chat-bar">
              <b>{stageTitle}</b>
              {!reduced && <button className="landing-hero-chat-toggle" type="button"
                aria-label={paused ? '채팅 시연 재개' : '채팅 시연 일시 정지'} onClick={() => setPaused(!paused)}>
                <span aria-hidden="true">{paused ? '▶' : 'Ⅱ'}</span>
              </button>}
            </div>
            <div className="landing-chat-thread landing-hero-chat-thread" ref={thread} tabIndex={0} aria-label="시연 대화">
              <ScriptMessages messages={messages} shown={shown} />
              {waiting && <p className="landing-hero-chat-waiting">요청을 읽는 중</p>}
            </div>
            <div className="landing-hero-chat-dock">
              <div className="landing-story-composer landing-script-composer" data-typing={typing}>
                <textarea aria-label="시연 중인 채팅 입력창" rows={2} readOnly value={draft} placeholder="벤핏에게 쓰기" />
                <span aria-hidden="true">↑</span>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  )
}

export function LandingModeToggle({ mode, label, onSelect }: {
  mode: Mode; label: string; onSelect: (value: Mode, from: HTMLElement) => void
}) {
  const dark = mode === 'team dark'
  return (
    <button className="landing-mode-toggle" type="button" role="switch" aria-label={label} aria-checked={dark}
      title={dark ? '기본 모드로 전환' : '다크 모드로 전환'}
      onClick={(event) => onSelect(dark ? '' : 'team dark', event.currentTarget)}>
      <span className="landing-mode-toggle-track" aria-hidden="true"><IconSun /><IconMoon /></span>
    </button>
  )
}

export function LandingContact() {
  const dialog = useRef<HTMLDialogElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  const title = useId()

  return (
    <div className="landing-contact-rail landing-wrap">
      <button className="landing-contact-button" type="button" ref={trigger} aria-haspopup="dialog"
        onClick={() => dialog.current?.showModal()}>문의하기</button>
      <dialog className="landing-source landing-contact-dialog" ref={dialog} aria-labelledby={title}
        onClose={() => trigger.current?.focus({ preventScroll: true })}>
        <div className="landing-source-head">
          <h4 id={title}>벤핏 도입 문의</h4>
          <button type="button" onClick={() => dialog.current?.close()}>닫기</button>
        </div>
        <div className="landing-source-body">
          <p>문의 채널을 준비 중이에요. 도입 상담에서는 사용 중인 ERP와 설치 환경을 확인해요.</p>
        </div>
      </dialog>
    </div>
  )
}

const sampleQuote: Extract<Card, { type: 'table' }> = {
  id: 'landing-quote',
  type: 'table',
  title: '공급사 회신 비교',
  meta: '글라스 리프트 핀 20 EA',
  columns: ['업체', '단가', '납기', '최소주문수량'],
  rows: [
    { cells: ['공급사 A', '98,000원', '1월 23일', '10 EA'], source: { title: '공급사 A 예시 회신', lines: ['글라스 리프트 핀 20 EA 공급 가능', '단가 98,000원 (부가세 별도)', '1월 23일 납품 예정, 최소 주문 10 EA'] } },
    { cells: ['공급사 B', '101,000원', '1월 27일', '30 EA'], source: { title: '공급사 B 예시 회신', lines: ['최소 주문 30 EA', '단가 101,000원 (부가세 별도)', '1월 27일 납품 예정'] } },
  ],
  notes: ['공급사 B는 요청 수량보다 최소주문수량이 많아요.'],
}

const previewCards: Record<number, Card> = {
  0: { id: 'landing-vendors', type: 'vendors', title: '품목별 공급사 추천', columns: ['확인 내용'], actions: [], rows: [
    { code: 'A', name: '공급사 A', sub: '기존 거래처', verdict: 'ok', cells: ['품목 공급 이력 확인'], selectable: false, selected: false, evidence: [{ title: '공급 이력', verdict: 'ok', source: 'VDF 예시 ERP 단가표' }] },
    { code: 'B', name: '공급사 B', sub: '신규 후보', verdict: 'unknown', cells: ['납기 확인 필요'], selectable: false, selected: false, evidence: [{ title: '납기', verdict: 'unknown', source: '공급사 회신으로 확인' }] },
  ] },
  1: { id: 'landing-mail', type: 'mail', title: '공급사 A 견적요청 메일 초안', vendor: '공급사 A', to: 'sales@supplier-a.example', subject: '[VDF] 글라스 리프트 핀 견적 요청', body: '글라스 리프트 핀 20 EA의 견적을 요청해요.\n희망 입고일은 1월 24일이에요. 단가, 납기, 최소주문수량을 회신해 주세요.', version: 1, kind: 'rfq', status: 'draft', actions: [] },
  3: { id: 'landing-receipt', type: 'result', title: 'ERP 전송 결과', tone: 'ok', rows: [
    { label: '품목', value: '글라스 리프트 핀 20 EA' }, { label: '공급사 A', value: '단가 98,000원' },
    { label: '공급사 B', value: '단가 101,000원' }, { label: '접수 상태', value: '두 업체의 견적 접수 완료' },
  ], note: '가상 접수 결과예요. 발주는 ERP에서 확정해요.' },
}

type QuoteFilter = { eligible: boolean; setEligible: (value: boolean) => void }

function CardPreview({ card, filter }: { card: Card; filter?: QuoteFilter }) {
  const [panel, setPanel] = useState<PanelRef | null>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const sourceTitle = useId()
  const sourceTrigger = useRef<HTMLElement | null>(null)
  const filterId = useId()
  const quote = filter?.eligible
    ? { ...sampleQuote, rows: sampleQuote.rows.slice(0, 1), notes: ['요청 수량 20 EA를 충족하는 견적 1건'] }
    : card
  const source = panel && panelFor(quote, panel.key, ' / ')

  useLayoutEffect(() => {
    if (source && dialog.current && !dialog.current.open) dialog.current.showModal()
  }, [source])

  const openSource = (next: PanelRef | null) => {
    sourceTrigger.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
    setPanel(next)
  }

  return (
    <div className="landing-quote">
      {filter && <label className="landing-filter" htmlFor={filterId}>
        <input id={filterId} type="checkbox" checked={filter.eligible} onChange={(event) => filter.setEligible(event.target.checked)} />
        요청 수량 충족 업체만 보기
      </label>}
      <div className={filter ? 'landing-quote-desktop' : undefined}>
        <CardView card={quote} busy={false} panel={panel} onAct={() => {}} onSend={() => {}} onPanel={openSource} />
      </div>
      {filter && quote.type === 'table' && (
        <div className="landing-quote-mobile">
          <h4>{quote.title}</h4>
          <ul aria-label="공급사별 견적">
            {quote.rows.map(({ cells }, index) => (
              <li key={cells[0]}>
                <h5>{cells[0]}</h5>
                <KV rows={quote.columns.slice(1).map((column, columnIndex) => [column, cells[columnIndex + 1]])} />
                <button className="landing-secondary" type="button" onClick={() => openSource({ cardId: quote.id, key: String(index) })}>{cells[0]} 원본 보기</button>
              </li>
            ))}
          </ul>
          {quote.notes?.map((note) => <p key={note}>{note}</p>)}
        </div>
      )}
      {source && (
        <dialog className="landing-source" ref={dialog} aria-labelledby={sourceTitle} onClose={() => {
          setPanel(null)
          sourceTrigger.current?.focus({ preventScroll: true })
        }}>
          <div className="landing-source-head"><h4 id={sourceTitle}>{source.title}</h4><button type="button" onClick={() => dialog.current?.close()}>닫기</button></div>
          <div className="landing-source-body">{source.body}</div>
        </dialog>
      )}
    </div>
  )
}

const dialogue = [
  { role: 'user', text: '글라스 리프트 핀 20개 필요해요' },
  { role: 'assistant', text: '핀의 지름과 길이, 언제까지 필요한지 알려주세요.' },
  { role: 'user', text: '지름 6mm, 길이 120mm예요. 1월 24일까지 필요해요.' },
  { role: 'review', text: 'ERP에서 일치하는 품목을 찾았어요. 아래 내용으로 등록할 수 있어요.' },
  { role: 'result', text: '구매요청을 ERP에 등록했어요.' },
] as const

const requestSteps = [
  {
    title: '빠진 조건을 채팅에서 바로 확인해요',
    text: '현장에서 쓰는 품목명과 수량을 적으면 벤핏이 빠진 규격과 희망 입고일을 물어요. 답변은 같은 요청에 모여요.',
  },
  {
    title: 'ERP에서 찾은 품목을 카드로 확인해요',
    text: '벤핏이 답변에 나온 규격으로 ERP 품목을 찾아요. 요청자는 품목코드와 주문 단위를 채팅의 확인 카드에서 검토해요.',
  },
  {
    title: '확인한 내용으로 ERP에 등록해요',
    text: '요청자가 등록을 누르면 벤핏이 확인한 품목코드, 수량, 희망 입고일을 ERP에 전송해요. 발급된 구매요청 번호와 접수 상태는 채팅에 남아요.',
  },
]

type StoryStep = { title: string; text: string; problem?: string; context?: string }

const story: StoryStep[] = [
  ...requestSteps.map((step) => ({ ...step, context: '요청 부서' })),
  ...steps.map((step) => ({ ...step, context: '구매팀' })),
]

const problemSteps = [
  {
    title: '현장에선 급한데, ERP 칸은 아직 비어 있어요',
    text: '현장에선 익숙한 이름으로 부품을 요청해요. 규격이나 희망 입고일이 빠져 있으면 담당자가 다시 묻고, 답이 올 때까지 등록을 미뤄요.',
    screenTitle: '현장 메신저',
  },
  {
    title: '현장에서 부르는 이름과 ERP 자재명이 달라요',
    text: '‘리프트 핀’으로 찾으면 모양이 비슷한 품목이 여럿 나와요. 현장이 알려준 지름과 길이를 자재 목록과 맞춰 봐야 정확한 코드를 고를 수 있어요.',
    screenTitle: 'ERP 품목 검색',
  },
  {
    title: '조건을 다 확인해도, 입력은 이제부터예요',
    text: '자재코드는 ERP 목록에, 수량과 입고일은 메신저에 있어요. 창을 번갈아 열어 각 값을 구매요청서에 옮겨야 해요.',
    screenTitle: 'ERP 구매요청 양식',
  },
]
const quoteProblemSteps: StoryStep[] = [
  {
    title: '회신은 왔는데, 조건은 다른 곳에 있어요',
    text: '한 업체는 메일 본문에 단가를 적고, 다른 업체는 PDF에 납기와 최소주문수량을 담아 보내요. 회신을 다 받아도 받은편지함과 첨부파일을 다시 열어야 해요.',
  },
  {
    title: '견적이 다 와도, 바로 고를 수는 없어요',
    text: '엑셀에 단가와 납기, 최소주문수량을 나란히 적어요. 20개만 필요한데 30개부터 주문할 수 있다면 단가가 아무리 낮아도 발주 조건이 맞지 않아요.',
  },
]

const purchaseProblems = [
  ...problemSteps.map((step) => ({ ...step, context: '구매요청' })),
  ...quoteProblemSteps.map((step) => ({ ...step, context: '견적 비교' })),
]

const itemReview: Extract<Card, { type: 'erp_item' }> = {
  id: 'landing-item-review',
  type: 'erp_item',
  title: 'ERP 품목 확인',
  rows: [
    { label: '품목코드', value: 'MAT-100110' },
    { label: '규격', value: '지름 6mm, 길이 120mm' },
    { label: '수량', value: '20 EA' },
    { label: '희망 입고일', value: '1월 24일' },
  ],
  actions: [{ id: 'register', label: '등록', kind: 'primary' }],
}
const requestReceipt: Card = {
  id: 'landing-request-receipt',
  type: 'result',
  title: '가상 ERP 접수 결과',
  tone: 'ok',
  rows: [
    { label: '구매요청 번호', value: 'PR-EX01' },
    { label: '진행 상태', value: '등록 완료' },
  ],
}

function RequestScreen({ phase }: { phase: number }) {
  const [user, assistant] = dialogue.slice(phase * 2, phase * 2 + 2)
  const reply = assistant ?? user
  const card = phase === 1 ? itemReview : phase === 2 ? requestReceipt : null
  const mascot = phase === 1 ? 'awaiting-approval' : phase === 2 ? 'completed' : 'idle'

  return (
    <>
      {phase < 2
        ? <p className="msg-user"><span className="sr">요청자 </span>{user.text}</p>
        : <p className="msg-event">요청자가 등록을 눌렀어요.</p>}
      <div className="msg-ai">
        <span className="ai-mark" data-m={mascot} aria-hidden="true" />
        <div className="ai-body">
          <p><span className="sr">벤핏 </span>{reply.text}</p>
          {card && <CardView card={card} busy panel={null} onAct={() => {}} onSend={() => {}} onPanel={() => {}} />}
        </div>
      </div>
    </>
  )
}

function StoryScreen({ index, filter }: { index: number; filter: QuoteFilter }) {
  const buyingStep = index - requestSteps.length
  const isRequest = buyingStep < 0
  const card = buyingStep === 2 ? sampleQuote : previewCards[buyingStep]
  return (
    <div className="landing-screen landing-story-screen" role="region" aria-label={story[index].title + ' 목업 화면'}>
      <div className="landing-screen-bar">
        <b><img src="/brand/logo/venfit-favicon-32.svg" alt="" width="24" height="24" />Ven:Fit</b>
      </div>
      <div className="landing-story-workspace">
        <div className="landing-story-sidebar" aria-hidden="true">
          <span>{isRequest ? '요청 부서' : '구매팀'}</span>
          <b>{isRequest ? '새 구매요청' : '구매 브리핑'}</b>
          <span>{isRequest ? '내 구매요청' : 'PR-EX01'}</span>
        </div>
        <div className="landing-story-main">
          <div className="landing-story-thread-title">
            <b>{isRequest && index === 0 ? '새 구매요청' : '글라스 리프트 핀 구매요청'}</b>
            {index >= 2 && <span className="mono muted">PR-EX01</span>}
          </div>
          <div className="landing-chat-thread">
            {isRequest ? <RequestScreen phase={index} /> : <CardPreview card={card} filter={buyingStep === 2 ? filter : undefined} />}
          </div>
          <div className="landing-story-composer" aria-hidden="true">벤핏에게 쓰기 <span>↑</span></div>
        </div>
      </div>
    </div>
  )
}

const supplierDialogue = [
  { text: '글라스 리프트 핀 20개, 1월 24일까지 납품할 수 있는 업체 추천해 줘.' },
  { text: '후보 두 곳의 공급 이력을 확인했어요. 기존 공급사 A는 같은 품목을 납품한 이력이 있고, 공급사 B는 납기를 확인해야 해요.' },
]

function TypedChatDemo({ kind }: { kind: 'request' | 'suppliers' }) {
  const reduced = useReducedMotion()
  const request = kind === 'request'
  const messages = request ? dialogue.slice(0, 4) : supplierDialogue
  const [registered, setRegistered] = useState(false)
  const confirmation = useRef<HTMLDivElement>(null)
  const { shown, complete, draft, typing } = useScriptedChat(messages, { reduced })

  useEffect(() => {
    if (registered) confirmation.current?.focus({ preventScroll: true })
  }, [registered])

  return (
    <div className="landing-screen landing-typed-demo" role="region" aria-label={request ? '구매요청 채팅 예시' : '공급사 추천 채팅 예시'}>
      <div className="landing-screen-bar"><b><img src="/brand/logo/venfit-favicon-32.svg" alt="" width="24" height="24" />{request ? '새 구매요청' : '구매 브리핑 / PR-EX01'}</b></div>
      <div className="landing-chat-thread">
        <ScriptMessages messages={messages} shown={shown} />
        {complete && request && <div className="landing-chat-result">
          <CardPreview card={{ ...itemReview, actions: [] }} />
          {registered ?
            <div ref={confirmation} tabIndex={-1}>
              <CardPreview card={requestReceipt} />
            </div> :
            <button className="landing-secondary" type="button" onClick={() => setRegistered(true)}>구매요청 등록하기</button>}
        </div>}
        {complete && !request && <CardPreview card={previewCards[0]} />}
      </div>
      <div className="landing-story-composer landing-script-composer" data-typing={typing} aria-hidden="true">
        <div className="landing-script-input">{draft || '벤핏에게 쓰기'}</div>
        <span>↑</span>
      </div>
      <span className="sr" role="status">{complete ? (request ? '품목 확인 카드가 준비됐어요.' : '추천 업체 두 곳을 찾았어요.') : ''}</span>
    </div>
  )
}

function ErpHandoffDemo() {
  const [phase, setPhase] = useState(0)
  const result = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (phase) result.current?.focus({ preventScroll: true })
  }, [phase])

  return (
    <div className="landing-erp-demo">
      <div className="landing-erp-step">
        <div>
          <h4>1. 업체 선정과 ERP 전송 승인</h4>
          <p>PR-EX01 / 글라스 리프트 핀 20 EA</p>
          <p>벤핏에 남길 선정 결과는 공급사 A예요. 요청 수량과 희망 입고일을 모두 맞춰요.</p>
          <p>ERP로 보낼 견적은 공급사 A(98,000원)와 공급사 B(101,000원)의 최종 견적이에요.</p>
        </div>
        {phase === 0 && <button type="button" className="landing-secondary" onClick={() => setPhase(1)}>선정 및 전송 승인</button>}
      </div>
      {phase >= 1 && <>
        <div ref={phase === 1 ? result : undefined} tabIndex={-1}>
          <CardPreview card={previewCards[3]} />
        </div>
        <div className="landing-erp-step">
          <div>
            <h4>2. VDF ERP에서 발주 확정</h4>
            <p>ERP에서 두 업체의 견적을 확인하고, ‘견적 비교’에서 발주할 업체를 선택해요.</p>
          </div>
          {phase === 1 && <button type="button" className="landing-secondary" onClick={() => setPhase(2)}>공급사 A에 발주</button>}
        </div>
      </>}
      {phase === 2 && <div ref={result} tabIndex={-1} className="landing-erp-finish">
        <CardPreview card={{ id: 'landing-vdf-order', type: 'result', tone: 'ok', title: 'VDF ERP 발주 확정 예시', rows: [
          { label: '구매요청', value: 'PR-EX01' },
          { label: '발주 품목', value: '글라스 리프트 핀 20 EA' },
          { label: '공급사', value: '공급사 A' },
          { label: '단가', value: '98,000원' },
          { label: '상태', value: '발주' },
        ] }} />
        <figure className="landing-erp-proof">
          <figcaption><b>실제 목업 화면에서 확인할 위치</b><p>아래는 별도로 시연한 PR-1044의 VDF ERP 발주 상세예요. 발주 상태와 품목·수량·단가·확정 근거가 어디에 표시되는지 볼 수 있어요.</p></figcaption>
          <a href="/brand/landing/vdf-po-confirmed.png" target="_blank" rel="noreferrer" aria-label="VDF ERP 발주 상세 화면 크게 보기">
            <img src="/brand/landing/vdf-po-confirmed.png" width="1280" height="720" alt="VDF 발주 상세. PR-1044의 ULPA 필터 10개, 단가 178,000원, 상태 발주." loading="lazy" />
          </a>
        </figure>
      </div>}
    </div>
  )
}

const demoFeatures = [
  { key: 'quotes', title: '견적 비교', outcome: '메일 두 통이 한 견적표로', text: '리프트 핀 20개에 대한 공급사 두 곳의 회신을 단가, 납기, 최소주문수량 기준으로 비교해요.' },
  { key: 'request', title: '구매요청 등록', outcome: '채팅에서 ERP 접수번호까지', text: '요청자가 확인한 품목과 수량으로 구매요청을 등록하고 결과를 채팅에서 확인해요.' },
  { key: 'suppliers', title: '공급사 추천', outcome: '추천 업체와 근거를 한곳에서', text: '공급 이력과 확인이 필요한 조건을 보고 견적을 요청할 업체를 골라요.' },
  { key: 'handoff', title: 'ERP 전송', outcome: '견적을 보내고 ERP에서 발주 확정', text: '벤핏에서 접수 결과를 확인한 뒤 구매 담당자가 VDF ERP에서 발주해요.' },
] as const

type DemoFeature = (typeof demoFeatures)[number]

export function FeatureDemos({ filter }: { filter: QuoteFilter }) {
  const [feature, setFeature] = useState<DemoFeature>(demoFeatures[0])
  const [phase, setPhase] = useState(0)
  const [inView, setInView] = useState(false)
  const [run, setRun] = useState(0)
  const demo = useRef<HTMLElement>(null)
  const resultId = useId()
  const isQuotes = feature.key === 'quotes'

  useEffect(() => {
    if (!demo.current || inView) return
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) setInView(true)
    }, { threshold: 0.2 })
    observer.observe(demo.current)
    return () => observer.disconnect()
  }, [inView])

  useEffect(() => {
    if (!isQuotes || !inView || phase >= 3) return
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)')
    if (motion.matches) {
      setPhase(3)
      return
    }
    const timer = window.setTimeout(() => setPhase(phase + 1), phase === 0 ? 440 : 1000)
    return () => window.clearTimeout(timer)
  }, [inView, isQuotes, phase, run])

  const play = (next: DemoFeature) => {
    setFeature(next)
    setPhase(0)
    setInView(true)
    setRun((previous) => previous + 1)
  }

  return (
    <section className="landing-feature-demo" aria-labelledby="landing-feature-title">
      <div className="landing-wrap">
        <h2 id="landing-feature-title" tabIndex={-1}>벤핏으로 구매 흐름을 체험해 보세요</h2>
        <div className="landing-demo-options" role="group" aria-label="시연할 기능">
          {demoFeatures.map((item) => (
            <button key={item.key} className="landing-secondary" type="button" aria-pressed={feature.key === item.key} aria-controls={resultId} onClick={() => { if (feature.key !== item.key) play(item) }}>{item.title}</button>
          ))}
        </div>
        <section className="landing-demo-result" ref={demo} id={resultId} aria-label={feature.title + ' 시연'}>
          <div className="landing-demo-summary">
            <span className="ai-mark landing-demo-mascot" key={feature.key + run} data-m={isQuotes && phase < 3 ? 'working' : 'completed'} aria-hidden="true" />
            <div><h3>{feature.outcome}</h3><p>{feature.text}</p></div>
            {isQuotes && <button type="button" className="landing-demo-replay" aria-disabled={phase < 3} onClick={() => { if (phase >= 3) play(feature) }}>다시 재생</button>}
          </div>
          {isQuotes && (
            <ol className="landing-demo-inbox" aria-label="공급사 메일 회신">
              {sampleQuote.rows.map(({ cells, source }, index) => (
                <li key={cells[0]} data-received={phase > index}>
                  <b>{cells[0]} 견적 회신</b>
                  {phase > index ? (
                    <>
                      <p>{source?.lines.slice(0, 2).join(' / ')}</p>
                      <p>납기 {cells[2]} / 최소주문수량 {cells[3]}</p>
                    </>
                  ) : <p>회신 대기</p>}
                </li>
              ))}
            </ol>
          )}
          <div className="landing-demo-preview">
            {isQuotes && (phase >= 3
              ? <StoryScreen index={story.length - 2} filter={filter} />
              : <p className="landing-demo-wait">{phase === 0 ? '공급사 회신을 기다리는 중이에요.' : phase === 1 ? '첫 번째 견적이 도착했어요.' : '받은 견적 두 건을 비교표에 정리해요.'}</p>)}
            {(feature.key === 'request' || feature.key === 'suppliers') && <TypedChatDemo key={feature.key} kind={feature.key} />}
            {feature.key === 'handoff' && <ErpHandoffDemo />}
          </div>
          {isQuotes && <span className="sr" role="status">{phase >= 3 ? '공급사 회신 두 건을 비교표에 정리했어요.' : ''}</span>}
        </section>
      </div>
    </section>
  )
}

function ProblemScreen({ index }: { index: number }) {
  const title = problemSteps[index].screenTitle
  return (
    <div className="landing-screen" role="region" aria-label={title + ' 예시'}>
      <div className="landing-screen-bar"><b>{title}</b></div>
      {index === 0 && (
        <div className="landing-chat-thread">
          <p className="msg-user"><span className="sr">요청자 </span>글라스 리프트 핀 20개가 필요해요.</p>
          <p className="landing-problem-reply"><span className="sr">등록 담당자 </span>정확한 규격과 희망 입고일을 알려주세요.</p>
          <span className="landing-problem-state">등록 보류 / 규격과 입고일 확인 중</span>
        </div>
      )}
      {index === 1 && (
        <div className="landing-problem-preview">
          <div className="landing-problem-field"><span>품목명 검색</span><b>글라스 리프트 핀</b></div>
          <div className="tbl-wrap">
            <table className="num">
              <thead><tr><th scope="col">품목코드</th><th scope="col">규격</th><th scope="col">단위</th></tr></thead>
              <tbody>
                <tr><td>MAT-100110</td><td>6 × 120 mm</td><td>EA</td></tr>
                <tr><td>MAT-100113</td><td>8 × 120 mm</td><td>EA</td></tr>
              </tbody>
            </table>
          </div>
          <span className="landing-problem-state">같은 품목명 / 다른 규격</span>
        </div>
      )}
      {index === 2 && (
        <div className="landing-problem-preview">
          <div className="landing-problem-form"><KV rows={[
            ['품목코드', 'MAT-100110'],
            ['수량', '메시지에서 확인 후 입력'],
            ['희망 입고일', '메시지에서 확인 후 입력'],
          ]} /></div>
          <span className="landing-problem-state">양식에 직접 입력</span>
        </div>
      )}
    </div>
  )
}

function QuoteProblemScreen({ index }: { index: number }) {
  const title = index === 0 ? '구매팀 메일함' : '엑셀 견적 비교표'
  return (
    <div className="landing-screen" role="region" aria-label={title + ' 예시'}>
      <div className="landing-screen-bar"><b>{title}</b></div>
      <div className="landing-problem-preview">
        {index === 0 ? (
          <ul className="landing-inbox">
            {sampleQuote.rows.map(({ cells, source }, rowIndex) => (
              <li key={cells[0]} className="landing-problem-field">
                <b>{cells[0]} / 리프트 핀 견적 회신</b>
                <span>{rowIndex === 0 ? '메일 본문' : '첨부파일 / 견적서.pdf'}</span>
                {rowIndex === 0 && <span>{source?.lines[1]}</span>}
              </li>
            ))}
          </ul>
        ) : (
          <table className="landing-excel num" aria-label="엑셀에 옮긴 업체별 견적">
            <thead><tr>{sampleQuote.columns.map((column) => <th key={column} scope="col">{column}</th>)}</tr></thead>
            <tbody>{sampleQuote.rows.map(({ cells }) => (
              <tr key={cells[0]}><th scope="row">{cells[0]}</th>{cells.slice(1).map((cell) => <td key={cell}>{cell}</td>)}</tr>
            ))}</tbody>
          </table>
        )}
        <span className="landing-problem-state">{index === 0 ? '본문과 첨부를 각각 확인' : '요청 20 EA / 최소주문수량 직접 대조'}</span>
      </div>
    </div>
  )
}

function StoryCopy({ step }: { step: StoryStep }) {
  return (
    <div className="landing-story-copy">
      {step.context && <p className="landing-story-context">{step.context}</p>}
      <h3>{step.title}</h3>
      {step.problem && <p>{step.problem}</p>}
      <p>{step.text}</p>
    </div>
  )
}

function LandingStory({ label, items, renderScreen }: {
  label: string; items: StoryStep[]; renderScreen: (index: number) => ReactNode
}) {
  return (
    <ol className="landing-story-steps" aria-label={label}>
      {items.map((step, index) => (
        <li className="landing-story-chapter" key={step.title}>
          <StoryCopy step={step} />
          {renderScreen(index)}
        </li>
      ))}
    </ol>
  )
}

const landingModeKey = 'venfit.landing.mode'

export function useLandingMode() {
  const [mode, setMode] = useState<Mode>(() => {
    const stored = localStorage.getItem(landingModeKey) ?? savedMode()
    return stored === 'team dark' ? 'team dark' : ''
  })
  const mounted = useRef(false)

  useLayoutEffect(() => {
    mounted.current = true
    document.documentElement.dataset.theme = mode
    return () => {
      mounted.current = false
      document.documentElement.dataset.theme = savedMode()
    }
  }, [mode])

  const selectMode = (value: Mode, from: HTMLElement) => {
    if (mode === value) return
    flowMode(value, from, (next) => {
      if (!mounted.current) return
      localStorage.setItem(landingModeKey, next)
      flushSync(() => setMode(next))
    })
  }

  return { mode, selectMode }
}

export function Landing() {
  const [eligible, setEligible] = useState(false)
  const { mode, selectMode } = useLandingMode()

  return (
    <div className="landing" id="venfit-landing">
      <header className="landing-header">
        <div className="landing-wrap landing-header-inner">
          <span><img src="/brand/logo/venfit-favicon-32.svg" width="28" height="28" alt="" />Ven:Fit</span>
          <LandingModeToggle mode={mode} label="상단 다크 모드" onSelect={selectMode} />
        </div>
      </header>
      <main>
        <section className="landing-hero landing-wrap">
          <div className="landing-hero-copy">
            <p className="landing-kicker">제조기업을 위한 Agentic AI</p>
            <h1>
              <span className="landing-hero-heading-line">구매 AI,
                <span className="landing-mascot" aria-hidden="true" dangerouslySetInnerHTML={{ __html: MASCOT }} />
              </span>
              고객사 클라우드에 설치해요
            </h1>
            <p>구매요청이 접수되면 벤핏이 공급사를 추천하고 회신 견적을 비교해요. 구매 담당자가 업체를 선정하고 승인하면, 벤핏은 업체별 최종 유효 견적을 ERP로 보내요. 선정 결과는 벤핏에 남아요.</p>
          </div>
          <HeroChatDemo />
        </section>
        <section className="landing-problem" aria-labelledby="landing-problem-title">
          <div className="landing-wrap">
            <div className="landing-problem-overview">
              <div className="landing-section-copy">
                <p className="landing-section-caption">현업의 문제</p>
                <h2 id="landing-problem-title">납기는 다가오는데,<br />아직 견적서를 모으고 있어요</h2>
              </div>
              <div className="landing-problem-summary">
                <div><h3>“그 부품 20개요”에서 멈추는 구매요청</h3><p>현장에는 익숙한 이름이지만 ERP에는 자재코드가 필요해요. 규격과 입고일을 다시 묻고, 맞는 코드를 찾아야 등록을 끝낼 수 있어요.</p></div>
                <div><h3>회신은 다 왔는데, 비교표는 아직 비어 있어요</h3><p>단가는 메일 본문에, 납기는 PDF에 있어요. 받은 견적을 하나씩 열어 엑셀에 옮겨야 같은 조건으로 비교할 수 있어요.</p></div>
              </div>
            </div>
            <LandingStory label="현업 구매 과정의 문제" items={purchaseProblems}
              renderScreen={(index) => index < problemSteps.length ? <ProblemScreen index={index} /> : <QuoteProblemScreen index={index - problemSteps.length} />} />
          </div>
        </section>
        <FeatureDemos filter={{ eligible, setEligible }} />
        <section className="landing-solution" aria-labelledby="landing-flow-title">
          <div className="landing-transition landing-wrap">
            <div className="landing-section-copy">
              <p className="landing-section-caption">벤핏으로 바뀌는 일</p>
              <h2 id="landing-flow-title" tabIndex={-1}>채팅에서 확인한 내용으로<br />ERP에 등록해요</h2>
              <p>같은 리프트 핀 20개 요청을 채팅에 남기면, 벤핏이 빠진 조건을 묻고 품목을 찾아 등록할 내용을 정리해요.</p>
            </div>
          </div>
          <div className="landing-wrap landing-flow">
            <LandingStory label="벤핏 구매요청과 견적요청 흐름" items={story.slice(0, -2)} renderScreen={(index) => <StoryScreen index={index} filter={{ eligible, setEligible }} />} />
          </div>
        </section>
        <section className="landing-solution" aria-labelledby="landing-quote-flow-title">
          <div className="landing-transition landing-wrap">
            <div className="landing-section-copy">
              <p className="landing-section-caption">벤핏으로 바뀌는 일</p>
              <h2 id="landing-quote-flow-title">받은 견적을 한 화면에서<br />같은 조건으로 비교해요</h2>
              <p>메일로 받은 견적의 단가, 납기, 최소주문수량을 나란히 보고, 요청 수량 20개를 충족하는 업체만 골라볼 수 있어요.</p>
            </div>
          </div>
          <div className="landing-wrap landing-flow">
            <LandingStory label="벤핏 견적 비교와 ERP 전송" items={story.slice(-2)} renderScreen={(index) => <StoryScreen index={story.length - 2 + index} filter={{ eligible, setEligible }} />} />
          </div>
        </section>
        <section className="landing-trust landing-wrap">
          <h2>도입 전에 확인할 내용</h2>
          <details>
            <summary>기존 ERP와 어떻게 연결하나요?</summary>
            <p>고객사 ERP의 API로 품목을 조회하고 구매요청과 승인된 견적을 기록해요. 사용할 API와 인증 방식은 도입 시 확인해요.</p>
          </details>
          <details>
            <summary>메일과 ERP 전송은 누가 승인하나요?</summary>
            <p>구매 담당자가 메일 발송을 승인하고, 업체를 선정할 때 견적 전송도 함께 승인해요. 발주는 고객사 ERP에서 확정해요.</p>
          </details>
          <details>
            <summary>구매 데이터는 어디에 보관하나요?</summary>
            <p>구매요청, 거래 내역, 견적, 채팅 기록은 고객사별로 분리된 환경에 보관해요.</p>
          </details>
          <details>
            <summary>어떤 데이터가 고객사 환경 밖으로 나가나요?</summary>
            <p>승인한 메일은 지정 공급사에 보내고, 공통 서버에는 고객사 관리자가 승인한 업체·품목·규격 정보만 공유해요. AI 처리 지역은 Bedrock 설정에 따라 달라요.</p>
          </details>
        </section>
        <div className="landing-end">
          <section className="landing-close landing-wrap" aria-labelledby="landing-installation-title">
            <div className="landing-section-copy">
              <p className="landing-section-caption">기업 도입</p>
              <h2 id="landing-installation-title">기존 ERP와 연결해 사용해요</h2>
              <p>벤핏팀이 고객사 클라우드에 벤핏을 설치하고 기존 ERP·메일·통합 로그인(SSO) 연동을 지원해요. 구매요청과 견적, 대화 기록은 고객사 환경에 보관해요.</p>
            </div>
          </section>
          <div className="landing-contact-zone"><LandingContact /></div>
        </div>
      </main>
      <footer className="landing-footer">
        <div className="landing-wrap landing-footer-inner">
          <div className="landing-footer-brand">
            <span><img src="/brand/logo/venfit-favicon-32.svg" width="28" height="28" alt="" />Ven:Fit</span>
            <p>제조기업의 구매 업무를 돕는 AI</p>
          </div>
          <LandingModeToggle mode={mode} label="하단 다크 모드" onSelect={selectMode} />
        </div>
      </footer>
    </div>
  )
}
