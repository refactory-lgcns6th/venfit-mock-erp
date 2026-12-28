import { Card, KV } from '../components/ui'

const item = '설비용 필터 10개'
const spec = '300 × 300 mm'
const deadline = '12월 24일'
const replyDeadline = '12월 18일 18:00'

const suppliers = [
  { name: '공급사 A', type: '기존 거래처', reason: '같은 규격 납품 이력이 있어요.' },
  { name: '공급사 B', type: '기존 거래처', reason: '필터류 거래 이력이 있어요.' },
  { name: '공급사 C', type: '신규 후보', reason: '요청한 규격을 취급해요.' },
  { name: '공급사 D', type: '신규 후보', reason: '설비 교체용 필터를 취급해요.' },
  { name: '공급사 E', type: '신규 후보', reason: '같은 규격의 제품이 있어요.' },
]

const quotes = [
  { name: '공급사 A', price: '48,000원', delivery: '12월 27일', result: '희망일 초과' },
  { name: '공급사 C', price: '50,000원', delivery: '12월 23일', result: '조건 충족' },
]

type Message = { role: 'user' | 'assistant'; text: string }
type Stage = {
  id: string
  label: string
  title: string
  summary: string
  messages: Message[]
}

export const purchaseStages: Stage[] = [
  {
    id: 'enterprise-request', label: '구매요청 접수', title: '필요한 물품을 채팅에 남겨요.',
    summary: '벤핏이 빠진 정보를 묻고, 구매팀이 확인할 수 있게 ERP에 등록해요.',
    messages: [
      { role: 'user', text: item + ' 필요해요.' },
      { role: 'assistant', text: '필터 규격과 언제까지 필요한지 알려주세요.' },
      { role: 'user', text: spec + '이고, ' + deadline + '까지 필요해요.' },
      { role: 'assistant', text: '구매요청을 ERP에 등록했어요. 구매팀에서도 확인할 수 있어요.' },
    ],
  },
  {
    id: 'enterprise-suppliers', label: '공급사 추천', title: '견적 받을 업체를 찾는 일부터 덜어요.',
    summary: '거래 이력과 품목 규격을 바탕으로 후보와 추천 이유를 보여줘요.',
    messages: [
      { role: 'user', text: '이 필터 견적 받을 업체를 찾아줘.' },
      { role: 'assistant', text: '같은 규격을 납품한 거래처와 신규 후보를 합쳐 5곳을 찾았어요.' },
    ],
  },
  {
    id: 'enterprise-draft', label: '견적요청서 작성', title: '업체를 고르면 메일 초안이 준비돼요.',
    summary: '품목과 회신 기한이 채워져 있어요. 담당자가 확인한 뒤 발송해요.',
    messages: [
      { role: 'user', text: 'A사와 C사에 보낼 견적요청 메일을 준비해줘.' },
      { role: 'assistant', text: '두 업체에 보낼 초안을 작성했어요. 수신 업체와 회신 기한을 확인해 주세요.' },
    ],
  },
  {
    id: 'enterprise-compare', label: '견적 비교와 재추천', title: '메일 두 통을 한눈에 비교해요.',
    summary: '회신에서 단가와 납기를 뽑아 나란히 보고, 조건에 맞는 업체를 다시 추천받아요.',
    messages: [
      { role: 'user', text: '회신 온 견적을 비교해줘.' },
      { role: 'assistant', text: 'A사와 C사가 메일로 회신했어요. 단가와 납기를 비교표에 정리했어요.' },
    ],
  },
  {
    id: 'enterprise-approval', label: '구매 담당자 승인', title: '업체 선정과 견적 전송을 한 번에 승인해요.',
    summary: '선정 결과와 이유는 벤핏에 남고, 전송 대상 업체별 최종 유효 견적은 ERP에 기록돼요.',
    messages: [
      { role: 'user', text: 'C사를 선택할게. ERP에 보낼 견적을 보여줘.' },
      { role: 'assistant', text: 'A사와 C사의 최종 견적을 확인하고 전송을 승인해 주세요.' },
    ],
  },
]

function SupplierResult() {
  return (
    <Card title="추천 공급사 5곳" meta={item}>
      <ul className="enterprise-suppliers">
        {suppliers.map(({ name, type, reason }) => (
          <li key={name}><strong>{name}</strong><span>{type}</span><p>{reason}</p></li>
        ))}
      </ul>
    </Card>
  )
}

function QuoteReviewResult() {
  return (
    <Card title="회신 견적 비교" meta={deadline + ' 입고 희망'}>
      <div className="enterprise-review-table">
        <table className="num">
          <caption className="sr">{item} 견적</caption>
          <thead><tr><th scope="col">공급사</th><th scope="col">단가</th><th scope="col">납기</th><th scope="col">요청 조건</th></tr></thead>
          <tbody>
            {quotes.map(({ name, price, delivery, result }) => (
              <tr key={name}><th scope="row">{name}</th><td>{price}</td><td>{delivery}</td><td>{result}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="enterprise-quote-recommendation"><strong>회신 기반 추천</strong> 공급사 C가 희망 입고일을 맞출 수 있어요.</p>
    </Card>
  )
}

export function PurchaseStageResult({ id, approved, onApprove }: {
  id: string
  approved: boolean
  onApprove: () => void
}) {
  switch (id) {
    case 'enterprise-request':
      return (
        <Card title="구매요청 접수 완료" meta="ERP 등록 완료">
          <div className="card-body">
            <KV rows={[[ '요청 품목', item ], [ '규격과 희망일', spec + ' / ' + deadline ], [ '다음 담당', '구매팀' ]]} />
          </div>
        </Card>
      )
    case 'enterprise-suppliers':
      return <SupplierResult />
    case 'enterprise-draft':
      return (
        <Card title="견적요청 메일 초안" meta={approved ? '시연 발송 완료' : '승인 대기'}>
          <div className="card-body">
            <KV rows={[[ '받는 업체', '공급사 A, 공급사 C' ], [ '요청 품목', item ], [ '회신 기한', replyDeadline ]]} />
          </div>
          <div className="enterprise-approval-controls">
            <button type="button" className="landing-secondary enterprise-approval-action" aria-disabled={approved}
              onClick={onApprove}>
              {approved ? '메일 발송 승인 완료' : '메일 발송 승인'}
            </button>
            <p className="sr" role="status">{approved ? '시연 견적요청 메일 두 건 발송 완료' : ''}</p>
          </div>
        </Card>
      )
    case 'enterprise-compare':
      return <QuoteReviewResult />
    case 'enterprise-approval':
      return (
        <Card title="업체 선정 및 ERP 전송" meta={approved ? '시연 ERP 접수 완료' : '승인 대기'}>
          <div className="card-body">
            <KV rows={[[ '벤핏 선정 기록', '공급사 C (희망 입고일 충족)' ]]} />
            <p className="enterprise-quote-recommendation"><strong>ERP 전송 견적</strong> 업체별 단가와 납기</p>
            <KV rows={quotes.map(({ name, price, delivery }) => [name, price + ' / ' + delivery])} />
            {approved && <KV rows={[[ '시연 접수번호', 'A사 001 / C사 002' ]]} />}
          </div>
          <div className="enterprise-approval-controls">
            <button type="button" className="landing-secondary enterprise-approval-action" aria-disabled={approved}
              onClick={onApprove}>
              {approved ? '선정 및 전송 승인 완료' : '선정 및 전송 승인'}
            </button>
            <p className="sr" role="status">{approved ? '시연 ERP 접수 완료, 공급사 A와 C의 견적 2건' : ''}</p>
          </div>
        </Card>
      )
    default:
      return null
  }
}
