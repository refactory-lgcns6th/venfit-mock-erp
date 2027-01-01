# Ven:Fit 연동 계약 (mock ERP)

Ven:Fit ERP 어댑터가 두 mock 고객사 ERP에 붙을 때 지키는 계약이다. 연동 계약은 이 문서에만 적는다. 실행·계정·직원 화면은 [mock_companies/README.md](../README.md)에 있다.

- 기준: 이 문서와 같은 커밋의 코드와 `mock_companies/tests/`.
- 예시 값(`M20101`, `E2001`, `0010001042`, `QP20261201001`)은 시연 데이터다. `python -B run.py --reset --demo`로 넣는다. 시연 데이터 없이 띄우면 회사와 관리자 계정만 있다.

## 1. 접속

| 항목 | VDF디스플레이 (SAP S/4HANA형) | 도담푸드 (이카운트형) |
|---|---|---|
| 연동 gateway | `http://127.0.0.1:8101` | `http://127.0.0.1:8201` |
| 업무 경로 | `/sap/opu/odata/sap/<서비스>/<엔티티>`, 메일 `/api/mail/...` | `/erp/<master·purchase·receiving>/sites/<사업장>/...` |
| 인증 | `Authorization: Bearer <ERP용 토큰>` (`aud`: `erp-vdf`), POST는 `X-CSRF-Token` 추가 | `Authorization: Bearer <ERP용 토큰>` (`aud`: `erp-dodam`) |
| 연동 조회 계정 | 통신 사용자 `VENFIT_COMM`, 조회만(회사 전체 사업장) | 사원 `E0900`, 조회만(모든 사업장·메뉴 `read`) |
| 권한 단위 | 역할(requester·buyer·approver·admin·reader) × 회사·사업장 | 사번 × 사업장 × 메뉴 × 행위 |
| 본문 | JSON. 조회는 OData V2 `{"d": ...}` | JSON |

- gateway는 3·4절 표의 경로만 연다. 승인, 품목 삭제, 발주, 입고 처리, 기준정보 관리, `/internal/...`은 404다.
- 직원 화면(8100, 8200)과 gateway는 같은 계정·권한·잠금을 쓴다. 직원 화면 경로와 직원 세션은 gateway에서 404다.
- `run.py`, `docker compose`, kind(`deploy/local-up.ps1`) 어느 쪽으로 띄워도 주소가 같다.

## 2. 인증

두 ERP 모두 Keycloak이 발급한 ERP용 access token을 `Authorization: Bearer <ERP용 토큰>` 헤더로 받는다. 직원 로그인 ID는 두 ERP 모두 사번이다. 토큰의 `empNo` 클레임이 곧 ERP 사용자 ID(VDF)·사번(도담)이므로 Ven:Fit에 별도 대응 표가 없다. 요청 헤더 `X-Erp-User`, `X-Emp-No`로 신원을 바꿀 수 없다.

### 2.1 토큰 발급과 교환

- **직원 호출:** Ven:Fit 백엔드가 사용자의 로그인 access token을 Keycloak 표준 토큰 교환으로 ERP용 토큰으로 바꾼다. 로그인 토큰(`aud` `venfit-backend`)이나 다른 ERP용 토큰을 보내면 401이다.
  - 교환 요청: `grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token`(로그인 access token), `subject_token_type=urn:ietf:params:oauth:token-type:access_token`, `audience`(`erp-vdf` 또는 `erp-dodam`), `scope`(`erp-vdf-aud` 또는 `erp-dodam-aud`, 쓰기면 `erp.write` 추가). 백엔드 클라이언트 인증이 필요하고, Keycloak에서 클라이언트마다 토큰 교환 스위치를 켜야 한다.
  - `aud` scope(`erp-vdf-aud`, `erp-dodam-aud`)를 요청하지 않으면 Keycloak이 400 `invalid_request`("Requested audience not available")를 돌려준다.
  - 쓰기 역할이 없는 사용자가 `erp.write`를 요청하면 오류 없이 그 scope만 빠진 토큰이 200으로 온다. 백엔드는 응답의 `scope`를 확인한 뒤 등록을 부른다.
  - 교환한 토큰의 유효 시간은 로그인 토큰의 남은 시간을 넘지 못한다. 로그인 토큰이 곧 끝나면 먼저 갱신한 뒤 교환한다.
