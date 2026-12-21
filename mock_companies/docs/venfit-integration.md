# 벤핏 연결 대응표

벤핏 팀이 두 mock 회사에 어댑터를 붙일 때 보는 표입니다. 두 회사는 일부러 API 모양이 다릅니다. 벤핏 쪽 어댑터가 회사마다 다른 모양을 같은 내부 형식으로 바꾸는 구조를 전제로 합니다.

## 접속 정보

아래 예시 값(`C01/IC/park`, `E2001`, `PR-1042` 등)은 **시연 데이터**입니다. 시연 데이터는 `python -B run.py --reset --demo`나 compose의 `MOCK_ERP_DEMO=1`로 넣습니다. 그냥 띄우면 회사와 관리자 계정만 있는 빈 ERP이고, 사용자·품목·거래처는 고객사 관리자가 등록합니다. 계약(주소, 헤더, 요청·응답 모양)은 어느 쪽이든 같습니다. `run.py`, `docker compose`, kind(`deploy/local-up.ps1`) 어느 것으로 띄워도 주소가 같습니다.

| 항목 | VDF디스플레이 (B형) | 도담푸드 (K-ERP형) |
| --- | --- | --- |
| 기본 주소 | `http://127.0.0.1:8101` | `http://127.0.0.1:8201` |
| 직원 인증 | SAP형 OAuth 2.0 인가 코드 → `Authorization: Bearer <access_token>` | 이카운트형 Zone·OAPILogin → 업무 경로 `/erp/…?SESSION_ID=…` |
| 연동 조회 계정 | 통신 사용자 `VENFIT_COMM`, HTTP Basic | 사원 `E0900`, API 인증키로 세션 발급 |
| 권한 모델 | 역할 3종 (requester · buyer · approver) + 회사·사업장 범위 | 사번 × 사업장 × 메뉴 × 행위 |
| 범위 밖 문서 | `404` (존재 여부도 숨김) | 권한 없으면 `403`, 문서 없으면 `404` |
| 요청 키 | `PR-1042` (숫자 ID에 접두어) | `QP20261201001` (품의번호) |
| 요청 상태 | `status.code` 10 등록 → 20 1차 승인(팀장) → 30 2차 승인(구매팀). 코드는 그대로이고 이름만 바뀌었습니다(2026-12-07) | `approval_state` draft → submitted → approved / rejected, 종결은 `closed` 따로 |

**외부 API는 아래에 명시한 경로만 엽니다.** 1차·2차 승인, 견적요청서(`/rfqs`)·작성 정책(`/rfq-policy`)·첨부 내려받기(`/attachments`), 직원용 회신 등록, 발주 확정·취소, 발주 등록, 입고는 회사 직원이 직원용 진입점(VDF 8100, 도담 8200)에서 처리합니다. 허용 목록은 각 회사 `gateway/app.py`의 `VENFIT_ROUTES`입니다.

VDF 메일은 견적요청(RFQ) 메일만 만들 수 있습니다. 발주서 메일은 ERP 구매 담당자가 보내는 것이라 외부 API에서 만들기(`POST /mail/documents`에 `template: "PO"`), 승인, 발송 모두 `403`입니다. 이 경로의 기존 호출(`template` 없이 `order_id`만)은 그대로 RFQ 메일입니다.

## 연동 인증

