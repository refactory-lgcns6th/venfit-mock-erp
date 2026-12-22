# Ven:Fit 연동 계약 (mock ERP)

Ven:Fit ERP 어댑터가 두 mock 고객사 ERP에 붙을 때 지키는 계약이다. 연동 계약은 이 문서에만 적는다. 실행·계정·직원 화면은 [mock_companies/README.md](../README.md)에 있다.

- 기준: `feature/erp-realism`(f1fc71f) 코드와 `mock_companies/tests/`.
- 예시 값(`M20101`, `E2001`, `0010001042`, `QP20261201001`)은 시연 데이터다. `python -B run.py --reset --demo`로 넣는다. 시연 데이터 없이 띄우면 회사와 관리자 계정만 있다.

## 1. 접속

| 항목 | VDF디스플레이 (SAP S/4HANA형) | 도담푸드 (이카운트형) |
|---|---|---|
| 연동 gateway | `http://127.0.0.1:8101` | `http://127.0.0.1:8201` |
| 업무 경로 | `/sap/opu/odata/sap/<서비스>/<엔티티>`, 메일 `/api/mail/...` | `/erp/<master·purchase·receiving>/sites/<사업장>/...` |
| 직원 인증 | OAuth 2.0 인가 코드 → `Authorization: Bearer` | Zone → OAPILogin → `?SESSION_ID=` |
| 연동 조회 계정 | 통신 사용자 `VENFIT_COMM`, HTTP Basic, 조회만 | 사원 `E0900`, API 인증키, 조회만 |
| 권한 단위 | 역할(requester·buyer·approver·admin·reader) × 회사·사업장 | 사번 × 사업장 × 메뉴 × 행위 |
| 본문 | JSON. 조회는 OData V2 `{"d": ...}` | JSON |
| 메일 | ERP 메일 기능 `/api/mail/...`(ERP가 SMTP로 보냄) | 없음. Ven:Fit이 SMTP로 직접 보낸다(독립 메일) |

- gateway는 3·4절 표의 경로만 연다. 승인, 발주, 입고 처리, 기준정보 관리, `/internal/...`은 404다.
- 직원 화면(8100, 8200)과 gateway는 같은 계정·권한·잠금을 쓴다. 직원 화면 경로와 직원 세션은 gateway에서 404다.
- `run.py`, `docker compose`, kind(`deploy/local-up.ps1`) 어느 쪽으로 띄워도 주소가 같다.
- 메일 서버는 Mailpit 하나다. SMTP `127.0.0.1:1025`, 조회 API `http://127.0.0.1:8025/api/v1`. `docker compose`는 함께 띄우고, `run.py`·kind는 따로 띄운다(`docker run -p 1025:1025 -p 8025:8025 axllent/mailpit:v1.29`).

## 2. 인증

직원 로그인 ID는 두 ERP 모두 사번이다. 회사 SSO 토큰의 사번이 곧 ERP 사용자 ID(VDF)·`USER_ID`(도담)이므로 Ven:Fit에 별도 대응 표가 없다. 사람이 아닌 계정(VDF `admin`·`VENFIT_COMM`, 도담 연동 조회 `E0900`)은 SSO 사용자와 대응하지 않는다.

### 2.1 VDF 직원 OAuth

| 단계 | 요청 | 응답 |
|---|---|---|
| 동의 화면 | `GET /sap/bc/sec/oauth2/authorize?response_type=code&client_id=VENFIT&redirect_uri=<등록값>&scope=<서비스 ID, 공백 구분>&state=<값>` | 200 HTML. 직원이 ERP 사용자·비밀번호를 넣고 허용 |
| 허용 | 동의 화면 폼 POST(같은 경로) | 302 `Location: <redirect_uri>?code=<코드>&state=<값>` |
| 거부 | 같은 폼, `decision=deny` | 302 `<redirect_uri>?error=access_denied&state=<값>` |
| 토큰 발급 | `POST /sap/bc/sec/oauth2/token`, Basic `VENFIT:<secret>`, 폼 `grant_type=authorization_code`, `code`, `redirect_uri` | 200 `{access_token, token_type: "Bearer", expires_in: 3600, scope, refresh_token}` |
| 갱신 | 같은 경로, 폼 `grant_type=refresh_token`, `refresh_token`, 선택 `scope`(좁히기만) | 200, 새 access·refresh 토큰 |

- 인가 코드는 60초, 한 번만 쓴다. access 토큰은 최대 3600초다. 동의는 최초 동의부터 30일 뒤 만료되고, 갱신해도 늘지 않는다. 남은 기간이 1시간보다 짧으면 `expires_in`도 짧다.
- 등록값: `VDF_OAUTH_CLIENT_ID`(기본 `VENFIT`), `VDF_OAUTH_CLIENT_SECRET`(기본 `venfit-demo-secret`), `VDF_OAUTH_REDIRECT_URI`(기본 `http://127.0.0.1:3000/erp/vdf/callback`), `VDF_OAUTH_SIGNING_KEY`.
- `redirect_uri`가 등록값과 다르면 authorize는 리다이렉트 없이 400이다. `state`는 받은 값을 그대로 돌려준다. 검증은 Ven:Fit 몫이다.
- scope는 3절의 서비스 ID와 `ZMOCK_MAIL_SRV`다. 토큰 scope에 없는 서비스를 부르면 403이다.
- 토큰 오류는 `{"error": "<코드>"}`다. `invalid_request`·`unsupported_response_type`·`invalid_grant`(코드 만료·재사용, redirect 불일치, 철회된 동의)·`invalid_scope`·`unsupported_grant_type`(예: `client_credentials`)은 400, `invalid_client`는 401 + `WWW-Authenticate: Basic realm="VDF OAuth"`다.
- 동의 화면 로그인 실패는 401, 통신 사용자는 403이다.
- 직원은 직원 화면 사용자 메뉴 [OAuth 동의 관리]에서 동의를 철회한다. 철회 뒤 access 토큰은 401, refresh는 `invalid_grant`다.
- 관리자가 직원 계정을 잠그거나 비밀번호를 초기화하면 그 직원의 동의가 모두 철회된다. access 토큰은 401, refresh는 `invalid_grant`이고, 직원이 다시 동의해야 한다.
- 근거 테스트: `test_integration_auth` `test_oauth_code_redirect_scope_and_csrf`, `test_oauth_refresh_and_revocation`.