- **무인 조회 호출:** ERP별 조회 전용 클라이언트(client credentials)로 토큰을 받는다. Keycloak 고정값 클레임 매퍼로 `empNo`에 `VENFIT_COMM`(VDF)·`E0900`(도담)을 넣는다. 이 클라이언트에는 `erp.write`를 붙이지 않는다(`erp.write`를 요청하면 Keycloak이 400 `invalid_scope`를 돌려준다).
- 팀 Keycloak의 `iss` 주소·realm 이름, 인증서 배포, 설정 시점은 아직 정해지지 않았다.

```bash
curl -s -H "Authorization: Bearer $VDF_TOKEN" 'http://127.0.0.1:8101/sap/opu/odata/sap/API_PRODUCT_SRV/A_Product?$top=1'
curl -s -H "Authorization: Bearer $DODAM_TOKEN" 'http://127.0.0.1:8201/erp/purchase/sites/IC/approval-requests/QP20261201001'
```

### 2.2 토큰 검증과 설정

두 gateway는 `kit/oidc.py`의 같은 검증 순서를 따른다.

1. 토큰 헤더의 `alg`가 `RS256`이고 `kid`가 있는지 확인한다. 아니면 공개키를 찾지 않고 바로 401이다.
2. 공개키 목록(JWKS)을 받는다(`timeout=5`초, 캐시 300초). 연결·시간 초과·HTTP 오류·깨진 JSON·빈 키 목록·발급자 미설정은 모두 502다.
3. `kid`로 서명 키를 찾는다. 모르는 `kid`가 오면 목록을 다시 받되, 마지막으로 받은 지 30초 안이면 다시 받지 않는다. 그래서 키 교체 직후 최대 30초는 401이 날 수 있다. 다시 받는 중의 연결·목록 오류는 502, 맞는 키가 없으면 401이다.
4. 서명, `iss`, `aud`(`erp-vdf` / `erp-dodam`), `exp`(필수)를 확인한다. 시계 오차는 `leeway=30`초까지 허용한다. 실패는 401이다.
5. `empNo`가 비어 있지 않은 문자열인지 확인한다. 아니면 401이다.
6. GET은 `erp.write`가 필요 없고, POST는 `scope` 클레임(공백으로 구분된 문자열)에 정확히 `erp.write`가 있는지 본다. `erp.read`는 없고, 부분 일치나 `roles`·`scp` 클레임은 쓰지 않는다. 없으면 403이다.
7. `empNo`의 현재 계정·잠금·업무 권한을 ERP DB에서 확인한다. 실패는 403이다.

환경변수

- `ERP_TOKEN_ISSUER`: 토큰 발급자(`iss`) 주소. 비어 있으면 직원 화면은 되지만 연동 호출은 502다.
- `ERP_TOKEN_JWKS_URL`: 공개키 목록 주소(선택). 비어 있으면 `ERP_TOKEN_ISSUER` 뒤에 `/protocol/openid-connect/certs`를 붙인다. 컨테이너 안팎의 주소 차이를 처리할 때 따로 준다.
- `SSL_CERT_FILE`: 사설 인증서 검증이 필요할 때 표준 환경변수를 쓴다.
- `aud`는 회사별 상수(`erp-vdf`, `erp-dodam`)이며 환경변수로 바꾸지 않는다.
- 근거 테스트: `tests/test_oidc.py`(`test_claims_and_signature`, `test_write_scope_is_an_exact_word`, `test_jwks_failure_is_502`, `test_key_rotation_and_forged_kid_cooldown`), `tests/test_integration_auth.py`(`test_token_problems_are_401`, `test_scope_and_account_problems_are_403`, `test_locked_account_is_403_until_unlocked`, `test_missing_public_keys_are_502`, `test_identity_comes_only_from_the_token`).