- **VDF 직원**은 `GET /sap/bc/sec/oauth2/authorize`에 `response_type=code`, `client_id`, 등록된 `redirect_uri`, 공백으로 구분한 서비스 scope와 `state`를 전달해 동의 화면을 엽니다. 화면에서 로그인해 허용하면 같은 경로의 폼 POST가 콜백에 `code`와 `state`를 돌려줍니다. 거부 시에는 `error=access_denied`가 돌아옵니다. 등록된 콜백과 정확히 일치해야 합니다.
- **VDF 어댑터**는 `POST /sap/bc/sec/oauth2/token`에 HTTP Basic 클라이언트 인증과 URL 인코딩 폼을 보냅니다. 발급은 `grant_type=authorization_code`, `code`, `redirect_uri`를 쓰고 갱신은 `grant_type=refresh_token`, `refresh_token`을 씁니다. 인가 코드는 60초·1회용이고 액세스 토큰은 최대 1시간 유효합니다. 비밀번호 초기화 또는 계정 잠금 시 해당 직원의 동의가 철회됩니다. 실패 시 `invalid_grant`, `invalid_scope`, `unsupported_grant_type`은 400, `invalid_client`는 401입니다. 등록값은 `VDF_OAUTH_CLIENT_ID`(기본 `VENFIT`), `VDF_OAUTH_CLIENT_SECRET`(기본 `venfit-demo-secret`), `VDF_OAUTH_REDIRECT_URI`(기본 `http://127.0.0.1:3000/erp/vdf/callback`), `VDF_OAUTH_SIGNING_KEY`입니다.
- **VDF 업무 호출**은 자격이 없거나 동의가 철회되면 401(`WWW-Authenticate: Bearer`), scope나 역할이 맞지 않으면 403입니다. OData 및 메일 POST 전에 해당 서비스 루트(메일은 `/api/mail`)에서 `GET`에 `X-CSRF-Token: Fetch`를 보내고, 응답 헤더 값을 POST에 넣습니다. CSRF 실패 응답은 403, `X-CSRF-Token: Required`, `CSRF Token required`입니다. 조회 전용 통신 사용자는 HTTP Basic으로 호출합니다(시연 비밀번호 `Comm!2026`). 이 계정은 소속 사업장과 관계없이 회사 전체 사업장의 조회 경로(OData, 메일 조회)를 읽고, 쓰기는 403입니다.
- **도담 어댑터**는 `POST /OAPI/V2/Zone`에 `COM_CODE`를 보내 `Data.ZONE`과 `Data.DOMAIN`을 받습니다. 없는 회사는 HTTP 200, `Data.EMPTY_ZONE: true`입니다. 같은 gateway의 `POST /OAPI/V2/OAPILogin`에 `COM_CODE`, `USER_ID`, `API_CERT_KEY`, `LAN_TYPE`, `ZONE`을 보내 `Data.Datas.SESSION_ID`를 받습니다. 로그인 실패는 HTTP 500 및 `Status: "500"`, `Data.name`, `Data.message`입니다. 업무 API는 `?SESSION_ID=…`로 호출하며 세션 만료, 잠금, 키 재발급 후에는 401입니다. 사원은 직원 화면에서 API 인증키를 발급하고, 조회 전용 `E0900`은 시연 키 `E0900-DEMO-KEY`를 씁니다.

**Mock 가정.** VDF는 OData 서비스명과 `ZMOCK_MAIL_SRV`를 scope ID로 사용합니다. 조회용 통신 사용자는 Basic을 사용합니다. 최초 동의부터 30일이 지나면 동의와 갱신한 토큰이 함께 만료됩니다. 인가 코드는 프로세스 메모리에 저장하고, CSRF는 쿠키 없이 자격과 서비스에 묶습니다. 서명 키를 생략하면 프로세스 시작 시 새 키를 생성합니다. 도담의 존은 `D1`이고 세션은 프로세스에 저장되며 기본 유휴 수명 `DODAM_SESSION_IDLE_MIN=30`은 업무 호출마다 연장합니다. 로그인 오류의 세부 이름·메시지는 시연용 값입니다. 근거는 `R1-sap.md` 6절과 `R2-korean-erp.md`의 ‘mock에 바로 쓸 값’입니다.

## 수행계획서 v1.0 시나리오와 대응