### 2.2 VDF 통신 사용자

- `Authorization: Basic` `VENFIT_COMM:Comm!2026`(시연 비밀번호).
- GET만 된다. POST는 403이다.
- 3절 표에서 역할에 reader가 있는 엔티티와 메일 조회를 읽는다.
- 소속 사업장(`IC`)과 관계없이 회사 전체 사업장을 읽는다. 다른 회사 문서는 404다.
- 직원 화면에는 로그인할 수 없다.
- 근거 테스트: `test_integration_auth` `test_comm_reader_reads_every_plant_but_cannot_write`.

### 2.3 VDF CSRF

1. 서비스 루트에 `GET` + `X-CSRF-Token: Fetch`를 보낸다. OData는 `/sap/opu/odata/sap/<서비스>`, 메일은 `/api/mail`이다.
2. 응답 헤더 `X-CSRF-Token` 값을 그 서비스의 POST에 넣는다.
3. 값이 없거나 틀리면 403, 헤더 `X-CSRF-Token: Required`, 본문 텍스트 `CSRF Token required`다.

- 토큰은 access 토큰과 서비스에 묶인다. 쿠키는 없다. access 토큰을 갱신하면 CSRF 토큰도 다시 받는다.
- 루트 GET 본문은 `{"d": {"EntitySets": [...]}}`다.

### 2.4 도담 OAPI 세션

| 단계 | 요청 | 응답 |
|---|---|---|
| Zone | `POST /OAPI/V2/Zone` `{"COM_CODE": "D01"}` | 200 `{"Status": "200", "Data": {"ZONE": "D1", "DOMAIN": "http://127.0.0.1:8201", "COM_CODE": "D01"}}`. 없는 회사는 `Data.EMPTY_ZONE: true` |
| 로그인 | `POST /OAPI/V2/OAPILogin` `{"COM_CODE", "USER_ID", "API_CERT_KEY", "LAN_TYPE", "ZONE"}` | 200 `{"Status": "200", "Data": {"Datas": {"SESSION_ID": "<값>"}}}` |
| 업무 호출 | `<4절 경로>?SESSION_ID=<값>` | 4절 |

- 로그인 실패는 HTTP 500 `{"Status": "500", "Data": {"name", "message"}}`다. `name`은 `INVALID_LOGIN`·`INVALID_CREDENTIALS`·`UNAVAILABLE`이다.
- 세션은 업무 호출이 없으면 30분 뒤 끝난다(`DODAM_SESSION_IDLE_MIN`). 업무 호출마다 연장된다.
- 세션 만료, 사원 잠금, 비밀번호 초기화, 키 재발급 뒤 업무 호출은 401이다. 재발급 전 키로 로그인하면 500 `INVALID_CREDENTIALS`다.
- 사원은 직원 화면 사용자 표시 → [API 인증키 발급·재발급]에서 키를 받는다. 평문은 발급 화면에서 한 번만 보인다.
- `E0900`은 시연 키 `E0900-DEMO-KEY`를 쓴다. 모든 사업장·메뉴에 `read`만 있다.
- `Authorization`, `X-Emp-No` 헤더는 무시한다. 사번은 세션에서만 정한다.
- 근거 테스트: `test_integration_auth` `test_zone_session_expiry_and_reissued_key`.

### 2.5 권한 거절

| 경우 | VDF | 도담 |
|---|---|---|
| 자격 없음·만료·철회 | 401 + `WWW-Authenticate: Bearer` | 401 |
| 역할·권한 밖 호출 | 403 `FORBIDDEN` | 403 `권한이 없습니다: <사업장> / <메뉴> / <행위>` |
| 다른 사업장·회사 문서 | 404(존재를 숨김). 통신 사용자는 다른 회사만 404 | 그 사업장 권한이 없으면 403, 문서가 없으면 404 |

- 옛 인증(`X-Api-Key`, `X-Erp-User`, 도담 `Bearer` + `X-Emp-No`)은 401이다(`test_old_headers_rejected_and_staff_routes_closed`).
- gateway는 거절을 다른 계정으로 바꿔 재시도하지 않는다. 받은 사용자 자격으로만 검사한다(`test_service_identity_and_reader_permissions`).

## 3. VDF 허용 경로

공통 규칙

- 쿼리는 `$filter`와 `$top`만 받는다. `$filter`는 `속성 eq '값'`을 `and`로 잇는 형식만 된다. 표에 없는 속성은 400이다.
- `$skip`·`$select`·`$expand`·`$metadata`·`$batch`는 없다. 컬렉션은 사용자 범위 안 전부를 준다. 페이지가 없다.
- 컬렉션은 `{"d": {"results": [...]}}`, 키 조회는 `{"d": {...}}`다. 키 조회에는 쿼리를 붙일 수 없다.
- 문서 키는 10자리, 품목 키는 5자리 문자열이다. 길이가 다르면 400이다.
- 조회 날짜는 `/Date(<UTC 자정 ms>)/`다. 구매요청 등록의 `DeliveryDate`도 같다. 견적 기록은 `YYYY-MM-DD`다.
- 수량·금액은 십진 문자열이다(`"10"`, `"120000"`). 금액 소수 자릿수는 통화 자릿수(KRW 0, USD 2) 이하다.