### 2.3 조회 전용 계정

- `erp.write`가 있는 토큰으로 호출해도 VDF `VENFIT_COMM`과 도담 `E0900`은 gateway가 쓰기(POST)를 403으로 막는다. 관리자가 VDF 역할을 바꾸거나 도담 쓰기 권한을 더 줘도 같다.
- VDF `VENFIT_COMM`은 소속 사업장(`IC`)과 관계없이 회사 전체 사업장의 조회 허용 엔티티와 메일을 읽는다. 다른 회사 문서는 404다.
- 두 계정 모두 직원 화면에는 로그인할 수 없다.
- 근거 테스트: `tests/test_integration_auth.py`(`test_scope_and_account_problems_are_403`, `test_comm_reader_reads_every_plant_but_cannot_write`).

### 2.4 VDF CSRF

1. 서비스 루트에 `GET` + `Authorization: Bearer $VDF_TOKEN` + `X-CSRF-Token: Fetch`를 보낸다. OData는 `/sap/opu/odata/sap/<서비스>`, 메일은 `/api/mail`이다.
2. 응답 헤더 `X-CSRF-Token` 값을 그 서비스의 POST에 넣는다.
3. 값이 없거나 틀리면 403, 헤더 `X-CSRF-Token: Required`, 본문 텍스트 `CSRF Token required`다. `erp.write`가 없어 나는 403에는 `X-CSRF-Token` 헤더가 없다.

- 토큰은 access token과 서비스에 묶인다. 쿠키는 없다. access token이 바뀌면 CSRF 토큰도 다시 받는다.
- 서명 키 환경변수는 `VDF_CSRF_KEY`다. 비어 있으면 기동마다 새로 만들므로, k8s에서 파드가 재시작되면 전에 받은 CSRF 토큰은 아래 `Required` 403이 된다.
- 어댑터는 403과 `X-CSRF-Token: Required`를 함께 받으면 CSRF 토큰을 다시 받아 한 번만 재시도한다. 이 403은 업무 처리 전에 나므로 재시도해도 중복 등록되지 않는다.
- 루트 GET 본문은 `{"d": {"EntitySets": [...]}}`다.
- 근거 테스트: `tests/test_integration_auth.py`(`test_challenge_and_csrf_bound_to_token_and_service`).

### 2.5 인증·권한 오류 (401 · 403 · 502)

| 상황 | 응답 | 비고 |
|---|---|---|
| 토큰 없음, 형식·서명·`iss`·`aud`·`exp`·`alg` 오류, `kid` 없음·맞는 키 없음, `empNo` 없음 | 401 | VDF는 `WWW-Authenticate: Bearer` 포함 |
| POST인데 `erp.write` 없음 | 403 | VDF `FORBIDDEN`, 도담 `토큰에 erp.write scope가 없습니다.` |
| 계정 없음·잠김, 업무 권한 없음, 조회 전용 계정으로 POST | 403 | VDF `FORBIDDEN`, 도담: 계정 없음·잠김은 `사용할 수 없는 사번입니다.`, 업무 권한 없음은 `권한이 없습니다: <사업장> / <메뉴> / <행위>` |
| VDF CSRF 토큰 없음·불일치 | 403 | 헤더 `X-CSRF-Token: Required`, 본문 텍스트 `CSRF Token required` |
| 다른 사업장·회사 문서 | 404 / 403 | VDF는 404(존재를 숨김, `VENFIT_COMM`은 다른 회사만 404). 도담은 그 사업장 권한이 없으면 403, 문서가 없으면 404 |
| `ERP_TOKEN_ISSUER` 미설정, Keycloak 공개키 목록 조회 실패(5초 초과 포함), 기준정보 서비스 연결 실패·응답 오류 | 502 | 토큰 오류(401)로 보지 않음 |

