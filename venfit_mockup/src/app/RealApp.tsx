import { useCallback, useEffect, useRef, useState } from 'react'
import type { SessionSummary, User } from '../../shared/contract'
import type { SidebarProps } from '../components/Sidebar'
import { api, getUserId, logout, setUserId } from './api'
import { Conversation } from './Conversation'
import { desktop, noticeTitle } from './desktop'
import { Home } from './Home'
import { Toasts, type Toast } from './Work'

const roleName = { requester: '요청자', buyer: '구매 담당자' } as const

// 로그인: '회사 계정으로 로그인'을 누르면 계정을 고르는 단계(회사 SSO 흉내)
function Login() {
  const [users, setUsers] = useState<User[] | null>(null)
  const [error, setError] = useState('')
  const pick = () => { setError(''); api.users().then(setUsers).catch((e: Error) => setError(e.message)) }
  const choose = (u: User) => { setUserId(u.id); location.hash = '#/home' }

  return (
    <main className="login">
      <section className="login-card">
        <div className="login-brand"><img className="brand-icon" src="/brand/logo/venfit-favicon-32.svg" width={24} height={24} alt="" />Ven:Fit</div>
        <div>
          <h1>{users ? '로그인할 계정을 골라 주세요' : '채팅으로 끝내는 구매 업무'}</h1>
          <p>{users ? 'VDF디스플레이 회사 계정이에요.' : '구매요청 등록부터 업체 추천, 견적 비교까지 벤핏이 대화 속에서 도와드려요.'}</p>
        </div>
        {users
          ? (
            <ul>
              {users.map((u) => (
                <li key={u.id}>
                  <button type="button" className="login-user" onClick={() => choose(u)}>
                    <b>{u.name} · {roleName[u.role]}</b>
                    <span>{u.dept}</span>
                  </button>
                </li>
              ))}
            </ul>
          )
          : <button type="button" className="btn btn-pri btn-wide" onClick={pick}>회사 계정으로 로그인</button>}
        {error && <p role="alert" className="err">{error}</p>}
        <a href="#/landing-enterprise">벤핏 서비스 소개</a>
      </section>
    </main>
  )
}

// 로그인한 뒤의 셸: 사이드바 세션 목록(스트림 session 이벤트 + 10초 폴링), 첫 화면, 대화
function Workspace({ sessionId }: { sessionId?: string }) {
  const [me, setMe] = useState<User | null>(null)
  const [sessions, setSessions] = useState<SessionSummary[]>([])
  const pending = useRef<{ id: string; text: string } | null>(null)

  // 업체 회신이 새로 붙으면(목록 폴링으로 알게 됨) 오른쪽 위 알림. 처음 불러올 때는 띄우지 않음
  const [toasts, setToasts] = useState<Toast[]>([])
  const seen = useRef<Map<string, string> | null>(null)
  useEffect(() => {
    const now = new Map(sessions.map((s) => [s.id, s.notice === 'reply' ? s.noticeText ?? '회신' : '']))
    if (seen.current) {
      const fresh = sessions.filter((s) => now.get(s.id) && now.get(s.id) !== seen.current!.get(s.id))
        .map((s) => ({ id: `${s.id}-${now.get(s.id)}`, title: '업체 회신이 도착했어요', text: `${s.title} · ${s.noticeText ?? ''}`, href: `#/c/${encodeURIComponent(s.id)}` }))
      if (fresh.length) {
        setToasts((t) => [...t, ...fresh])
        fresh.forEach((f) => setTimeout(() => setToasts((t) => t.filter((x) => x.id !== f.id)), 7000))
      }
    }
    if (sessions.length) seen.current = now
  }, [sessions])
  const closeToast = (id: string) => setToasts((t) => t.filter((x) => x.id !== id))

  // 데스크톱 앱이면 새 알림(회신·승인 대기·확인 필요)을 마스코트 말풍선으로도 보냄. 처음 불러올 때는 보내지 않음
  const seenDesk = useRef<Map<string, string> | null>(null)
  useEffect(() => {
    if (!desktop) return
    const now = new Map(sessions.map((s) => [s.id, s.notice ? `${s.notice}|${s.noticeText ?? ''}` : '']))
    if (seenDesk.current && !document.hasFocus()) { // 앱 창을 보고 있으면 말풍선은 안 보냄
      sessions.filter((s) => s.notice && now.get(s.id) !== seenDesk.current!.get(s.id)).forEach((s) => desktop!.notify({
        id: `${s.id}-${now.get(s.id)}`, kind: s.notice!, title: noticeTitle[s.notice!],
        text: `${s.title}${s.noticeText ? ` · ${s.noticeText}` : ''}`, href: `#/c/${encodeURIComponent(s.id)}`,
      }))
    }
    if (sessions.length) seenDesk.current = now
  }, [sessions])

  const refresh = useCallback(() => { api.sessions().then(setSessions).catch(() => {}) }, [])

  useEffect(() => {
    const uid = getUserId()
    api.users().then((us) => {
      const u = us.find((x) => x.id === uid)
      if (u) setMe(u)
      else logout() // 서버에 없는 계정이면 다시 고르게
    }).catch(() => {})
    refresh()
    const t = setInterval(refresh, 10_000)
    return () => clearInterval(t)
  }, [refresh])

  const onSummary = useCallback((s: SessionSummary) => {
    setSessions((list) => (list.some((x) => x.id === s.id) ? list.map((x) => (x.id === s.id ? { ...x, ...s } : x)) : [s, ...list]))
  }, [])

  const archive = (s: SessionSummary) => api.archive(s.id, !s.archived).then((sum) => {
    onSummary(sum)
    if (sum.archived && s.id === sessionId) location.hash = '#/home' // 보고 있던 세션을 보관하면 첫 화면으로
  }).catch(() => {})
  const [busyId, setBusyId] = useState<string>()
  const sidebar: SidebarProps = {
    user: me ?? { name: '', dept: '' },
    onLogout: logout,
    sessions,
    currentId: sessionId,
    busyId,
    onArchive: archive,
  }

  const toastLayer = <Toasts items={toasts} onClose={closeToast} />
  if (!sessionId) {
    return (
      <>{toastLayer}<Home
        sidebar={sidebar}
        onStart={(id, text) => { pending.current = { id, text }; refresh(); location.hash = `#/c/${encodeURIComponent(id)}` }}
      /></>
    )
  }
  return (
    <>{toastLayer}<Conversation
      key={sessionId}
      id={sessionId}
      role={me?.role}
      sidebar={sidebar}
      stampFromList={sessions.find((s) => s.id === sessionId)?.updatedAt}
      takePending={(id) => {
        const p = pending.current
        if (p?.id !== id) return undefined
        pending.current = null
        return p.text
      }}
      onSummary={onSummary}
      onBusy={(b) => setBusyId(b ? sessionId : undefined)}
      refresh={refresh}
    /></>
  )
}

export function RealApp({ hash }: { hash: string }) {
  const uid = getUserId()
  const sessionId = hash.match(/^#\/c\/([^?]+)/)?.[1]
  const id = sessionId && decodeURIComponent(sessionId)

  useEffect(() => {
    document.title = 'Ven:Fit'
    if (!uid && hash !== '#/login') location.replace('#/login')
    else if (uid && !id && hash !== '#/home' && hash !== '#/login') location.replace('#/home')
  }, [uid, id, hash])

  if (!uid || hash === '#/login') return <Login />
  return <Workspace sessionId={id || undefined} />
}
