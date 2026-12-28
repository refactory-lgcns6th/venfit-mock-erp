import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react'
import { LandingContact, LandingModeToggle, useLandingMode } from './Landing'
import { IconChevron, IconErp, IconPanel, IconSend } from '../components/Icons'
import { EnterpriseWorkStory } from './EnterpriseWorkStory'
import { MASCOT } from './intro-svg'
import '../styles/landing-enterprise.css'

const enterpriseFaq = [
  { question: '기존 ERP를 교체해야 하나요?', answer: '기존 ERP에 API로 연결해요. 도입 전에 품목 조회, 구매요청 등록, 견적 기록에 사용할 API와 인증 방식을 확인해요.' },
  { question: '초기 설치는 누가 지원하나요?', answer: '벤핏팀이 고객사 클라우드 설치와 초기 연동을 지원해요.' },
  { question: '구매 데이터는 어디에 보관하나요?', answer: '구매요청, 견적, 대화 기록은 고객사 환경에 보관해요.' },
]

function EnterpriseFaqItem({ question, answer }: { question: string; answer: string }) {
  const [expanded, setExpanded] = useState(false)
  const panelId = useId()

  return (
    <div className="enterprise-faq-item">
      <h3>
        <button className="enterprise-faq-toggle" type="button" aria-expanded={expanded} aria-controls={panelId}
          onClick={() => setExpanded(!expanded)}>
          {question}
          <IconChevron size={18} />
        </button>
      </h3>
      <div className="enterprise-faq-panel" id={panelId} aria-hidden={!expanded}>
        <div><p>{answer}</p></div>
      </div>
    </div>
  )
}

function EnterpriseHeroMascot() {
  const ref = useRef<HTMLButtonElement>(null)
  const [entered, setEntered] = useState(false)
  const [winks, setWinks] = useState(0)

  useEffect(() => {
    const element = ref.current
    if (!element) return
    if (!('IntersectionObserver' in window)) {
      setEntered(true)
      return
    }

    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return
      setEntered(true)
      observer.disconnect()
    }, { threshold: 0.4 })
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  return (
    <button ref={ref} type="button" className="enterprise-hero-mascot" data-entered={entered}
      aria-label="벤핏 마스코트 윙크" onClick={() => setWinks((count) => count + 1)}>
      <span key={winks} className="enterprise-mascot-art" data-click-wink={winks > 0}
        aria-hidden="true" dangerouslySetInnerHTML={{ __html: MASCOT }} />
    </button>
  )
}

function EnterpriseFloatingInquiry() {
  return (
    <aside className="enterprise-floating-inquiry" aria-label="빠른 문의">
      <LandingContact />
    </aside>
  )
}
const footerTracks = [
  { Icon: IconPanel, labels: ['채팅으로 구매요청 접수', '빠진 규격 확인', 'ERP 품목 조회', '구매요청 등록', '구매팀 신규 요청 확인'] },
  { Icon: IconPanel, labels: ['기존 거래처 검토', '신규 공급사 발굴', '공급사 후보 추천', '추천 근거 확인'] },
  { Icon: IconSend, labels: ['견적요청서 초안 작성', '품목과 수량 반영', '승인된 메일 발송', '견적 회신 정리', '단가와 납기 비교'] },
  { Icon: IconErp, labels: ['최소주문수량 비교', '회신 기반 재추천', '희망 입고일 확인', '업체별 최종 견적 ERP 전송', 'ERP 접수 결과 확인'] },
]