| 벤핏이 하는 일 | VDF디스플레이 | 도담푸드 |
| --- | --- | --- |
| 품목 규격·포장 조회 | `GET /master/items?q=` → `pack_uom_code`·`pack_qty_milli` | `GET /master/sites/IC/items` (검색 없음, 어댑터가 거름) → `pack_uom_code`·`pack_qty_milli` |
| 담당자 권한 확인 | `GET /master/me` (role) | `GET /master/sites/IC/me` (permissions) |
| 기존 거래처 목록·거래 가능 상태 | `GET /master/suppliers` → `active` (1/0) | `GET /master/sites/IC/vendors` → `use_yn` (Y/N) |
| 단가 | `GET /master/prices?item=&on=` (거래처별 유효기간 단가) | `GET /master/sites/IC/prices?item=&on=` (공통·거래처 단가 이력) |
| 구매 이력·직전 단가·납기 실적 | `GET /purchase/purchase-history?item=` → `awarded_at`, `qty`, `unit_minor`, `delivery_on`(약속 납기) | `GET /purchase/sites/IC/purchase-history?item=` → `ordered_on`, `ordered`, `unit_price_minor`, `received`·`last_received_at`(입고 반영) |
| **시나리오 02 PR 등록** (FR-02, 쓰기 ①) | `POST /purchase/purchase-requests` 요청자 계정으로. 요청 키 `external_id` | `POST /purchase/sites/IC/approval-requests` 요청자 사번으로 (`submit: true`면 상신까지). 요청 키 `interface_key` |
| 요청 목록·상세, 품목별 잔량 | `GET /purchase/purchase-requests[/{key}]` → `lines[].requested/ordered/remaining`. 요청 키로 찾기 `?external_id=` | `GET /purchase/sites/IC/approval-requests[/{no}]` → `lines[].requested/ordered/remaining`. 연계 키로 찾기 `?interface_key=` |
| 견적요청 메일 | 회사 메일 서비스 사용 가능: `POST /mail/documents` → `GET /mail/documents/{id}` → `approve` → `dispatch` (초안 수정 `PUT`은 직원용에서만) | 회사 ERP에 메일 기능 없음 (벤핏 쪽에서 처리) |
| 추천 견적에 넣을 견적 ID | `GET /purchase/purchase-requests/{key}/offers` (회신 견적 비교, `offer_ids`로 보낼 때만) | (견적 내용 자체를 보내므로 필요 없음) |
| **시나리오 07 견적정보 전송** (FR-15, 쓰기 ②) | `POST /purchase/quote-handoffs`: 견적 내용(`offers`) 또는 ERP에 등록된 견적 ID(`offer_ids`) 중 하나를 순위대로 | `POST /purchase/sites/IC/quote-inbox` (견적 내용 자체를 순위대로) |
| 발주 결과 조회 | `GET /purchase/purchase-requests/{key}`의 `documents[].state == purchase` | `GET /purchase/sites/IC/purchase-orders?request_no=` |
| PR 상신 | (등록 즉시 `10 등록`) | `POST /purchase/sites/IC/approval-requests/{no}/submit` |
| 보낸 추천 견적·ERP 접수번호 조회 | `GET /purchase/quote-handoffs?request_key=` → `receipt_no` | `GET /purchase/sites/IC/quote-inbox?request_no=` → `receipt_no` |

두 회사 모두 추천 견적을 받아도 **발주는 만들지 않습니다.** 발주는 각 회사 ERP에서 구매 담당자가 확정합니다.

## 공급사 견적 등록과 접수 조회 (#67·#69)

| 목적 | VDF (`/api` 뒤) | 도담 (`/erp` 뒤) |
| --- | --- | --- |
| 업체별 견적판 등록 | `POST /purchase/purchase-requests/{key}/quotes` · 구매자, PR 2차 승인 | `POST /purchase/sites/{site}/approval-requests/{no}/quotes` · `QT_IN/create`, 승인·미종결 품의 |
| 외부 참조로 접수 조회 | `GET /purchase/integration-documents/quote/{external_ref}` · 구매자, 로그인 회사·사업장 | `GET /purchase/sites/{site}/integration-documents/quote/{external_ref}` · 해당 사업장 `QT_IN/read` |

한 요청에 공급사 한 곳의 견적판 한 개를 보냅니다. VDF 예시에서 도담은 `supplier` 대신 `vendor_code`, 선택 단가 `unit_minor` 대신 `unit_price_minor`, 선택 원본번호 `external_number` 대신 `quote_no`를 사용합니다.

```json
{
  "external_ref": "quote-1001",
  "supplier": "V01",
  "currency": "KRW",
  "source_ref": "quotes/supplier-1001.pdf",
  "lines": [
    {
      "request_line": 1,
      "offered_qty_milli": 10000,
      "quoted_total_minor": 125000,
      "lead_days": 5
    }
  ]
}
```