| scope(서비스) | 엔티티 | 메서드 | `$filter` 속성 | 키 | 역할 |
|---|---|---|---|---|---|
| `API_PRODUCT_SRV` | `A_Product` | GET | Product | Product | 모두 |
| | `A_ProductDescription` | GET | Product, Language | — | 모두 |
| | `A_ProductUnitsOfMeasure` | GET | Product, AlternativeUnit | — | 모두 |
| | `A_ProductProcurement` | GET | Product | — | 모두 |
| `API_PURCHASEREQ_PROCESS_SRV` | `A_PurchaseRequisitionHeader` | GET | PurchaseRequisition | PurchaseRequisition | 모두(요청자는 자기 것만) |
| | `A_PurchaseRequisitionHeader` | POST | — | — | requester |
| | `A_PurchaseRequisitionItem` | GET | PurchaseRequisition, PurReqnExternalReference, PurReqnExternalSystemId | PurchaseRequisition, PurchaseRequisitionItem | 모두(요청자는 자기 것만) |
| `API_BUSINESS_PARTNER` | `A_Supplier` | GET | Supplier | Supplier | 모두 |
| | `A_SupplierPurchasingOrg` | GET | Supplier, PurchasingOrganization | — | 모두 |
| `API_INFORECORD_PROCESS_SRV` | `A_PurchasingInfoRecord` | GET | Supplier, Material | — | 모두 |
| | `A_PurgInfoRecdOrgPlantData` | GET | PurchasingInfoRecord, PurchasingOrganization, Plant | — | 모두 |
| | `A_PurgInfoRecdPrcgCndnValidity` | GET | ConditionRecord | — | 모두 |
| `API_RFQ_PROCESS_SRV` | `A_RequestForQuotation` | GET(키만) | — | RequestForQuotation | buyer·approver·admin·reader |
| | `A_RequestForQuotationItem` | GET | RequestForQuotation, PurchaseRequisition | — | buyer·approver·admin·reader |
| | `A_RequestForQuotationBidder` | GET | RequestForQuotation, Supplier | — | buyer·approver·admin·reader |
| `API_QTN_PROCESS_SRV` | `A_SupplierQuotation` | GET | SupplierQuotationExternalID, RequestForQuotation, Supplier | SupplierQuotation(응답 `ETag`) | buyer·approver·admin·reader |
| | `A_SupplierQuotationItem` | GET | SupplierQuotation, PurchaseRequisition | — | buyer·approver·admin·reader |
| `ZMOCK_PROCUREMENT_SRV` | `A_ProductSpecification` | GET | Product | — | 모두 |
| | `A_SupplierContact` | GET | Supplier(필수) | — | 모두 |
| | `A_PurchasingPriceCondition` | GET | PurchasingInfoRecord | — | 모두 |
| | `A_PurchaseOrderHistory` | GET | Supplier, Material, PurchaseOrder | — | buyer·approver·admin·reader |
| | `A_IntegrationDocument` | GET | ExternalReference(필수) | — | buyer·reader |
| | `A_SupplierQuotationHistory` | GET | ExternalReference, SupplierQuotation, Revision(앞 둘 중 하나 필수) | — | buyer·reader |
| | `SupplierQuotationS4Request_In` | POST | — | — | buyer |
| | `RecordAward` | POST | — | — | buyer |

- "모두"는 잠기지 않은 사용자 전부다. reader는 통신 사용자다(2.2절).
- 연결 확인은 `GET .../API_PRODUCT_SRV/A_Product?$top=1`로 한다. 현재 사용자 엔티티는 없다.
- `A_PurchaseOrderHistory` 행마다 약속 납기 `AgreedDeliveryDate`와 입고 이력 `GoodsReceipts[]`(`PostingDate`, `Quantity`, `GoodsMovementType` 101·102, `IsReversal`)가 있다. 확정된 구매 오더만 나온다.
- `A_SupplierQuotationItem.AwardedQuantity`는 낙찰 수량이다. 낙찰 전에는 `"0"`이다.

메일(scope `ZMOCK_MAIL_SRV`, 쓰기 buyer, GET buyer·reader)

| 메서드 | 경로 | 용도 |
|---|---|---|
| GET | `/api/mail` | CSRF 토큰 받기 |
| POST | `/api/mail/documents` | 초안 만들기 |
| GET | `/api/mail/documents/{id}` | 초안·발송 상태 |
| POST | `/api/mail/documents/{id}/approve` | 승인 기록 `{approval_key, revision}` |
| POST | `/api/mail/documents/{id}/dispatch` | 발송 `{approval_key, revision}` |
| GET | `/api/mail/inbox` | 받은 메일 목록. 필터 `request_for_quotation`(10자리), `link_state`(`linked`·`unlinked`) |
| GET | `/api/mail/inbox/{id}` | 받은 메일 상세. 첨부 내용 `content_base64` 포함 |

| 초안 필드 | `kind: "RFQ"` | `kind: "REMINDER"`·`"INQUIRY"`·`"NEGOTIATION"` |
|---|---|---|
| `external_ref`(1~64자), `subject`(한 줄), `body`, `recipient` | 필수 | 필수 |
| `attachments[]` `{filename, mime_type, content_base64}`, 파일당 4MB | 선택 | 선택 |
| `purchase_requisition`(10자리), `items`(5자리 품목 번호 배열), `supplier`, `contact_code`, `currency`, `submission_deadline`(ISO, 미래) | 필수 | — |
| `request_for_quotation`(10자리, 발행된 RFQ) | — | 필수 |

- RFQ 초안 조건: 구매요청 2차 승인, 품목 잔량 있음, 기한이 미래, 거래처 담당자가 사용 중, 구매조직 차단 없음, `recipient`가 담당자 이메일. 어긋나면 422 `RFQ_INPUT_INVALID`다.
- 처음 발송에 성공하면 ERP가 RFQ와 입찰 공급사를 만들고 발행한다(`RFQLifecycleStatus: "Published"`). 응답 `request_for_quotation`에 RFQ 번호가 온다. 발송이 실패하면 RFQ는 `InPreparation`이고 그 RFQ로 견적을 기록하면 422다.
- dispatch 응답은 200(`delivery_status` `accepted`·`failed`) 또는 202(`pending`·`unknown`)다. 202면 같은 키로 dispatch를 다시 부른다. ERP가 Mailpit(`VDF_MAILPIT_URL`)에서 발송을 확인한다. SMTP는 `VDF_SMTP_HOST`·`VDF_SMTP_PORT`(기본 127.0.0.1:1025)다.
- 초안 수정(`PUT`), 읽음 표시, 발주서(`PO`) 메일은 직원 화면만 한다. 연동에서 `kind`나 `template`이 `PO`면 403이다. 직원 화면에서 만든 메일은 연동 approve가 409다.
- 낙찰이나 발주가 생기면 그 RFQ에 걸린 보내지 않은 메일은 닫힌다(409 `MAIL_CLOSED`).
- 받은 메일은 사용자 사업장 것을 모두 준다(통신 사용자는 회사 전체). RFQ 회신을 고르는 일은 Ven:Fit Mail 어댑터가 한다. `request_for_quotation`은 회신이 이어진 RFQ 번호이고, 발주서 회신이나 미연결이면 `null`이다.
- 근거 테스트: `test_vdf_sap` `test_mail_only_publishes_after_confirmed_delivery`, `test_staff_mail_cannot_be_approved_through_external_api`, `test_vdf_mail_inbound`.

