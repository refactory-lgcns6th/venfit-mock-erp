import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { IconSend } from '../components/Icons'
import { isChatVisible } from './enterprisePlayback'
import { purchaseStages, PurchaseStageResult } from './EnterprisePurchaseFlow'

const motionQuery = '(prefers-reduced-motion: reduce)'
type PurchaseStage = (typeof purchaseStages)[number]

function PurchaseChatScene({ scene, reduced }: { scene: PurchaseStage; reduced: boolean }) {
  const chat = useRef<HTMLDivElement>(null)
  const transcript = useRef<HTMLDivElement>(null)
  const [visible, setVisible] = useState(false)
  const [paused, setPaused] = useState(false)
  const [approved, setApproved] = useState(false)
  const [playback, setPlayback] = useState({ count: 0, chars: 0 })
  const count = reduced ? scene.messages.length : playback.count
  const next = scene.messages[count]
  const draft = next?.role === 'user' ? next.text.slice(0, playback.chars) : ''
  const showResult = reduced || count > scene.messages.length
  const playing = visible && !paused && !reduced && !showResult
  const requestScene = scene.id === 'enterprise-request'
  const titleId = scene.id + '-title'

  useEffect(() => {
    const element = chat.current
    if (!element || reduced) return
    if (!('IntersectionObserver' in window)) {
      setVisible(true)
      return
    }

    const observer = new IntersectionObserver(([entry]) => {
      setVisible(isChatVisible(entry))
    }, { threshold: [.25, .5], rootMargin: '-60px 0px -70px' })
    observer.observe(element)
    return () => observer.disconnect()
  }, [reduced])

  useEffect(() => {
    if (!playing) return
    const typing = next?.role === 'user' && playback.chars < next.text.length
    const delay = typing ? (playback.chars ? 24 : 240) : next?.role === 'assistant' ? 340 : 250
    const timeout = window.setTimeout(() => {
      setPlayback({ count: typing ? count : count + 1, chars: typing ? playback.chars + 1 : 0 })
    }, delay)
    return () => window.clearTimeout(timeout)
  }, [count, next, playback.chars, playing])

  useLayoutEffect(() => {
    const thread = transcript.current
    if (thread) thread.scrollTop = thread.scrollHeight
  }, [count, showResult, approved])

  function togglePlayback() {
    if (showResult) {
      setPlayback({ count: 0, chars: 0 })
      setPaused(false)
    } else {
      setPaused(!paused)
    }
  }

  const playbackLabel = showResult ? '이 장면 다시 재생' : paused ? '시연 재생' : '시연 일시 정지'

  return (
    <section id={scene.id} className="enterprise-work-scene" aria-labelledby={titleId}>
      <div className="landing-wrap enterprise-work-stage">
        <div className="enterprise-work-copy">
          <p className="enterprise-kicker">{scene.label}</p>
          <h2 id={titleId}>{scene.title}</h2>
          <p className="enterprise-work-summary">{scene.summary}</p>
        </div>
        <div className="enterprise-chat-demo" ref={chat}>
          <aside className="landing-hero-chat-sidebar enterprise-chat-sidebar" aria-label="시연 대화 목록">
            <b><img src="/brand/logo/venfit-favicon-32.svg" width="24" height="24" alt="" />Ven:Fit</b>
            <span>{requestScene ? '요청 부서' : '구매팀'}</span>
            <strong>{scene.label}</strong>
          </aside>
          <div className="enterprise-chat-main">
            <header className="landing-hero-chat-bar">
              <h3>{scene.label} 채팅</h3>
              <button type="button" className="enterprise-chat-playback" onClick={togglePlayback}
                aria-label={playbackLabel} title={playbackLabel} hidden={reduced}>
                <svg width="19" height="19" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                  {playing ? <path d="M7 5h3v14H7zm7 0h3v14h-3z" /> : <path d="M8 5v14l11-7z" />}
                </svg>
              </button>
            </header>
            <div className="enterprise-chat-thread" role="log" aria-label={scene.label + ' 시연 대화'} tabIndex={0} ref={transcript}>
              <ol className="enterprise-conversation">
                {scene.messages.slice(0, count).map(({ role, text }, index) => role === 'user'
                  ? <li key={index} className="enterprise-message-user"><span className="sr">{requestScene ? '요청자 ' : '구매 담당자 '}</span>{text}</li>
                  : <li key={index} className="enterprise-message-ai">
                    <span className="ai-mark" data-m="idle" aria-hidden="true" />
                    <div><b>벤핏</b><p>{text}</p></div>
                  </li>)}
              </ol>
              {showResult && (
                <div className="enterprise-chat-result">
                  <PurchaseStageResult id={scene.id} approved={approved} onApprove={() => setApproved(true)} />
                </div>
              )}
            </div>
            <div className="enterprise-chat-dock" aria-hidden="true">
              <div className="enterprise-chat-composer" data-typing={playing && next?.role === 'user'} data-empty={!draft}>
                <span>{draft || '벤핏에게 메시지 쓰기'}</span>
                <span className="enterprise-chat-send"><IconSend size={19} /></span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

export function EnterpriseWorkStory() {
  const [reduced, setReduced] = useState(() => window.matchMedia(motionQuery).matches)

  useEffect(() => {
    const media = window.matchMedia(motionQuery)
    const onChange = () => setReduced(media.matches)
    media.addEventListener('change', onChange)
    return () => media.removeEventListener('change', onChange)
  }, [])

  return (
    <section className="enterprise-work-stack" aria-label="벤핏 구매 흐름 시연">
      {purchaseStages.map((scene) => <PurchaseChatScene key={scene.id} scene={scene} reduced={reduced} />)}
    </section>
  )
}