- 수량은 1/1000 정수, 금액은 통화 최소 단위 정수입니다. `quoted_total_minor`는 원 요청 수량에 대한 공급사 제시 최종 금액입니다. 납기는 `delivery_on`(YYYY-MM-DD) 또는 `lead_days` 중 하나 이상을 보냅니다. 원본번호·`valid_till`·`source_ref`·단가는 확인된 경우 보냅니다. 통화 생략 시 기본값은 `KRW`입니다.
- 성공 응답은 `status: "accepted"`, `erp_registration_no`(견적판 ID 문자열), `revision`, `request_no`(VDF는 PR 번호), `vendor`와 실제 저장 행을 돌려줍니다. 행마다 `request_line`, `erp_line_ref`, `basis_qty_milli` 및 금액·납기가 있습니다. 최신 견적판의 공급사 문서에 포함된 행을 수정하려면 새 `external_ref`와 `previous_external_ref`를 보냅니다. 이전 참조로 이전 판을 조회할 수 있습니다.
- `external_ref`는 대소문자를 구분하는 영문·숫자·하이픈·밑줄 1~64자입니다. 최초 등록은 `201`, 같은 참조로 같은 내용을 보내면 `200`과 기존 견적판, 같은 참조로 내용이 다르면 `409 EXTERNAL_REF_CONFLICT`입니다.
- 문서 한 건의 행들은 함께 처리합니다. 예를 들어 존재하지 않는 원 요청 행을 보내면 문서를 저장하지 않고 `422 REQUEST_LINE_NOT_FOUND`와 문제 행을 기록합니다. GET은 `200`과 `status: "rejected"`, `error.code`·`error.message`·해당되는 경우 `error.request_line`을 반환합니다. 미확인 참조는 `404`입니다. 인증·권한·형식 오류와 일시 장애는 새 접수 기록을 남기지 않습니다.

견적 접수에서 발주 확정과 메일 발송은 발생하지 않습니다. 외부 참조 조회는 mock ERP가 제공하는 접수 확인 경로입니다.

## 2026-12-07에 더한 선택 필드

두 회사의 구매요청과 견적요청이 Ven:Fit 가상 고객사의 **구매요청서 양식과 견적요청서(RFQ) 작성 정책**을 따르게 바뀌었습니다. 경로, 기존 필드, 요청 키(`PR-1042`, `QP…`)는 그대로입니다. 아래 필드는 모두 **선택**이라 보내지 않아도 예전처럼 동작합니다.

| 어디 | VDF디스플레이 | 도담푸드 |
| --- | --- | --- |
| PR 등록 요청 | `title`, `doc_type`(ZMNT·ZCON·ZCAP·ZDEV, 없으면 ZMNT), `remark`, `attachments:[{filename, mime_type, content_base64}]`(파일 하나 4MB), `lines[].need_by·equipment·note` | 같은 이름. `doc_type`이 없으면 ZCON |
| 미등록 자재 | `item_code` 대신 `item_name`, `specification`, `uom` | `item_code` 대신 `item_name`, `spec`, `uom_code` |
| PR 응답 | `title`(없으면 `reason`), `doc_type:{code,label}`, `dept`, `purchasing_dept`, `remark`, `lines[].need_by·equipment·note`. 상세는 `rfqs`, `attachments`(내용 없이 목록), `approvals`(1차·2차 승인 이력) | `title`, `doc_type`, `dept`, `purchasing_org`, `remark`, `lines[].uom_code·need_by·equipment·note`. 상세는 `rfqs`, `attachments`, `history`(작성·상신·승인·반려·종결·자재지정) |
| 회신 견적 비교·추천 견적 | `offers[]`에 **그 PR의 품목만** 담습니다. 한 견적요청서가 여러 PR을 묶을 수 있어서입니다. 그 PR 품목이 하나도 없는 견적은 빠집니다. 새 필드는 `request_keys`, `rfq`, `rfq_type`, `currency`, `payment_terms`, `shipping_minor`, `tax_included`, `meets`, `exceptions`, `attrs`, `lines[].is_substitute·offered_product·maker·model_no·moq_milli·note·attrs`, `total.charges_minor`(배송비 + 설치비 같은 유형별 비용) | (해당 없음) |
| 발주 조회 | (그대로) | `lines[].price_basis`에 `quote`(ERP에서 받은 견적 단가)가 더해지고, 그때 `lines[].quote:{response_id, line, rfq_no}`가 붙습니다 |

어댑터가 알아야 할 것:

- **`lines[].item_code`가 `null`일 수 있습니다.** 직원이 미등록 자재로 등록한 PR입니다. 자재코드는 발주할 때 ERP가 정합니다(도담은 그때 품의 품목에도 적고 이력에 `자재지정`을 남깁니다). 도담 추천 견적 접수함의 `item_code`도 같은 이유로 `null`일 수 있습니다.
- VDF `total.gross_minor`는 예전처럼 공급가 + 세액이고 배송비·부대비용은 넣지 않습니다. 따로 `charges_minor`를 보세요.
- 공급사가 세금 포함 단가로 답하면(`tax_included: true`) ERP가 세금 별도 단가로 바꿔 저장합니다. `unit_minor`·`unit_price_minor`는 늘 세금 별도입니다.
- 공급사 응답 항목 중 무엇이 필수인지는 정책에 "유형과 구매 조건에 따라 지정"으로만 있어 **가정으로 정했습니다**(`vdf/purchase/policy.py`, `dodam/purchase/policy.py`, 같은 표):
  - 필수: 단가계약의 수량별 단가·계약 기간·가격 조정 조건·정기 공급 물량, 설비·자산의 성능 충족 여부·보증 기간, 주문제작의 양산 소요 기간·제작 가능 여부
  - 해당 시 필수: 설치비·시운전 비용(RFQ에 설치 요구가 있을 때), 금형비·치공구비·샘플비(그 요구가 있을 때)

## 2026-12-08에 더한 것: 요청 키, VDF 견적 내용 수신

수행계획서 v1.0의 "요청 키로 중복 방지"(FR-02)와 "견적정보 수신"(FR-15)에 맞췄습니다. 모두 **선택**이라 기존 호출은 그대로 동작합니다. 스키마가 바뀌어서 이미 만든 DB는 `python -B run.py --reset`으로 다시 만들어야 합니다.

| 어디 | VDF디스플레이 | 도담푸드 |
| --- | --- | --- |
| PR 등록 요청 키 | `external_id` (문자열). 회사 안에서 하나 | `interface_key` (문자열). 회사 안에서 하나 |
| 같은 키로 다시 등록 | 새로 만들지 않고 `409`, `error.request_key`에 처음 PR 번호 | 새로 만들지 않고 `409`, `error.site`·`error.request_no`에 처음 품의 |
| 추천 견적 전송 | `offers` 또는 `offer_ids` 중 **하나만** (둘 다 보내거나 둘 다 없으면 `400`) | (그대로) |

VDF `offers[]` 한 건은 회신 견적 등록과 같은 이름을 쓰고, 공급사와 PR 줄 번호를 더합니다. 배열 순서가 순위입니다.

```json
{"request_key": "PR-1042", "approval_key": "vf-77", "selection_reason": "V02 단가 우위",
 "offers": [{"supplier": "V02", "contact": "S1", "external_number": "Q-031", "valid_till": "2026-12-31", "currency": "KRW",
             "lines": [{"request_line": 1, "offered_qty": 10, "unit_minor": 115000, "tax_bp": 1000, "delivery_on": "2026-12-16"}]}]}
```

- ERP는 받은 내용으로 견적요청서(`Ven:Fit 추천 견적 PR-…`, 일반 물품) 하나, 공급사별 발송 건(`sent`), 회신 견적을 만들고 응답은 `offer_ids` 방식과 같은 모양으로 돌려줍니다. 직원은 [견적 비교]에서 그 견적으로 바로 발주합니다. 발주는 여전히 만들지 않습니다.
- `supplier`는 ERP 기준정보에 있는 거래처 코드여야 합니다(없으면 `400`). `contact`가 없으면 `S1`입니다. `request_line`은 그 PR의 줄 번호이고 잔량이 남아 있어야 합니다.
- 같은 `approval_key`로 다시 보낼 때는 내용을 그대로 보내야 합니다. 내용을 바꿨다면 새 `approval_key`로 보냅니다(견적요청서가 하나 더 생깁니다).

## 2026-12-08 오후에 더한 것: 수행계획서 v1.0 §3.4 응답 항목

게이트웨이 경로는 모두 동작했지만(32건 직접 호출), 수행계획서 v1.0 §3.4·FR-15·E.6이 요구하는 응답 항목 중 빠진 것을 채웠습니다. 경로는 그대로이고 모두 **응답에 더한 필드와 선택 필터**라 기존 호출은 그대로 동작합니다. 스키마가 바뀌어서 이미 만든 DB는 `python -B run.py --reset`으로 다시 만들어야 합니다.