- `X-Api-Key`, `X-Erp-User`, `X-Emp-No`, `Authorization: Basic`만 보내면 401이다(`tests/test_integration_auth.py` `test_token_problems_are_401`).
- gateway는 거절을 다른 계정으로 바꿔 재시도하지 않는다. 토큰의 `empNo`로만 검사한다.

## 3. VDF 허용 경로

공통 규칙

- 쿼리는 `$filter`와 `$top`만 받는다. `$filter`는 `속성 eq '값'`을 `and`로 잇는 형식만 된다. 표에 없는 속성은 400이다.
- `$skip`·`$select`·`$expand`·`$metadata`·`$batch`는 없다. 컬렉션은 사용자 범위 안 전부를 준다. 페이지가 없다.
- 컬렉션은 `{"d": {"results": [...]}}`, 키 조회는 `{"d": {...}}`다. 키 조회에는 쿼리를 붙일 수 없다.
- 문서 키는 10자리, 품목 키는 5자리 문자열이다. 길이가 다르면 400이다.
- 조회 날짜는 `/Date(<UTC 자정 ms>)/`다. 구매요청 등록의 `DeliveryDate`도 같다. 견적 기록은 `YYYY-MM-DD`다.
- 수량·금액은 십진 문자열이다(`"10"`, `"120000"`). 금액 소수 자릿수는 통화 자릿수(KRW 0, USD 2) 이하다.

| 서비스 | 엔티티 | 메서드 | `$filter` 속성 | 키 | 역할 |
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
| | `A_BusinessPartnerTaxNumber` | GET | BusinessPartner, BPTaxType, BPTaxNumber | BusinessPartner, BPTaxType | 모두 |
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
| | `RecordAward`(Ven:Fit 미사용) | POST | — | — | buyer |

- Ven:Fit은 업체별 최종 유효 견적만 보내고 선정 결과는 보내지 않는다(API 명세 A-07).
- "모두"는 잠기지 않은 사용자 전부다. reader는 통신 사용자다(2.3절).
- 연결 확인은 `GET .../API_PRODUCT_SRV/A_Product?$top=1`로 한다. 현재 사용자 엔티티는 없다.
- `A_PurchaseOrderHistory` 행마다 사업장 `Plant`, 약속 납기 `AgreedDeliveryDate`, 입고 이력 `GoodsReceipts[]`(`PostingDate`, `Quantity`, `GoodsMovementType` 101·102, `IsReversal`)가 있다. 확정된 구매 오더만 나온다.
- 사업자등록번호로 거래처를 찾으려면 `A_BusinessPartnerTaxNumber?$filter=BPTaxNumber eq '0000010018'`을 부른다. 하이픈 없는 10자리이고, `BusinessPartner`가 거래처 코드(`Supplier`)다. 번호가 없는 거래처는 행이 없다. 도담 `biz_no`는 하이픈이 있으므로 숫자만 남겨 비교한다.
- `A_SupplierQuotationItem.AwardedQuantity`는 낙찰 수량이다. 낙찰 전에는 `"0"`이다.
- `A_PurchaseRequisitionItem.YY1_ResponsibleBuyer`는 그 사업장의 담당 구매자 로그인(사번)이다. 기준정보에 없으면 `null`이다.
- `A_PurchaseRequisitionItem.IsDeleted`는 품목이 삭제되면 `"X"`, 아니면 `""`다. 삭제된 행도 목록·상세에 계속 나온다(404로 바꾸지 않음). `RequestedQuantity`는 원래 수량 그대로이므로 `"X"`면 남은 수량을 0으로 본다. 모든 행이 삭제되면 구매요청 전체가 삭제된 것이다(`tests/test_pr_delete.py` `test_vdf_delete_access_and_transitions`).

메일(쓰기 buyer, GET buyer·reader)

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