## 4. 도담 허용 경로

경로는 `/erp` 뒤, 사업장 `{site}`는 `HQ`·`IC`·`AS`다.

| 메서드 | 경로 | 메뉴/행위 | 용도 |
|---|---|---|---|
| GET | `/master/sites/{site}/me` | (세션만) | 사번·이름·부서·그 사업장 권한 |
| GET | `/master/sites/{site}/items` | MST/read | 품목, 포장 `pack_uom_code`·`pack_qty_milli` |
| GET | `/master/sites/{site}/vendors` | MST/read | 거래처, 사용여부 `use_yn` |
| GET | `/master/sites/{site}/prices?item=&vendor=&on=` | MST/read | 단가 이력. `vendor_code`가 없으면 공통 단가 |
| GET | `/purchase/sites/{site}/approval-requests?state=&open=1&interface_key=` | PUR_REQ/read | 청구품의 목록 |
| GET | `/purchase/sites/{site}/approval-requests/{no}` | PUR_REQ/read | 상세: 잔량, 발주, RFQ, 첨부, 이력. PRC_FIX/read가 있으면 `selections` |
| POST | `/purchase/sites/{site}/approval-requests` | PUR_REQ/create | 청구품의 등록. `submit: true`면 상신까지 |
| POST | `/purchase/sites/{site}/approval-requests/{no}/quotes` | RFQ/create | 공급사 견적 기록 |
| GET | `/purchase/sites/{site}/integration-documents/quote/{external_ref}` | RFQ/read | 견적 접수 조회 |
| POST | `/purchase/sites/{site}/approval-requests/{no}/selections` | PRC_FIX/create | 단가확정(업체 선정) 기록 |
| POST | `/purchase/sites/{site}/approval-requests/{no}/selections/{selection_no}/corrections` | PRC_FIX/create | 단가확정 정정 |
| GET | `/purchase/sites/{site}/integration-documents/selection/{external_ref}` | PRC_FIX/read | 단가확정 접수 조회 |
| GET | `/purchase/sites/{site}/purchase-orders?request_no=` | PUR_ORD/read | 발주(직원이 등록) |
| GET | `/purchase/sites/{site}/purchase-history?item=&vendor=` | PUR_ORD/read | 발주 이력, 입고 반영 `received_qty_milli`·`last_received_at` |
| GET | `/receiving/sites/{site}/receipts?order_no=` | RCV/read | 입고 행: 입고·검사·재고 반영 |

- 상신(`/submit`), 승인·반려·종결, 견적요청서, 발주 등록, 입고 처리는 직원 화면만 한다.
- 페이지가 없다. 목록은 조건에 맞는 전부를 준다.
- 수량은 `*_milli`(1/1000 정수), 금액은 `*_minor`(통화 최소 단위 정수)다. 사람이 읽는 수량(`requested`, `remaining`)도 함께 온다.
- 발주 행의 `quote: {response_id, line, rfq_no, selection_no}`는 그 발주가 쓴 견적·단가확정이다.

## 5. 문서번호

VDF(시작값은 mock 가정이다. SAP 기본 번호 범위는 확인하지 못했다)

| 문서 | 형식 | 예 |
|---|---|---|
| 구매요청 | `0010000000` + 내부 id, 10자리 | `0010001042` |
| RFQ | `7000000000` + 발송 건 id | `7000000107` |
| 공급사 견적 | `8000000000` + 발송 건 id | `8000000107` |
| 구매 오더 | `4500000000` + 발송 건 id | `4500000004` |
| 품목 번호 | 5자리 | `00001`, 구매 오더는 `00010` |

- RFQ·견적·구매 오더는 공급사별 발송 건 하나에 같은 id를 쓴다. 끝자리가 같아도 종류가 다르다.
- 번호는 10자리 문자열로 다룬다. 다른 종류의 번호나 범위 밖 번호는 404다(`test_document_number_ranges_round_trip_and_out_of_range`).
- 직원 화면은 앞 0 없이 보여 준다(`10001042`).

도담(사업장·날짜마다 순번)

| 문서 | 형식 | 예 |
|---|---|---|
| 청구품의 | `QP` + YYYYMMDD + 3자리 | `QP20261201001` |
| 견적요청서 | `RFQ-` + YYYYMMDD + `-` + 3자리 | `RFQ-20261221-001` |
| 단가확정 | `PF` + YYYYMMDD + 3자리 | `PF20261221001` |
| 발주 | `PO` + YYYYMMDD + 3자리 | `PO20260610001` |
| 입고 | `GR` + YYYYMMDD + 3자리 | `GR20260610001` |
| 견적 접수번호 `erp_registration_no` | 견적 응답 id, 정수 문자열 | `"113"` |

- 같은 번호가 다른 사업장에도 있을 수 있다. 사업장과 함께 보관한다.
- 이카운트 발주서 번호 `YYYY/MM/DD-N`은 경로에 `/`가 들어가 쓰지 않았다.

## 6. 요청·응답 예시

모두 테스트가 보내는 본문이다. 응답은 필요한 필드만 줄였다.

### 6.1 VDF 구매요청 등록

`POST /sap/opu/odata/sap/API_PURCHASEREQ_PROCESS_SRV/A_PurchaseRequisitionHeader`(요청자 토큰, CSRF). 테스트 `pr_body`.

```json
{"PurchaseRequisitionType": "ZMNT", "PurReqnDescription": "견적 테스트 구매요청",
 "to_PurchaseReqnItem": [
  {"PurchaseRequisitionItem": "00001", "Material": "MAT-100101", "BaseUnit": "EA", "RequestedQuantity": "10",
   "DeliveryDate": "/Date(1799539200000)/", "PurReqnExternalReference": "vf-pr-0001",
   "PurReqnExternalSystemId": "procurement-test", "PurReqnItemExternalReference": "1"}]}
```