| v1.0 요구 | VDF디스플레이 | 도담푸드 |
| --- | --- | --- |
| §3.4 품목 포장 정보 | `pack_uom_code`(단위 코드), `pack_qty_milli`(1 포장에 든 기본 단위 수, 1/1000). 둘 다 `null`이면 낱개. 예: `MAT-100102` 1 BOX = 10 EA | 같은 이름. 예: `FG-50` 1 BX = 50 EA |
| §3.4 거래처 거래 가능 상태 | `active` (있던 필드) | `use_yn` `Y`/`N`. 거래를 멈춘 거래처도 목록에 남습니다(시연 `V470`). 발주를 막지는 않으니 후보에서 거르는 것은 Ven:Fit 몫 |
| §3.4 거래 실적의 납기 | `delivery_on`(약속 납기). 입고 서비스가 없어서 실제 입고일은 없습니다. 시연 데이터에 여섯 달 치 확정 발주 63건이 있습니다(예: `MAT-100142` V12 6EA, 납기 2026-11-25) | `received`(입고 반영 수량), `last_received_at`(마지막 입고 반영일, 아직 없으면 `null`) |
| FR-15·상태 8 ERP 접수번호 | `receipt_no` `QH-YYYYMMDD-NNN` (회사 안에서 하나) | `receipt_no` `QI` + 날짜 + 순번 (품의번호처럼 사업장마다) |
| E.6 기존 참조값으로 먼저 조회 | `GET /purchase/purchase-requests?external_id=` | `GET /purchase/sites/IC/approval-requests?interface_key=` |

- 추천 견적 전송이 `201`(또는 재전송 `200`)이면 목록의 **모든 견적이 한 번에** 받아진 것입니다. 일부만 받는 경우는 없어서, v1.0 §4.4 "두 업체 중 한 곳만 수신"은 Ven:Fit 쪽 테스트에서 흉내 내야 합니다.
- 재전송(`replay: true`)에도 처음과 같은 `receipt_no`가 나옵니다.
- 업체별 견적 버전은 VDF `offers[].external_number`, 도담 `offers[].source_ref`에 담으면 됩니다. 같은 키로 버전(내용)이 바뀌면 이미 `409`입니다.
- 관리자는 직원 화면 [기준정보]에서 포장 정보와 사용여부를 등록합니다.

## 재시도 규칙

- PR 등록은 `external_id`(VDF) / `interface_key`(도담)로 한 번만 만들어집니다. 등록 응답을 못 받았으면 먼저 `GET …?external_id=`(VDF) / `GET …?interface_key=`(도담)로 찾고(v1.0 E.6 "기존 참조값으로 먼저 조회"), 빈 목록일 때만 같은 키로 다시 보냅니다. 그 사이 다른 쪽이 먼저 만들었으면 `409`와 `error`에 든 처음 번호로 이어 가면 됩니다. 키 없이 보내면 예전처럼 보낼 때마다 새로 만듭니다.
- 추천 견적 전송은 `approval_key`(VDF) / `handoff_key`(도담)로 한 번만 처리됩니다. 같은 키로 같은 내용을 다시 보내면 `200`과 `replay: true`, 다른 내용(요청·품의, 사업장, 견적 순서·단가·수량 등 본문 어느 것이든)이면 `409`입니다. 응답을 못 받았을 때는 같은 키로 다시 보내면 됩니다.
- VDF 메일 발송 승인도 `approval_key`와 검토한 `revision`을 같이 보냅니다. 초안이 그 사이 바뀌었으면 `409`입니다.

## 실제 ERP 근거

mock 회사의 연계 동작은 실제 ERP가 하는 방식을 따랐습니다(2026-12-08 조사).