- RFQ 초안 조건: 구매요청 2차 승인, 품목 잔량 있음(삭제된 행은 잔량 0), 기한이 미래, 거래처 담당자가 사용 중, 구매조직 차단 없음, `recipient`가 담당자 이메일. 어긋나면 422 `RFQ_INPUT_INVALID`다.
- 처음 발송에 성공하면 ERP가 RFQ와 입찰 공급사를 만들고 발행한다(`RFQLifecycleStatus: "Published"`). 응답 `request_for_quotation`에 RFQ 번호가 온다. 발송이 실패하면 RFQ는 `InPreparation`이고 그 RFQ로 견적을 기록하면 422다.
- 아직 발송하지 않은 `RFQ` 메일은 포함된 품목이 삭제되면 발송(`dispatch`) 때 422 `RFQ_INPUT_INVALID`가 난다. 이미 발행된 RFQ의 `INQUIRY` 메일은 삭제 뒤에도 보낼 수 있다.
- dispatch 응답은 200(`delivery_status` `accepted`·`failed`) 또는 202(`pending`·`unknown`)다. 202면 같은 키로 dispatch를 다시 부른다. ERP가 Mailpit(`VDF_MAILPIT_URL`)에서 발송을 확인한다. SMTP는 `VDF_SMTP_HOST`·`VDF_SMTP_PORT`(기본 127.0.0.1:1025)다.
- 초안 수정(`PUT`), 읽음 표시, 발주서(`PO`) 메일은 직원 화면만 한다. 연동에서 `kind`나 `template`이 `PO`면 403이다. 직원 화면에서 만든 메일은 연동 approve가 409다.
- 낙찰이나 발주가 생기면 그 RFQ에 걸린 보내지 않은 메일은 닫힌다(409 `MAIL_CLOSED`).
- 받은 메일은 사용자 사업장 것을 모두 준다(통신 사용자는 회사 전체). RFQ 회신을 고르는 일은 Ven:Fit Mail 어댑터가 한다. `request_for_quotation`은 회신이 이어진 RFQ 번호이고, 발주서 회신이나 미연결이면 `null`이다.
- 근거 테스트: `test_vdf_sap` `test_mail_only_publishes_after_confirmed_delivery`, `test_staff_mail_cannot_be_approved_through_external_api`, `test_vdf_mail_inbound`, `test_pr_delete` `test_vdf_inquiry_and_pending_rfq_mail`.

## 4. 도담 허용 경로

경로는 `/erp` 뒤, 사업장 `{site}`는 `HQ`·`IC`·`AS`다.

| 메서드 | 경로 | 메뉴/행위 | 용도 |
|---|---|---|---|
| GET | `/master/sites/{site}/me` | (토큰만) | 사번·이름·부서·그 사업장 권한 |
| GET | `/master/sites/{site}/items` | MST/read | 품목, 포장 `pack_uom_code`·`pack_qty_milli` |
| GET | `/master/sites/{site}/vendors` | MST/read | 거래처, 사용여부 `use_yn` |
| GET | `/master/sites/{site}/prices?item=&vendor=&on=` | MST/read | 단가 이력. `vendor_code`가 없으면 공통 단가 |
| GET | `/purchase/sites/{site}/approval-requests?state=&open=1&interface_key=` | PUR_REQ/read | 청구품의 목록 |
| GET | `/purchase/sites/{site}/approval-requests/{no}` | PUR_REQ/read | 상세: 잔량, 담당 구매자 사번 `buyer_emp_no`(없으면 `null`), 발주, RFQ, 첨부, 이력. PRC_FIX/read가 있으면 `selections` |
| POST | `/purchase/sites/{site}/approval-requests` | PUR_REQ/create | 청구품의 등록. `submit: true`면 상신까지 |
| POST | `/purchase/sites/{site}/approval-requests/{no}/quotes` | RFQ/create | 공급사 견적 기록 |
| GET | `/purchase/sites/{site}/integration-documents/quote/{external_ref}` | RFQ/read | 견적 접수 조회 |
| POST | `/purchase/sites/{site}/approval-requests/{no}/selections` | PRC_FIX/create | 단가확정(업체 선정) 기록. Ven:Fit 미사용 |
| POST | `/purchase/sites/{site}/approval-requests/{no}/selections/{selection_no}/corrections` | PRC_FIX/create | 단가확정 정정. Ven:Fit 미사용 |
| GET | `/purchase/sites/{site}/integration-documents/selection/{external_ref}` | PRC_FIX/read | 단가확정 접수 조회 |
| GET | `/purchase/sites/{site}/purchase-orders?request_no=` | PUR_ORD/read | 발주(직원이 등록) |
| GET | `/purchase/sites/{site}/purchase-history?item=&vendor=` | PUR_ORD/read | 발주 이력, 입고 반영 `received_qty_milli`·`last_received_at` |
| GET | `/receiving/sites/{site}/receipts?order_no=` | RCV/read | 입고 행: 입고·검사·재고 반영 |

