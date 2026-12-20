// VDF 통신 약정의 SAP형 OData와 ERP 메일 API.
import type { User } from '../shared/contract.ts'

const BASE = (process.env.VDF_API_BASE ?? 'http://127.0.0.1:8101').replace(/\/(?:api\/?)?$/, '')
const KEY = process.env.VDF_API_KEY ?? 'vdf-demo-key'
export const VDF_WEB = process.env.VDF_WEB_URL ?? 'http://127.0.0.1:8100'

type ErrorBody = { error?: { code?: string; message?: string | { value: string }; details?: { receipt?: ErpReceipt; PurchaseRequisition?: string } } }

export class ErpError extends Error {
  status: number
  body?: ErrorBody
  constructor(status: number, message: string, body?: ErrorBody) {
    super(message)
    this.status = status
    this.body = body
  }
}

async function request<T>(user: User, path: string, body?: unknown, match?: string) {
  let res: Response
  try {
    res = await fetch(BASE + path, {
      method: body === undefined ? 'GET' : 'POST',
      headers: { 'X-Api-Key': KEY, 'X-Erp-User': user.erpUser, ...(body ? { 'Content-Type': 'application/json' } : {}), ...(match ? { 'If-Match': match } : {}) },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(8000),
    })
  } catch {
    throw new ErpError(0, 'VDF ERP 응답을 받지 못했어요.')
  }
  const data = await res.json().catch(() => undefined) as (T & ErrorBody) | undefined
  if (!res.ok) {
    const msg = data?.error?.message
    throw new ErpError(res.status, (typeof msg === 'object' ? msg.value : msg) ?? `ERP 오류 ${res.status}`, data)
  }
  if (!data) throw new ErpError(0, 'VDF ERP 응답 본문을 확인하지 못했어요.')
  return { data, etag: res.headers.get('ETag') ?? undefined }
}

const PR = 'API_PURCHASEREQ_PROCESS_SRV/A_PurchaseRequisition'
const PRODUCT = 'API_PRODUCT_SRV/A_Product'
const PARTNER = 'API_BUSINESS_PARTNER/A_Supplier'
const INFO = 'API_INFORECORD_PROCESS_SRV'
const MOCK = 'ZMOCK_PROCUREMENT_SRV'
const RFQ = 'API_RFQ_PROCESS_SRV/A_RequestForQuotation'
const QUOTE = 'API_QTN_PROCESS_SRV/A_SupplierQuotation'
const path = (entity: string) => '/sap/opu/odata/sap/' + entity
const literal = (value: string) => `'${value.replaceAll("'", "''")}'`
const key = (value: string) => `(${encodeURIComponent(literal(value))})`

async function list<T>(user: User, entity: string, filter: Record<string, string> = {}, top?: number) {
  const query = new URLSearchParams()
  if (Object.keys(filter).length) query.set('$filter', Object.entries(filter).map(([k, v]) => `${k} eq ${literal(v)}`).join(' and '))
  if (top) query.set('$top', String(top))
  return (await request<{ d: { results: T[] } }>(user, path(entity) + '?' + query)).data.d.results
}

async function entity<T>(user: User, name: string, body?: unknown) {
  const { data, etag } = await request<{ d: T }>(user, path(name), body)
  return { data: data.d, etag }
}

export const prNumber = (value: string) => {
  if (!/^(?:PR-)?[0-9]{1,10}$/.test(value)) throw new Error('구매요청 번호를 확인해 주세요.')
  return value.replace(/^PR-/, '').padStart(10, '0')
}
export const itemNumber = (value: number) => String(value).padStart(5, '0')
export const prKey = (value: string) => `PR-${Number(value)}`
const date = (value?: string | null) => value ? new Date(Number(value.slice(6, -2))).toISOString().slice(0, 10) : null
const odataDate = (value: string) => `/Date(${Date.parse(value)})/`
const koreaDate = () => new Date().toLocaleDateString('sv-SE', { timeZone: 'Asia/Seoul' })