```json
201 {"d": {"PurchaseRequisition": "0010001046", "PurchaseRequisitionType": "ZMNT", "PurReqnDescription": "견적 테스트 구매요청",
          "to_PurchaseReqnItem": {"results": [{"PurchaseRequisition": "0010001046", "PurchaseRequisitionItem": "00001",
            "Material": "MAT-100101", "Plant": "IC", "RequestedQuantity": "10", "BaseUnit": "EA",
            "PurReqnExternalReference": "vf-pr-0001", "ProcurementStatus": "Awaiting Approval"}]}}}
```

- 유형은 `ZMNT`·`ZCON`·`ZCAP`·`ZDEV`다. `PurReqnDescription`은 40자 이하다.
- 미등록 자재는 `Material` 대신 `PurchaseRequisitionItemText`(40자 이하)를 쓴다. `BaseUnit`은 자재 기본 단위와 같아야 한다. `DeliveryDate`는 오늘 이후다.
- `PurReqnExternalReference`(35자 이하)와 `PurReqnExternalSystemId`(60자 이하)는 모든 품목에서 같다. `PurReqnItemExternalReference`(10자 이하)는 품목마다 다르다.
- 표에 없는 필드는 400이다. 자재·단위·납기가 틀리면 422 `PR_ITEM_INVALID`다.

### 6.2 VDF 견적요청 메일

`POST /api/mail/documents` → `.../approve` → `.../dispatch`. 테스트 `SapPurchaseTest.draft`, `sent_rfq`.

```json
{"external_ref": "vf-mail-0001", "kind": "RFQ", "purchase_requisition": "0010001046", "items": ["00001", "00002"],
 "supplier": "V01", "contact_code": "S1", "currency": "KRW", "submission_deadline": "2026-12-25",
 "subject": "견적 요청", "body": "납기와 단가를 확인해 주세요.", "recipient": "sales@hangyeol.example"}
```

```json
201 {"id": 142, "revision": 1, "state": "draft", "external_ref": "vf-mail-0001", "kind": "RFQ",
     "request_for_quotation": null, "delivery_status": "not_sent", "attempt_count": 0}
approve {"approval_key": "vf-appr-0001", "revision": 1} → 200 {"state": "queued", "approval_key": "vf-appr-0001"}
dispatch {"approval_key": "vf-appr-0001", "revision": 1} → 200 {"request_for_quotation": "7000000107", "delivery_status": "accepted",
                                                                 "message_id": "<142.C01@mail.vdf.example>", "attempt_count": 1}
```

### 6.3 VDF 공급사 견적 기록

`POST /sap/opu/odata/sap/ZMOCK_PROCUREMENT_SRV/SupplierQuotationS4Request_In`. 테스트 `SapPurchaseTest.quote`.

```json
{"ExternalReference": "vf-qt-0001", "ApprovalReference": "vf-appr-0002", "RequestForQuotation": "7000000107",
 "Supplier": "V01", "SupplierQuotationExternalID": "V01-Q1", "Currency": "KRW",
 "QuotationSubmissionDate": "2026-12-21", "BindingPeriodValidityEndDate": "2027-01-20", "SourceReference": "docs/quotation.pdf",
 "Items": [{"ExternalItemID": "1", "RequestForQuotationItem": "00001", "PurchaseRequisition": "0010001046",
            "PurchaseRequisitionItem": "00001", "ScheduleLineOrderQuantity": "10", "OrderQuantityUnit": "EA",
            "PriceBasisQuantity": "1", "NetPriceAmount": "120000", "QuotedTotalAmount": "1200000",
            "ScheduleLineDeliveryDate": "2026-12-31"}]}
```

```json
201, ETag: "rev-1"
{"SupplierQuotation": "8000000107", "Revision": 1, "SnapshotKey": "0000000077", "Items": [...],
 "ExternalReference": "vf-qt-0001", "Operation": "QUOTE", "Status": "accepted", "ReceivedAt": "2026-12-21T08:02:56Z",
 "LogMessage": [{"LogMessageClass": "VDF", "LogMessageCode": "ACCEPTED", "LogMessageSeverityCode": "S", "LogMessageText": "문서가 접수되었습니다."}]}
```

- 응답 본문에는 `d`가 없다. 견적 번호는 RFQ 하나에 하나다.
- `SupplierQuotationExternalID`는 공급사 견적번호(10자 이하)다. 연동 키는 `ExternalReference`(1~64자)다.
- `NetPriceAmount`는 `PriceBasisQuantity`당 단가다. `QuotedTotalAmount`는 공급사가 낸 품목 합계다.
- 수정은 `SupplierQuotation`과 헤더 `If-Match: "rev-N"`을 함께 보낸다. 같은 견적 번호, 200, `ETag: "rev-N+1"`이다. 이전 판은 `A_SupplierQuotationHistory`로 본다. 신규 견적에 `If-Match`를 주면 400이다.

### 6.4 VDF 낙찰(업체 선정)

`POST .../ZMOCK_PROCUREMENT_SRV/RecordAward`, 헤더 `If-Match: "rev-N"`. 테스트 `test_quote_revision_replay_history_and_award_without_po`.

```json
{"ExternalReference": "vf-aw-0001", "ApprovalReference": "vf-appr-0003", "SupplierQuotation": "8000000107",
 "Revision": 1, "Note": "납기 충족",
 "Items": [{"SupplierQuotationItem": "00001", "PurchaseRequisition": "0010001046", "PurchaseRequisitionItem": "00001", "AwardedQuantity": "6"}]}
```

```json
200, ETag: "rev-2"
{"SupplierQuotation": "8000000107", "Revision": 1, "SnapshotKey": "0000000077", "Items": [...],
 "ExternalReference": "vf-aw-0001", "Operation": "AWARD", "Status": "accepted", ...}
```

- 견적은 `QTNLifecycleStatus: "Awarded"`가 되고 구매 오더는 생기지 않는다. 구매 오더는 ERP 구매 담당자가 직원 화면에서 만든다.
- 낙찰 뒤에는 그 견적을 고치거나 다시 낙찰할 수 없다(409 `QUOTE_CLOSED`).
- `AwardedQuantity`는 견적 수량과 구매요청 잔량을 넘을 수 없다(422 `AWARD_INVALID`).