- 상신(`/submit`), 승인·반려·종결, 품목 삭제(`/delete`), 견적요청서, 발주 등록, 입고 처리는 직원 화면만 한다.
- 페이지가 없다. 목록은 조건에 맞는 전부를 준다.
- 수량은 `*_milli`(1/1000 정수), 금액은 `*_minor`(통화 최소 단위 정수)다. 사람이 읽는 수량(`requested`, `remaining`)도 함께 온다.
- 발주 행의 `quote: {response_id, line, rfq_no, selection_no}`는 그 발주가 쓴 견적·단가확정이다.
- 청구품의의 `lines[].deleted`와 최상위 `deleted`는 `{at, by, reason}` 또는 `null`이다(모든 행이 삭제되면 최상위 `deleted`에 값이 들어감). 삭제된 행도 목록·상세에 계속 나오고 잔량은 0이다. 목록의 `open=1`은 종결되지 않은 품의를 뜻하므로 모두 삭제된 품의도 나온다(`tests/test_pr_delete.py` `test_dodam_delete_access_and_transitions`).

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
- `SupplierQuotationExternalID`는 공급사 견적번호(10자 이하, 선택)다. 연동 키는 `ExternalReference`(1~64자)다.
- `QuotedTotalAmount`는 공급사가 낸 품목 합계이고 필수다. `NetPriceAmount`는 `PriceBasisQuantity`당 단가다. 견적서에 단가가 없으면 둘 다 뺀다. 하나만 보내면 400이다.
- 납기는 `ScheduleLineDeliveryDate`(날짜)나 `LeadDays`(0 이상 정수, 일수) 중 하나가 있어야 한다. 둘 다 없으면 400이다.
- 단가나 납기일이 없는 견적도 기록된다. 직원이 견적 수정으로 채우기 전에는 발주가 409다.
- 낙찰(6.4)을 기록하지 않아도 직원은 최신 견적으로 발주할 수 있다.
- 수정은 `SupplierQuotation`과 헤더 `If-Match: "rev-N"`을 함께 보낸다. 같은 견적 번호, 200, `ETag: "rev-N+1"`이다. 이전 판은 `A_SupplierQuotationHistory`로 본다. 신규 견적에 `If-Match`를 주면 400이다.
- 삭제된 구매요청 품목행이 하나라도 있으면 문서 전체가 422 `PR_ITEM_DELETED`로 거절된다(행 번호는 오류 메시지). 삭제된 행을 빼고 새 `ExternalReference`로 다시 보낸다. 이미 접수된 `ExternalReference`의 재전송은 삭제 뒤에도 처음 결과를 준다(`tests/test_pr_delete.py` `test_vdf_replays_quote_and_award_after_delete`).

### 6.4 VDF 낙찰(업체 선정)

Ven:Fit은 이 경로를 쓰지 않는다(3절).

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
- 삭제된 구매요청 품목행이 하나라도 있으면 문서 전체가 422 `PR_ITEM_DELETED`로 거절된다(행 번호는 오류 메시지). 삭제된 행을 빼고 새 `ExternalReference`로 다시 보내며, 이미 접수된 `ExternalReference`의 재전송은 처음 결과를 준다.