function EnterpriseFooterStrips() {
  const strips = useRef<HTMLDivElement>(null)
  const [visible, setVisible] = useState(false)

  useEffect(() => {
    const element = strips.current
    if (!element) return
    if (!('IntersectionObserver' in window)) {
      setVisible(true)
      return
    }
    const observer = new IntersectionObserver(([entry]) => setVisible(entry.isIntersecting))
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  return (
    <section className="enterprise-footer-strips" aria-labelledby="enterprise-footer-strip-title">
      <div className="landing-wrap enterprise-footer-strip-head">
        <h2 id="enterprise-footer-strip-title">벤핏이 덜어주는 구매 업무</h2>
      </div>
      <div ref={strips} className="enterprise-strip-viewport" data-visible={visible}>
        {footerTracks.map(({ Icon, labels }) => (
          <div key={labels[0]} className="enterprise-strip-track">
            {[false, true].map((copy) => (
              <ul key={String(copy)} className="enterprise-strip-list" aria-hidden={copy || undefined} data-copy={copy}>
                {labels.map((label) => <li key={label}><Icon size={20} />{label}</li>)}
              </ul>
            ))}
          </div>
        ))}
      </div>
    </section>
  )
}


export function LandingEnterprise() {
  const { mode, selectMode } = useLandingMode()
  useLayoutEffect(() => { window.scrollTo(0, 0) }, [])

  return (
    <div className="landing enterprise-landing" id="venfit-enterprise">
      <header className="landing-header enterprise-header">
        <div className="landing-wrap enterprise-header-inner">
          <span className="enterprise-brand"><img src="/brand/logo/venfit-favicon-32.svg" width="30" height="30" alt="" />Ven:Fit</span>
          <div className="enterprise-header-actions">
            <LandingModeToggle mode={mode} label="다크 모드" onSelect={selectMode} />
            <LandingContact />
          </div>
        </div>
      </header>
      <main>
        <section className="enterprise-hero" aria-labelledby="enterprise-title">
          <div className="landing-wrap enterprise-hero-content">
            <div className="enterprise-intro">
              <EnterpriseHeroMascot />
              <div className="enterprise-hero-copy">
                <h1 id="enterprise-title">구매할 때마다 되풀이하던 일,<br className="enterprise-desktop-break" /> 이제 벤핏이 자동화해요.</h1>
                <p className="enterprise-lead">채팅으로 구매요청을 받고, 공급사를 찾고, 돌아온 견적을 비교해요. 구매 담당자가 업체를 선정하고 승인하면, 벤핏은 업체별 최종 유효 견적을 ERP로 보내요. 선정 결과는 벤핏에 남아요.</p>
                <p className="enterprise-install-tagline">고객사 클라우드에 설치하는 구매 Agentic AI, 벤핏.</p>
              </div>
            </div>
          </div>
        </section>

        <EnterpriseWorkStory />

        <section className="enterprise-section enterprise-install landing-wrap" aria-labelledby="enterprise-install-title">
          <div className="enterprise-section-intro enterprise-centered">
            <p className="enterprise-kicker">설치와 연동</p>
            <h2 id="enterprise-install-title" tabIndex={-1}>고객사 클라우드에 설치하고, 쓰던 ERP에 연결해요.</h2>
            <p>벤핏팀이 초기 설치와 연동을 지원해요.</p>
          </div>
          <div className="enterprise-install-map" role="group" aria-label="벤핏 설치와 연동 구성">
            <div className="enterprise-install-hub">
              <p>고객사 클라우드</p>
              <h3><img src="/brand/logo/venfit-favicon-32.svg" width="26" height="26" alt="" />벤핏</h3>
            </div>
            <ul className="enterprise-install-links" aria-label="벤핏에 연결하는 시스템">
              <li><h3>기존 ERP</h3><p>품목 조회, 구매요청 등록, 업체별 최종 견적 기록</p></li>
              <li><h3>기업 메일</h3><p>견적요청 발송, 공급사 회신 확인</p></li>
              <li><h3>사내 로그인</h3><p>기존 사내 계정으로 로그인</p></li>
            </ul>
          </div>
        </section>

        <section className="enterprise-section enterprise-faq landing-wrap" aria-labelledby="enterprise-faq-title">
          <h2 id="enterprise-faq-title">도입 전에 확인할 내용</h2>
          <div>
            {enterpriseFaq.map(({ question, answer }) => (
              <EnterpriseFaqItem key={question} question={question} answer={answer} />
            ))}
          </div>
        </section>

      </main>
      <footer className="enterprise-footer">
        <EnterpriseFooterStrips />
        <div className="landing-wrap enterprise-footer-content">
          <div>
            <span className="enterprise-brand"><img src="/brand/logo/venfit-favicon-32.svg" width="26" height="26" alt="" />Ven:Fit</span>
            <p>제조기업의 부품과 자재 구매를 위한 Agentic AI</p>
          </div>
        </div>
      </footer>
      <EnterpriseFloatingInquiry />
    </div>
  )
}