### 6.5 도담 청구품의 등록

`POST /erp/purchase/sites/IC/approval-requests`(요청자 세션). 테스트 `QuoteReceiptsTest.setUpClass` 본문에 `interface_key`를 더했다.

```json
{"reason": "견적 접수 시험", "submit": true, "interface_key": "vf-pr-0002",
 "lines": [{"item_code": "SV-50", "qty": 10}, {"item_code": "FG-50", "qty": 20}]}
```

```json
201 {"site": "IC", "request_no": "QP20261221001", "requested_by": "E1001", "approval_state": "submitted",
     "doc_type": {"code": "ZCON", "label": "일반 소모품"},
     "lines": [{"line_no": 1, "item_code": "SV-50", "requested_qty_milli": 10000, "remaining_qty_milli": 10000}, ...]}
```

- 필수는 `reason`, `lines[]`(`item_code` + `qty` 또는 `qty_milli`)다. 미등록 품목은 `item_code` 대신 `item_name`·`spec`·`uom_code`를 쓴다.
- 선택은 `interface_key`, `submit`, `title`, `doc_type`(기본 `ZCON`), `remark`, `need_by`, `requested_on`, `attachments[]`, 행별 `need_by`·`equipment`·`note`다.

### 6.6 도담 공급사 견적 기록

`POST /erp/purchase/sites/IC/approval-requests/{no}/quotes`. 테스트 `DodamSelectionTest.request`.

```json
{"external_ref": "vf-qt-0003", "vendor_code": "V100", "quote_no": "Q-V100", "valid_till": "2027-01-20",
 "lines": [{"request_line": 1, "offered_qty_milli": 10000, "quoted_total_minor": 90000, "unit_price_minor": 9000, "delivery_on": "2026-12-31"}]}
```

```json
201 {"external_ref": "vf-qt-0003", "document_type": "quote", "request_no": "QP20261221001", "vendor": "V100",
     "status": "accepted", "processed_at": "2026-12-21 08:02:58", "erp_registration_no": "113", "revision": 1,
     "currency": "KRW", "quote_no": "Q-V100", "valid_till": "2027-01-20",
     "lines": [{"request_line": 1, "erp_line_ref": 1, "offered_qty_milli": 10000, "basis_qty_milli": 10000,
                "quoted_total_minor": 90000, "unit_price_minor": 9000, "delivery_on": "2026-12-31", "lead_days": null}]}
```

- 승인되고 종결되지 않은 품의만 받는다.
- 행마다 `delivery_on`(YYYY-MM-DD)이나 `lead_days` 중 하나 이상이 필요하다. `currency` 기본값은 `KRW`다. `quote_no`·`valid_till`·`source_ref`·`unit_price_minor`는 확인된 경우 보낸다.
- 수정 견적은 새 `external_ref`와 `previous_external_ref`(최신 판)를 보낸다. 새 `erp_registration_no`와 다음 `revision`이 나온다. 최신 판이 아니면 409 `QUOTE_VERSION_CONFLICT`다.

### 6.7 도담 단가확정(업체 선정)

`POST /erp/purchase/sites/IC/approval-requests/{no}/selections`. 테스트 `DodamSelectionTest.select`.

```json
{"external_ref": "vf-sel-0001", "vendor_code": "V100",
 "lines": [{"request_line": 1, "quote_external_ref": "vf-qt-0003", "reason": "V100 납기·단가 충족"}]}
```

```json
201 {"external_ref": "vf-sel-0001", "document_type": "selection", "status": "accepted", "erp_registration_no": "PF20261221001",
     "lines": [{"selection_no": "PF20261221001", "request_line": 1, "vendor_code": "V100", "quote_external_ref": "vf-qt-0003",
                "rfq_no": "RFQ-20261221-001", "revision": 1, "unit_price_minor": 9000, "currency": "KRW",
                "valid_till": "2027-01-20", "superseded_at": null, "replaces": null}]}
```

- 품의 행마다 유효한 단가확정은 하나다. 이미 확정된 행이 섞이면 문서 전체가 409 `SELECTION_EXISTS`다.
- 바꾸려면 `.../selections/{selection_no}/corrections`에 같은 본문 형식을 보낸다. 대상이 이미 바뀌었으면 409 `SELECTION_SUPERSEDED`다. 이전 확정은 원래 `external_ref`로 계속 조회된다(`superseded_at`).
- 견적행에 단가나 유효기한이 없으면 422 `QUOTE_NOT_ORDERABLE`다.
- 발주는 생기지 않는다. 직원이 [발주등록]에서 확정 건을 불러온다.

### 6.8 응답을 못 받았을 때 재조회

`docker compose`(시연 데이터)에서 실제로 부른 결과다. 같은 키로 다시 보내면 처음 번호를 알려 주고, 키로 조회하면 처음 결과가 나온다.

```text
VDF 구매요청 같은 키 재전송 → 409 {"error": {"code": "PR_EXTERNAL_REFERENCE_EXISTS", "details": {"PurchaseRequisition": "0010001046"}}}
GET .../A_PurchaseRequisitionItem?$filter=PurReqnExternalReference eq 'vf-pr-a1'
  → 200 {"d": {"results": [{"PurchaseRequisition": "0010001046", "PurchaseRequisitionItem": "00001", "ProcurementStatus": "Awaiting Approval", ...}, ...]}}

VDF 메일 같은 승인 키로 dispatch 재호출 → 200, 처음 결과 그대로(attempt_count 1, 다시 보내지 않음)
GET /api/mail/documents/142 → 200 {"delivery_status": "accepted", "message_id": "<142.C01@mail.vdf.example>", "request_for_quotation": "7000000107", ...}

도담 청구품의 같은 키 재전송 → 409 {"error": {"status": 409, "site": "IC", "request_no": "QP20261222001"}}
GET /erp/purchase/sites/IC/approval-requests?interface_key=vf-pr-a1 → 200 [{"request_no": "QP20261222001", "approval_state": "submitted", ...}]
```

메일이 실제로 나갔는지는 Mailpit에서 Message-ID로 찾는다. VDF 메일과 독립 메일 모두 같다.