export type ErpItem = { code: string; name: string; specification: string; uom_code: string; pack_uom_code: string | null; pack_qty_milli: number | null }
export type ErpLine = { line_no: number; item_code: string | null; item_name: string; specification: string; uom: string; requested: number; remaining: number; need_by: string | null }
export type ErpPr = { request_key: string; need_by: string; title: string; status: { code: string; label: string }; lines: ErpLine[] }
export type ErpPrice = { supplier: string; supplier_name: string; unit_minor: number; minimum_qty_milli: number; lead_days: number }
export type ErpSupplier = { code: string; name: string; active: boolean }
type Product = { Product: string; BaseUnit: string }
type Description = { Product: string; ProductDescription: string }
type Specification = { Product: string; Specification: string }
type Unit = { Product: string; AlternativeUnit: string; QuantityNumerator: string; QuantityDenominator: string }
type Supplier = { Supplier: string; SupplierName: string; PurchasingIsBlocked: boolean }
type SupplierOrg = { Supplier: string; PurchasingIsBlockedForSupplier: boolean }
type Contact = { ContactCode: string; ContactName: string; EmailAddress: string }
type Info = { PurchasingInfoRecord: string; Supplier: string }
type Price = { ConditionRecord: string; Currency: string; UnitPrice: string; MinimumQuantity: string; LeadDays: number }
type Validity = { ConditionValidityStartDate: string | null; ConditionValidityEndDate: string | null }
type PrHeader = { PurchaseRequisition: string; PurReqnDescription: string; to_PurchaseReqnItem: { results: PrItem[] } }
type PrItem = { PurchaseRequisition: string; PurchaseRequisitionItem: string; Material: string | null; PurchaseRequisitionItemText: string | null; RequestedQuantity: string; BaseUnit: string; DeliveryDate: string | null; ProcurementStatus: string }
type PrDraft = { title: string; external_id: string; need_by: string; lines: { item_code: string; qty: number; need_by: string }[] }
type RfqItem = { RequestForQuotationItem: string; PurchaseRequisition: string; PurchaseRequisitionItem: string }
type QuoteHeader = { SupplierQuotation: string; QTNLifecycleStatus: string }
type QuotationHistory = { ExternalReference: string; SupplierQuotation: string; Revision: number; SnapshotKey: string }
export type QuoteItem = RfqItem & { ExternalItemID: string; OrderQuantityUnit: string; ScheduleLineDeliveryDate: string; ScheduleLineOrderQuantity: string; PriceBasisQuantity: string; NetPriceAmount: string; QuotedTotalAmount: string }
export type AwardItem = Omit<RfqItem, 'RequestForQuotationItem'> & { SupplierQuotationItem: string; AwardedQuantity: string }
export type QuoteWrite = { ExternalReference: string; ApprovalReference: string; RequestForQuotation: string; Supplier: string; SupplierQuotationExternalID: string; Currency: string; QuotationSubmissionDate: string; SourceReference?: string; SupplierQuotation?: string; Items: QuoteItem[] }
export type AwardWrite = { ExternalReference: string; ApprovalReference: string; SupplierQuotation: string; Revision: number; Note: string; Items: AwardItem[] }
export type ErpReceipt = { ExternalReference: string; Operation: 'QUOTE' | 'AWARD'; Status: 'accepted' | 'rejected'; SupplierQuotation: string | null; Revision: number | null; SnapshotKey: string | null; Items: (AwardItem | (QuoteItem & { SupplierQuotationItem: string }))[]; ReceivedAt: string; LogMessage: { LogMessageCode: string; LogMessageText: string }[] }
export type ErpMail = { id: number; revision: number; request_for_quotation: string | null; message_id: string | null; delivery_status: 'not_sent' | 'pending' | 'unknown' | 'failed' | 'accepted'; last_error: string | null }
export type InboxMail = { id: number; request_for_quotation: string | null; link_state: 'linked' | 'unlinked'; supplier: string | null; subject: string; body: string; sender: string; received_at: string; in_reply_to: string | null; attachments: { filename: string }[] }