| 동작 | 실제 ERP | mock |
| --- | --- | --- |
| 생성 요청 재시도 | SAP SOAP 서비스는 MessageHeader UUID가 같은 요청을 한 번만 처리하고, OData는 OASIS Repeatable Requests(`Repeatability-Request-ID`)를 씁니다. Odoo는 External ID(`ir.model.data`)나 고유 참조 칸으로 먼저 찾고, 국산 ERP는 인터페이스 테이블의 연계 키와 처리 상태로 다시 처리하지 않습니다 | VDF(Odoo형) `external_id`, 도담(K-ERP형) `interface_key`. 고유 제약 + 같은 키면 `409`와 처음 번호 |
| 외부 소싱 결과 받기 | SAP Ariba ↔ S/4HANA는 공급사 견적을 S/4HANA에 Supplier Quotation으로 만들고 낙찰은 발주·계약으로 돌아옵니다. Fairmarkit은 S/4HANA PR을 가져가 RFQ를 돌린 뒤 낙찰 결과를 PR에 다시 씁니다. Odoo는 견적을 RFQ(draft 발주 문서)의 단가로 둡니다 | VDF는 받은 견적 내용을 견적요청서·발송 건·회신 견적으로 기록. 도담은 접수함(그대로) |
| 같은 키·다른 내용 | IETF Idempotency-Key 초안은 `422`, OASIS는 `400`(선택), Stripe는 `idempotency_error`로 거절합니다 | 기존 계약대로 `409` |
| 포장 정보 | SAP 자재 마스터는 기본 단위 밖의 대체 단위를 분자·분모로 둡니다(MARM, 예: 1 BAG = 200 PC, 발주 단위도 대체 단위의 하나). Odoo는 제품마다 포장(이름·든 수량)을 두고 발주 줄에서 고릅니다. 국산 ERP는 공개 문서로 확인하지 못해 포장단위·입수량으로 **가정**했습니다 | 두 회사 모두 포장 단위 하나와 든 수량 |
| 거래 가능 상태 | Odoo는 거래처를 보관(`active` 거짓)해 목록·검색에서 빼고, 지난 발주는 남깁니다. 국산 ERP의 사용여부(Y/N)는 공개 문서로 확인하지 못한 **가정**입니다 | VDF `active`, 도담 `use_yn` |
| 납기 실적 | SAP 발주 이력(EKBE)은 입고 전기일(BUDAT)을 남기고, 표준 납기 준수 평가는 입고 전기일을 발주 납기와 비교합니다 | VDF는 약속 납기만, 도담은 입고 반영 수량·마지막 입고 반영일 |
| 접수번호 | Ariba 공급사 견적은 임시 번호로 시작해 S/4HANA로 넘어오면 S/4HANA 공급사 견적 번호로 바뀝니다. 받은 쪽 ERP가 자기 번호를 매깁니다 | VDF `QH-…`, 도담 `QI…` |