```text
GET http://127.0.0.1:8025/api/v1/search?query=message-id:142.C01@mail.vdf.example
  → 200 {"messages_count": 1, "messages": [{"MessageID": "142.C01@mail.vdf.example", "From": {"Address": "purchasing@vdf.example"},
         "To": [{"Address": "sales@hangyeol.example"}], "Subject": "견적 요청", "Created": "2026-12-22T00:29:56.831Z", ...}]}
없는 Message-ID → 200 {"messages_count": 0, "messages": []}
```

- 독립 메일은 Ven:Fit이 Message-ID를 정해서 보낸다(예: `<vf-mail-a1.D01@venfit.example>`). SMTP 응답을 못 받으면 같은 Message-ID로 먼저 찾고, 없을 때만 다시 보낸다.
- VDF 메일은 ERP가 Mailpit을 확인한 뒤 `accepted`를 준다. Ven:Fit은 `GET /api/mail/documents/{id}`만 보면 된다.
- 근거: 12/22 `docker compose`에 직접 붙어 부른 결과.

## 7. 멱등·재시도

| 쓰기 | 키 | 같은 키·같은 내용 | 같은 키·다른 내용 | 응답을 못 받았을 때 조회 |
|---|---|---|---|---|
| VDF 구매요청 | `PurReqnExternalReference`(회사 안 하나) | 409 `PR_EXTERNAL_REFERENCE_EXISTS` + `details.PurchaseRequisition` | 같다(본문을 비교하지 않음) | `A_PurchaseRequisitionItem?$filter=PurReqnExternalReference eq '<키>'` |
| 도담 청구품의 | `interface_key`(회사 안 하나) | 409 + `error.site`·`error.request_no` | 같다(본문을 비교하지 않음) | `approval-requests?interface_key=<키>` |
| VDF 메일 초안 | `external_ref` | 201 + 처음 초안 | 409 `MAIL_REFERENCE_CONFLICT` | `GET /api/mail/documents/{id}` |
| VDF 메일 승인·발송 | `approval_key` + `revision` | 200, 처음 결과(발송은 한 번만) | 409 `MAIL_APPROVAL_CONFLICT`·`STALE_REVISION` | `GET /api/mail/documents/{id}` |
| VDF 견적·낙찰 | `ExternalReference` | 200 + 처음 응답 | 409 `EXTERNAL_REFERENCE_CONFLICT` | `A_IntegrationDocument?$filter=ExternalReference eq '<키>'` |
| 도담 견적 | `external_ref` | 200 + 처음 응답 | 409 `EXTERNAL_REF_CONFLICT` | `integration-documents/quote/<키>` |
| 도담 단가확정 | `external_ref` | 200 + 같은 번호, 본문은 현재 상태 | 409 `EXTERNAL_REF_CONFLICT` | `integration-documents/selection/<키>` |

- 구매요청 409는 처음 번호만 알려 준다. 다른 사업장 품의이거나 남의 요청이면 번호를 주지 않는다.
- 견적·선정은 문서 단위로 처리한다. 한 행이라도 거절되면 아무것도 저장하지 않는다.
- 업무 거절은 접수 기록으로 남는다. 같은 키로 다시 보내면 같은 거절이 온다. 접수 조회는 200과 `status: "rejected"`를 준다.
  - VDF: 422만 기록한다. 409(`QUOTE_EXISTS`, `STALE_REVISION`, `QUOTE_CLOSED`)는 기록하지 않는다.
  - 도담: 422와 업무 409(`QUOTE_VERSION_CONFLICT`, `SELECTION_EXISTS`, `SELECTION_SUPERSEDED`)를 기록한다.
- 형식 오류(400), 인증·권한(401·403), 대상 없음(404), 키 충돌(409 `EXTERNAL_REF…`), 장애(5xx)는 기록하지 않는다. 접수 조회는 404다.
- 동시에 같은 키 두 건이 오면 하나만 저장한다. 하나는 201, 하나는 200이다(`test_concurrent_replay`).
- 오류 코드 이름이 ERP마다 다르다(VDF `EXTERNAL_REFERENCE_CONFLICT`, 도담 `EXTERNAL_REF_CONFLICT`). 어댑터가 맞춘다.

## 8. 오류 형식

VDF OData:

```json
{"error": {"code": "EXTERNAL_REFERENCE_CONFLICT", "message": {"value": "같은 외부 참조에 다른 내용이 접수되었습니다."}}}
```

- 업무 코드가 없으면 상태 이름이다: 400 `INVALID_REQUEST`, 401 `UNAUTHENTICATED`, 403 `FORBIDDEN`, 404 `NOT_FOUND`, 409 `CONFLICT`, 422 `UNPROCESSABLE_ENTITY`, 5xx `SERVER_ERROR`.
- 422 접수 거절은 `details.receipt`에 접수 기록이 있다. 구매요청 409는 `details.PurchaseRequisition`이 있다.
- 예외: CSRF 403은 텍스트 본문, OAuth는 `{"error": "<코드>"}`(2.1절)다.

도담:

```json
{"error": {"status": 409, "message": "같은 외부 참조에 다른 견적이 접수되었습니다.", "code": "EXTERNAL_REF_CONFLICT"}}
```

- `code`는 연동 쓰기에만 있다. 그 밖에는 `status`·`message`와 추가 필드(`site`, `request_no`, `request_line`, `selection_no`, `missing`)다.
- 기록되는 거절은 접수 본문 전체가 온다: `{"external_ref", "status": "rejected", "error": {"status", "message", "code", "request_line"}, "erp_registration_no": null, "lines": []}`.
- 예외: OAPI 로그인은 2.4절 형식이다.

업무 코드