### 6.5 도담 청구품의 등록

`POST /erp/purchase/sites/IC/approval-requests`(요청자 토큰). 테스트 `QuoteReceiptsTest.setUpClass` 본문에 `interface_key`를 더했다.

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
- 삭제된 품목행이 하나라도 있으면 문서 전체가 422 `PR_ITEM_DELETED`로 거절된다(행 번호는 `error.request_line`). 삭제된 행을 빼고 새 `external_ref`로 다시 보낸다. 이미 접수된 `external_ref`의 재전송은 삭제 뒤에도 처음 결과를 준다(`tests/test_pr_delete.py` `test_dodam_replays_quote_selection_and_correction_after_delete`).

### 6.7 도담 단가확정(업체 선정)

Ven:Fit은 이 경로를 쓰지 않는다. 선정 결과는 ERP로 보내지 않는다(API 명세 A-07).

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
- 선정과 선정 정정 모두 삭제된 품목행이 하나라도 있으면 문서 전체가 422 `PR_ITEM_DELETED`로 거절된다(행 번호는 `error.request_line`). 삭제된 행을 빼고 새 `external_ref`로 다시 보내며, 이미 접수된 `external_ref`의 재전송은 삭제 뒤에도 200과 같은 번호를 준다(본문은 현재 상태, §7).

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
- 예외: CSRF 403은 텍스트 본문(2.4절)이다.

도담:

```json
{"error": {"status": 409, "message": "같은 외부 참조에 다른 견적이 접수되었습니다.", "code": "EXTERNAL_REF_CONFLICT"}}
```

- `code`는 연동 쓰기에만 있다. 그 밖에는 `status`·`message`와 추가 필드(`site`, `request_no`, `request_line`, `selection_no`, `missing`)다.
- 기록되는 거절은 접수 본문 전체가 온다: `{"external_ref", "status": "rejected", "error": {"status", "message", "code", "request_line"}, "erp_registration_no": null, "lines": []}`.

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
| `PR_ITEM_DELETED` | VDF·도담 | 422 | 삭제된 구매요청·청구품의 품목행 포함(VDF는 메시지, 도담은 `error.request_line`에 행 번호) | 기록 |
| `QUOTE_VERSION_CONFLICT`·`SELECTION_EXISTS`·`SELECTION_SUPERSEDED` | 도담 | 409 | 판·확정 충돌 | 기록 |

## 9. mock 가정

| 항목 | 값 | 실제 ERP에서 확인 못 한 점 |
|---|---|---|
| VDF 통신 사용자 | 조회만, 회사 전체 사업장 | 기술 사용자의 조회 범위 |
| VDF CSRF | Bearer에도 요구, 쿠키 없이 토큰·서비스에 묶은 서명값, 실패 헤더 `Required` | Bearer일 때 생략 여부, 실패 헤더. SAP는 `sap-XSRF_*` 쿠키와 대조 |
| VDF 번호 시작값 | 5절 표 | 시작값 |
| VDF 사업자등록번호 | `A_BusinessPartnerTaxNumber`의 `BPTaxType`은 `KR2`, `BusinessPartner`는 거래처 코드와 같음 | 한국 사업자등록번호의 세금번호 유형 코드, 비즈니스 파트너 번호와 공급업체 번호의 관계 |
| VDF CSRF 서명 키 | `VDF_CSRF_KEY`를 정하지 않으면 기동마다 새로 만듦 | — |
| VDF `ZMOCK_PROCUREMENT_SRV` | 견적 기록·낙찰·접수 조회·견적 이력·발주 이력·담당자·단가 조건 | SAP 표준 OData에 없는 자리(10절) |
| VDF 담당 구매자 | `A_PurchaseRequisitionItem.YY1_ResponsibleBuyer`(고객 확장 필드 이름 규칙) | 담당 구매자를 주는 표준 필드가 있는지 |
| VDF 구매요청 품목 삭제 | `A_PurchaseRequisitionItem.IsDeleted`에 삭제 시 `"X"`, 아니면 `""` | 필드는 SAP API에 있으나 삭제 표시 값 `"X"` 여부 |
| 도담 연동 권한 | 토큰 사번의 메뉴×행위 권한을 검사 | 실제 이카운트 API가 사용자 권한을 그대로 검사하는지 |
| 도담 번호 | 5절 표 | 발주요청·수취 견적 번호 형식 |
| 도담 청구품의 삭제 | `lines[].deleted`와 최상위 `deleted`를 `closed`와 같은 `{at, by, reason}` 또는 `null`로 반환 | 실제 이카운트 API의 삭제 표시 필드와 구조 |