출처: [OASIS Repeatable Requests 1.0](https://docs.oasis-open.org/odata/repeatable-requests/v1.0/repeatable-requests-v1.0.html), [IETF Idempotency-Key 초안](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/), [SAP Help: 멱등 서비스](https://help.sap.com/saphelp_tm93/helpdata/en/ed/8ccb8d3c62430681a66dbc6511a15a/content.htm), [SAP Learning: Ariba 견적·낙찰 연동](https://learning.sap.com/courses/sap-ariba-integration-features-and-functions/analyzing-request-for-quotation-rfq-and-quote-message-configurations), [Fairmarkit S/4HANA PR 연동](https://docs.fairmarkit.com/buyers/integrations/sap-s-4hana-integration/purchase-requisition-sync), [Odoo 18 RFQ](https://www.odoo.com/documentation/18.0/ko/applications/inventory_and_mrp/purchase/manage_deals/rfq.html), [Stripe Idempotent requests](https://docs.stripe.com/api/idempotent_requests), [SAP 대체 단위 분자·분모](https://blogs.sap.com/2014/01/30/quick-tip-on-how-to-keep-numerator-denominator-straight-in-your-head/), [Odoo 17 포장](https://www.odoo.com/documentation/17.0/applications/inventory_and_mrp/inventory/product_management/product_tracking/packaging.html), [Odoo 연락처 보관](https://www.odoo.com/documentation/saas-19.2/applications/essentials/contacts.html), [SAP Help: 거래처 납기 준수](https://help.sap.com/saphelp_dm40/helpdata/en/d0/4ec637ba355372e10000009b38f8cf/content.htm), [SAP EKBE 필드](https://leanx.eu/sap/table/ekbe/), [SAP Learning: Ariba 견적 임시 번호](https://learning.sap.com/courses/introducing-sap-ariba-direct-materials-sourcing-for-auto-and-industrial-manufacturing-in-sap-s-4hana/configuring-an-interim-number-range-in-sap-ariba-supplier-quotation-management), Pat Helland, "Idempotence Is Not a Medical Condition", ACM Queue 10(4), 2012.

## 오류 형식

두 회사 공통입니다.

```json
{"error": {"status": 409, "message": "요청 PR-1042/1 잔량(4)보다 많이 발주할 수 없습니다.", "remaining": 4, "requested": 5}}
```

## 인수인계서 첫 공동 작업 기준 (VDF 기준으로 재현)

| 기준 | 확인 방법 | 자동 테스트 |
| --- | --- | --- |
| 같은 요청 확인: 요청 키로 열면 도가니 10, 가스켓 20 두 줄 | `GET /purchase/purchase-requests/PR-1042` | `tests/test_vdf.py` test_1 |
| 잔량 확인: 추천 견적 2건 전송 직후 발주 0건, V01 도가니 6개 발주 뒤 잔량 4 / 20 | handoff → award → 상세 재조회 | test_3 |
| 권한 확인: 인천 구매 계정은 열림, 다른 사업장·회사는 안 열림 | `C01/PT/lee`, `C02/IC/han`으로 조회 → 404 | test_2 |

## 워크북과 다른 점 (VDF)

VDF는 워크북과 달리, 벤핏이 자동으로 하는 구간에 ERP 직원 입력이 들어갑니다. 도담은 워크북과 맞습니다. **Ven:Fit 계약은 바꾸지 않고 이 차이만 기록하기로 했습니다** (2026-12-07). 2026-12-08부터 VDF도 견적 내용을 받을 수 있게 **선택 방식을 더했습니다**(기존 `offer_ids` 방식은 그대로).

| 워크북 단계 | VDF디스플레이 | 도담푸드 |
| --- | --- | --- |
| RFQ 발송 | ERP 직원이 견적요청서(여러 품목, 유형별 항목)를 만들고 공급사를 더하면 공급사별 발송 건이 생깁니다. 벤핏이 회사 메일 서비스로 초안·승인·발송합니다. 메일 본문은 견적요청서이고 PR 번호는 넣지 않습니다 | ERP 직원이 견적요청서를 만들어 직접 보내고 공급사별 [발송 처리]로 기록합니다. ERP에 메일 기능은 없습니다 (벤핏 쪽에서 처리) |
| 견적 접수·등록 | 벤핏이 견적 내용(`offers`)을 보내면 ERP가 회신 견적으로 등록함(2026-12-08). 직원이 등록한 회신 견적의 ID를 보내는 방식도 그대로 | 벤핏이 견적 내용을 직접 보냄. 담당자가 직접 받은 견적은 ERP [견적접수비교]에 따로 등록 |
| 시나리오 07 견적정보 전송 | 견적 내용 또는 ERP에 등록된 견적 ID를 순위대로 | 견적 내용을 순위대로 |
| 발주 | ERP 구매 담당자가 확정 (회신 견적으로, 또는 단가표로 바로) | ERP 구매 담당자가 발주 등록 (단가표, 또는 ERP에 등록한 견적 `quote`) |

## 아직 합의가 필요한 것

- 도담의 `quote_inbox`는 K-ERP 참고 모델에 없던 테이블입니다. 실제 K-ERP류 ERP에 견적 수신 기능이 없다면, 벤핏이 추천 견적을 어디로 넘길지(별도 수신함 / 발주 초안의 단가 근거 / 첨부 문서)는 팀에서 정해야 합니다.
- 응답 항목 필수 규칙(위 "2026-12-07에 더한 선택 필드")은 가정입니다. 실제 고객사 정책이 다르면 두 회사의 `policy.py` 표만 바꾸면 됩니다.
- 2026-12-08에 더한 `external_id`·`interface_key`와 VDF `offers`, 그리고 같은 날 오후에 더한 `pack_uom_code`·`pack_qty_milli`, 도담 `use_yn`·`received`·`last_received_at`, `receipt_no`, `?external_id=`·`?interface_key=` 필터는 Ven:Fit 계약에 더하는 항목입니다. 수행계획서 v1.0 §5.4대로 계약 변경 Issue로 Ven:Fit 팀과 맞춰야 합니다.
- 도담(K-ERP형)의 포장단위·입수량과 사용여부(Y/N)는 국산 ERP 공개 문서로 확인하지 못한 가정입니다. 실제 고객사 ERP의 이름이 다르면 어댑터 대응만 바뀝니다.
- PR 승인 결재는 수행계획서 v1.0 §2.1에서 벤핏 범위 밖으로 정해졌습니다(닫음). mock 회사는 요청자 계정으로 등록만 받습니다.