function asPr(header: PrHeader, items: PrItem[], products: ErpItem[]): ErpPr {
  const label = items[0]?.ProcurementStatus ?? '상태 확인 필요'
  const code = ({ '등록': '10', '1차 승인(팀장)': '20', '2차 승인(구매팀)': '30' } as Record<string, string>)[label] ?? ''
  return {
    request_key: prKey(header.PurchaseRequisition), title: header.PurReqnDescription, status: { code, label },
    need_by: items.map((item) => date(item.DeliveryDate)).filter(Boolean).sort()[0] ?? '',
    lines: items.map((item) => {
      const product = products.find((p) => p.code === item.Material)
      return {
        line_no: Number(item.PurchaseRequisitionItem), item_code: item.Material,
        item_name: item.PurchaseRequisitionItemText || product?.name || item.Material || '',
        specification: product?.specification ?? '', uom: item.BaseUnit, need_by: date(item.DeliveryDate),
        // SAP형 PR 조회는 요청 수량을 제공한다. 가용 수량은 RFQ 발송과 선정에서 ERP가 검증한다.
        requested: Number(item.RequestedQuantity), remaining: Number(item.RequestedQuantity),
      }
    }),
  }
}

export const vdf = {
  ping: async (user: User) => { await list<Product>(user, PRODUCT, {}, 1); return true },
  async items(user: User, q: string): Promise<ErpItem[]> {
    const [products, descriptions, specs, units] = await Promise.all([
      list<Product>(user, PRODUCT), list<Description>(user, PRODUCT + 'Description', { Language: 'KO' }),
      list<Specification>(user, MOCK + '/A_ProductSpecification'), list<Unit>(user, PRODUCT + 'UnitsOfMeasure'),
    ])
    return products.map((p) => {
      const pack = units.find((u) => u.Product === p.Product)
      return {
        code: p.Product, name: descriptions.find((d) => d.Product === p.Product)?.ProductDescription ?? p.Product,
        specification: specs.find((s) => s.Product === p.Product)?.Specification ?? '', uom_code: p.BaseUnit,
        pack_uom_code: pack?.AlternativeUnit ?? null,
        pack_qty_milli: pack ? Number(pack.QuantityNumerator) * 1000 / Number(pack.QuantityDenominator) : null,
      }
    }).filter((p) => [p.code, p.name, p.specification].some((field) => field.toLowerCase().includes(q.toLowerCase())))
  },
  async prs(user: User) {
    const [heads, lines, products] = await Promise.all([list<PrHeader>(user, PR + 'Header'), list<PrItem>(user, PR + 'Item'), vdf.items(user, '')])
    return heads.map((h) => asPr(h, lines.filter((l) => l.PurchaseRequisition === h.PurchaseRequisition), products))
  },
  async pr(user: User, number: string) {
    const [{ data: head }, products] = await Promise.all([entity<PrHeader>(user, PR + 'Header' + key(prNumber(number))), vdf.items(user, '')])
    return asPr(head, head.to_PurchaseReqnItem.results, products)
  },
  async createPr(user: User, draft: PrDraft) {
    const products = await vdf.items(user, '')
    const { data: head } = await entity<PrHeader>(user, PR + 'Header', {
      PurchaseRequisitionType: 'ZMNT', PurReqnDescription: draft.title.slice(0, 40),
      to_PurchaseReqnItem: draft.lines.map((line, index) => ({
        PurchaseRequisitionItem: itemNumber((index + 1) * 10), Material: line.item_code,
        BaseUnit: products.find((p) => p.code === line.item_code)?.uom_code,
        RequestedQuantity: String(line.qty), DeliveryDate: odataDate(line.need_by),
        PurReqnExternalReference: draft.external_id, PurReqnExternalSystemId: 'VENFIT', PurReqnItemExternalReference: String(index + 1),
      })),
    })
    return asPr(head, head.to_PurchaseReqnItem.results, products)
  },
  async suppliers(user: User): Promise<ErpSupplier[]> {
    const [suppliers, orgs] = await Promise.all([list<Supplier>(user, PARTNER), list<SupplierOrg>(user, PARTNER + 'PurchasingOrg')])
    return suppliers.map((s) => ({
      code: s.Supplier, name: s.SupplierName, active: !s.PurchasingIsBlocked && !orgs.find((o) => o.Supplier === s.Supplier)?.PurchasingIsBlockedForSupplier,
    }))
  },
  contacts: (user: User, supplier: string) => list<Contact>(user, MOCK + '/A_SupplierContact', { Supplier: supplier }),
  async prices(user: User, item: string): Promise<ErpPrice[]> {
    const [infos, suppliers] = await Promise.all([list<Info>(user, INFO + '/A_PurchasingInfoRecord', { Material: item }), vdf.suppliers(user)])
    const today = koreaDate()
    const rows = await Promise.all(infos.map(async (info) => {
      const conditions = await list<Price>(user, MOCK + '/A_PurchasingPriceCondition', { PurchasingInfoRecord: info.PurchasingInfoRecord })
      const valid = await Promise.all(conditions.filter((p) => p.Currency === 'KRW').map(async (p) => {
        const [range] = await list<Validity>(user, INFO + '/A_PurgInfoRecdPrcgCndnValidity', { ConditionRecord: p.ConditionRecord })
        const start = date(range?.ConditionValidityStartDate) ?? ''
        const end = date(range?.ConditionValidityEndDate) ?? '9999-12-31'
        return { p, start, active: !!range && start <= today && today <= end }
      }))
      const p = valid.filter((v) => v.active).sort((a, b) => b.start.localeCompare(a.start))[0]?.p
      return p ? { supplier: info.Supplier, supplier_name: suppliers.find((s) => s.code === info.Supplier)?.name ?? info.Supplier, unit_minor: Number(p.UnitPrice), minimum_qty_milli: Number(p.MinimumQuantity) * 1000, lead_days: p.LeadDays } : undefined
    }))
    return rows.filter((p) => p !== undefined)
  },
  rfq: (user: User, no: string) => entity<{ RFQLifecycleStatus: string }>(user, RFQ + key(no)),
  rfqItems: (user: User, no: string, pr: string) => list<RfqItem>(user, RFQ + 'Item', { RequestForQuotation: no, PurchaseRequisition: pr }),
  quote: (user: User, no: string) => entity<QuoteHeader>(user, QUOTE + key(no)),
  quoteHistory: (user: User, ref: string) => list<QuotationHistory>(user, MOCK + '/A_SupplierQuotationHistory', { ExternalReference: ref }),
  receipt: async (user: User, ref: string) => (await list<ErpReceipt>(user, MOCK + '/A_IntegrationDocument', { ExternalReference: ref }))[0],
  recordQuote: async (user: User, body: QuoteWrite, match?: string) => (await request<ErpReceipt>(user, path(MOCK + '/SupplierQuotationS4Request_In'), body, match)).data,
  recordAward: async (user: User, body: AwardWrite, match: string) => (await request<ErpReceipt>(user, path(MOCK + '/RecordAward'), body, match)).data,
  createMail: async (user: User, body: unknown) => (await request<ErpMail>(user, '/api/mail/documents', body)).data,
  approveMail: async (user: User, id: number, body: unknown) => (await request<ErpMail>(user, `/api/mail/documents/${id}/approve`, body)).data,
  dispatchMail: async (user: User, id: number, body: unknown) => (await request<ErpMail>(user, `/api/mail/documents/${id}/dispatch`, body)).data,
  mail: async (user: User, id: number) => (await request<ErpMail>(user, `/api/mail/documents/${id}`)).data,
  inbox: async (user: User) => (await request<InboxMail[]>(user, '/api/mail/inbox')).data,
  inboxMail: async (user: User, id: number) => (await request<InboxMail>(user, `/api/mail/inbox/${id}`)).data,
}