## 10. 실제 ERP와 다른 점

| 항목 | 실제 ERP | mock |
|---|---|---|
| 견적 기록 | SAP SOAP 인바운드 `SupplierQuotationS4Request_In`(XML) | 같은 이름의 JSON POST를 OData 경로에 둠. `ExternalReference`·`ApprovalReference`는 mock 확장 |
| 낙찰 | SAP는 낙찰 뒤 구매 오더·계약으로 이어짐 | `RecordAward`는 `Awarded`만 남기고 후속 문서를 만들지 않음. 정정 없음 |
| RFQ 생성 | SAP Manage RFQs에서 만들고 발행 | 견적요청 메일 첫 발송이 RFQ를 만들고 발행 |
| 접수 조회 | SAP AIF 등 고객사 설정 | `A_IntegrationDocument` |
| CSRF | 헤더 + `sap-XSRF_*` 쿠키 | 헤더만 |
| OData | `$skip`·`$metadata`·서버 페이지 | 없음 |
| 연동 인증 | SAP OAuth·Basic, 이카운트 OAPI 세션 | 두 ERP 모두 Keycloak ERP용 Bearer 토큰(2절) |
| 도담 업무 API | 이카운트 `/OAPI/V2/<API>` POST, `BulkDatas` | REST 경로(`/erp/...`) |
| 도담 호출 한도 | 시간당 연속 오류 30건, 1회 300건, API별 하루 5,000건 | 한도 없음 |
| 도담 번호 | `YYYY/MM/DD-N` | `QP`·`PF`·`PO` + 날짜 + 순번 |

## 11. 알려진 한계

- `venfit_mockup`은 옛 인증과 없어진 경로를 써서 새 mock ERP에 붙지 않는다. 고치지 않기로 했다(12/21).
  - `venfit_mockup/server/vdf.ts`가 `X-Api-Key`·`X-Erp-User` 헤더로 `http://127.0.0.1:8101/api` 아래 9개 경로를 부른다: `/master/me`·`/master/items`·`/master/prices`·`/master/suppliers`, `/purchase/purchase-requests`(목록·상세·등록), `/purchase/purchase-history`, `/purchase/quote-handoffs`. 모두 gateway 허용 경로가 아니라 404다.
  - 부르는 곳: `server/actions.ts`(`createPr`·`handoff`·`pr`·`prices`), `server/agent.ts`(`pr`·`items`·`prs`·`prices`·`suppliers`), `server/api.ts`(`prs`), `server/recommendations.ts`(`pr`). 도담 호출은 없다.
- VDF 메일 회신은 실제로 받지 않는다. 시연 데이터와 메일 서버 자리의 내부 경로(`POST /internal/inbox/{회사}/{사업장}`)로만 들어온다.
- 도담 접수 시각 `processed_at`은 UTC, 단가확정 `selected_at`은 서버 현지 시각이다. 컨테이너 이미지의 시간대는 `Asia/Seoul`이다.
- 직원이 VDF 화면에서 새로 쓰는 견적요청 메일 본문에는 삭제된 구매요청 품목행이 들어가지 않고, 모두 삭제되었으면 409다. 삭제 전에 써 둔 초안은 고치거나 막지 않지만, 여러 공급사에 한 번에 보내기는 그 초안 대신 새 본문으로 보낸다.