| 코드 | ERP | HTTP | 뜻 | 접수 기록 |
|---|---|---|---|---|
| `PR_ITEM_INVALID` | VDF | 422 | 자재·단위·납기 오류 | — |
| `PR_EXTERNAL_REFERENCE_EXISTS` | VDF | 409 | 같은 키의 구매요청 있음 | — |
| `RFQ_INPUT_INVALID` | VDF | 422 | 메일 RFQ 조건 불충족 | — |
| `MAIL_REFERENCE_CONFLICT` | VDF | 409 | 같은 키에 다른 초안 | — |
| `MAIL_APPROVAL_CONFLICT`·`MAIL_NOT_APPROVED`·`MAIL_CLOSED` | VDF | 409 | 승인 키 재사용, 미승인 발송, 닫힌 메일 | — |
| `STALE_REVISION` | VDF | 409 | 메일·견적 판이 바뀜 | — |
| `EXTERNAL_REFERENCE_CONFLICT` | VDF | 409 | 같은 키에 다른 내용 | — |
| `QUOTE_EXISTS`·`QUOTE_CLOSED` | VDF | 409 | RFQ에 견적 있음, 낙찰·취소로 마감 | — |
| `RFQ_NOT_PUBLISHED`·`SUPPLIER_UNAVAILABLE`·`RFQ_ITEM_MISMATCH`·`PR_NOT_APPROVED`·`QUOTE_INVALID`·`AWARD_INVALID` | VDF | 422 | 업무 검증 실패 | 기록 |
| `EXTERNAL_REF_CONFLICT` | 도담 | 409 | 같은 키에 다른 내용 | — |
| `REQUEST_NOT_APPROVED`·`REQUEST_CLOSED`·`REQUEST_LINE_NOT_FOUND`·`QUOTE_LINE_NOT_FOUND`·`QUOTE_REJECTED`·`INVALID_PREVIOUS_QUOTE`·`QUOTE_NOT_ORDERABLE` | 도담 | 422 | 업무 검증 실패 | 기록 |
| `QUOTE_VERSION_CONFLICT`·`SELECTION_EXISTS`·`SELECTION_SUPERSEDED` | 도담 | 409 | 판·확정 충돌 | 기록 |

## 9. mock 가정

| 항목 | 값 | 실제 ERP에서 확인 못 한 점 |
|---|---|---|
| VDF 동의·refresh 수명 | 최초 동의부터 30일, 갱신해도 늘지 않음 | 기본값과 설정 필드 |
| VDF scope ID | OData 서비스 이름, 메일은 `ZMOCK_MAIL_SRV` | scope ID 이름 규칙 |
| VDF 통신 사용자 | Basic, 조회만, 회사 전체 사업장 | 기술 사용자에 권하는 인증 방식, 조회 범위 |
| VDF CSRF | Bearer에도 요구, 쿠키 없이 자격·서비스에 묶은 서명값, 실패 헤더 `Required` | Bearer일 때 생략 여부, 실패 헤더. SAP는 `sap-XSRF_*` 쿠키와 대조 |
| VDF 번호 시작값 | 5절 표 | 시작값 |
| VDF 서명 키·인가 코드 | 키를 정하지 않으면 기동마다 새로 만듦, 코드는 프로세스 메모리 | — |
| VDF `ZMOCK_PROCUREMENT_SRV` | 견적 기록·낙찰·접수 조회·견적 이력·발주 이력·담당자·단가 조건 | SAP 표준 OData에 없는 자리(10절) |
| 도담 Zone·세션 | `D1`, 무활동 30분, 프로세스 메모리, 만료 시 401 | 만료 HTTP 상태·본문 |
| 도담 로그인 오류 | `name`·`message` 값 | 키 오류·만료의 개별 코드 |
| 도담 키 재발급 | 옛 키 즉시 무효, 그 키 세션도 401 | 재발급 때 옛 키 무효 여부 |
| 도담 OAPI 권한 | 세션 사번의 메뉴×행위 권한을 검사 | OAPI가 사용자 권한을 그대로 검사하는지 |
| 도담 번호 | 5절 표 | 발주요청·수취 견적 번호 형식 |

## 10. 실제 ERP와 다른 점

| 항목 | 실제 ERP | mock |
|---|---|---|
| 견적 기록 | SAP SOAP 인바운드 `SupplierQuotationS4Request_In`(XML) | 같은 이름의 JSON POST를 OData 경로에 둠. `ExternalReference`·`ApprovalReference`는 mock 확장 |
| 낙찰 | SAP는 낙찰 뒤 구매 오더·계약으로 이어짐 | `RecordAward`는 `Awarded`만 남기고 후속 문서를 만들지 않음. 정정 없음 |
| RFQ 생성 | SAP Manage RFQs에서 만들고 발행 | 견적요청 메일 첫 발송이 RFQ를 만들고 발행 |
| 접수 조회 | SAP AIF 등 고객사 설정 | `A_IntegrationDocument` |
| CSRF | 헤더 + `sap-XSRF_*` 쿠키 | 헤더만 |
| OData | `$skip`·`$metadata`·서버 페이지 | 없음 |
| 도담 업무 API | 이카운트 `/OAPI/V2/<API>` POST, `BulkDatas` | REST 경로(`/erp/...`). 인증 흐름만 이카운트형 |
| 도담 호출 한도 | 시간당 연속 오류 30건, 1회 300건, API별 하루 5,000건 | 한도 없음 |
| 도담 번호 | `YYYY/MM/DD-N` | `QP`·`PF`·`PO` + 날짜 + 순번 |

## 11. 알려진 한계

- `venfit_mockup`은 옛 인증과 없어진 경로를 써서 새 mock ERP에 붙지 않는다. 고치지 않기로 했다(12/21).
  - `venfit_mockup/server/vdf.ts`가 `X-Api-Key`·`X-Erp-User` 헤더로 `http://127.0.0.1:8101/api` 아래 9개 경로를 부른다: `/master/me`·`/master/items`·`/master/prices`·`/master/suppliers`, `/purchase/purchase-requests`(목록·상세·등록), `/purchase/purchase-history`, `/purchase/quote-handoffs`. 모두 gateway 허용 경로가 아니라 404다.
  - 부르는 곳: `server/actions.ts`(`createPr`·`handoff`·`pr`·`prices`), `server/agent.ts`(`pr`·`items`·`prs`·`prices`·`suppliers`), `server/api.ts`(`prs`), `server/recommendations.ts`(`pr`). 도담 호출은 없다.
- VDF 메일 회신은 실제로 받지 않는다. 시연 데이터와 메일 서버 자리의 내부 경로(`POST /internal/inbox/{회사}/{사업장}`)로만 들어온다.
- 도담 접수 시각 `processed_at`은 UTC, 단가확정 `selected_at`은 서버 현지 시각이다.
