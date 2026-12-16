# ERP 어댑터 설계안

2026-12-16 요구사항 명세서, 이 브랜치의 구매 이력 어댑터 연구([README](README.md), [연결 방법론](../erp-adapter-methodology.md)), 가상 ERP 두 곳(VDF, 도담)의 외부 API를 합쳐 2026-12-16에 정리한 설계안입니다. 아직 구현하지 않은 부분은 구현된 것으로 보지 않습니다.

---

## 1. ERP Adapter를 왜 만드는가?

Ven:Fit은 제조업 고객사마다 서로 다른 ERP 환경에 설치되어야 합니다.

고객사마다 ERP 종류, API 규격, 데이터베이스 구조, 인증 방식, 업무 절차가 다릅니다.

| 구분 | VDF | 도담푸드 | 신규 고객사 |
|---|---|---|---|
| ERP | Odoo형 | 국산 ERP형 | SAP, 자체 구축 등 |
| 연동 방식 | REST API | REST API | API, DB, CSV 등 |
| 거래처 | Supplier | Vendor | Partner 등 |
| 거래 가능 여부 | `active = 1` | `use_yn = Y` | 고객사별 상이 |
| 구매요청 | PR | 구매품의 | 고객사별 상이 |
| 메일 | ERP 내장 | 독립 메일 | 고객사별 상이 |

이 차이를 구매 업무 서비스에서 직접 처리하면 고객사가 추가될 때마다 서비스 전체에 수정이 발생합니다.

따라서 ERP Adapter의 목표는 다음과 같습니다.

> **고객사마다 다른 ERP의 연결 방법과 데이터 구조를 탐색하고, 검증된 매핑을 재사용하여 Ven:Fit이 동일한 인터페이스로 구매 업무를 수행할 수 있도록 한다.**

---

## 2. 전체 아키텍처

```text
┌──────────────────────────────────────────────────────┐
│                    Ven:Fit                           │
│                                                      │
│  구매요청    공급업체 추천    견적 비교    업체 선정    │
│                                                      │
│           업무 처리 · 사용자 승인 · 권한 검증          │
└─────────────────────────┬────────────────────────────┘
                          │
                 공통 ERP Interface
                          │
┌─────────────────────────▼────────────────────────────┐
│                    ERP Adapter                       │
│                                                      │
│  ┌────────────────────────────────────────────────┐  │
│  │          고객사 설정 및 연결 정보 관리           │  │
│  └────────────────────────────────────────────────┘  │
│                                                      │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────┐  │
│  │ API Adapter  │ │  DB Adapter  │ │ CSV Adapter │  │
│  │              │ │              │ │             │  │
│  │ REST API     │ │ Schema 분석  │ │ Header 분석 │  │
│  │ OpenAPI      │ │ 값 기반 추론 │ │ 컬럼 매핑   │  │
│  │ OData        │ │ SQL Recipe   │ │ 파일 검증   │  │
│  └──────────────┘ └──────────────┘ └─────────────┘  │
│                                                      │
│       Mapping Engine · Validation · Template         │
│                                                      │
│          전송 관리 · 결과 조회 · 중복 방지            │
└────────────┬──────────────┬──────────────┬───────────┘
             │              │              │
             ▼              ▼              ▼
         VDF ERP       도담푸드 ERP      신규 고객 ERP
```

설계는 크게 두 단계로 나눕니다.

| 구분 | 설치 단계 | 운영 단계 |
|---|---|---|
| 목적 | ERP 연결 방법 발견 | 실제 구매 업무 처리 |
| 담당자 | 고객사 IT 담당자 | 구매 요청자·구매 담당자 |
| 주요 기능 | 탐색, 매핑, 검증, 설정 저장 | 조회, 등록, 결과 확인 |
| 실행 시점 | 최초 설치 및 변경 시 | 업무 요청 발생 시 |
| 결과물 | 고객사별 연결 설정 및 템플릿 | 표준화된 업무 데이터와 처리 결과 |

**기존에 조사한 내용은 설치 단계와 구매 이력 조회에 집중되어 있습니다. 여기에 요구사항 명세서가 정의하는 운영 단계를 확장해야 합니다.**

---

# Part 1. 설치 단계 — ERP 연결 자동화

## 3. ERP 연결 방식

기존 연구에서 결정한 혼합 방식을 유지합니다.

### 연결 우선순위

```text
고객사 ERP
    │
    ├─ API 제공 가능?
    │     └─ YES → API Adapter
    │
    ├─ 읽기 전용 DB 접근 가능?
    │     └─ YES → DB Adapter
    │
    ├─ 데이터 파일 제공 가능?
    │     └─ YES → CSV Adapter
    │
    └─ 모두 불가능
          └─ 고객사 IT 협의 및 추가 연동 개발
```

| 우선순위 | 방식 | 특징 | 적용 범위 |
|---|---|---|---|
| 1 | API | 공식 인터페이스 활용 | 조회·허용된 등록 |
| 2 | Read-only DB | 데이터 구조 분석 및 SQL 조회 | 조회 |
| 3 | CSV | 파일 기반 데이터 매핑 | 제한적 조회·동기화 |
| 보조 | 화면·API 관찰 | 고객사 승인하에 인터페이스 확인 | 연결 방법 조사 |

조회 경로와 쓰기 경로는 독립적으로 구성합니다.

예를 들어 구매 이력은 DB에서 조회하더라도 견적 등록은 ERP 공식 API로 처리할 수 있습니다.

---

## 4. API가 있는 ERP

기존 `erp_adapter.py`에 구현된 방식을 활용합니다.

### 4.1 OpenAPI 기반 탐색

```text
OpenAPI 문서 입력
        ↓
GET API 목록 추출
        ↓
구매 관련 API 후보 탐색
        ↓
담당자 경로 선택
        ↓
요청 파라미터 및 응답 필드 매핑
        ↓
표본 데이터 검증
        ↓
Route 저장
```

기존 구현 함수는 다음과 같습니다.

| 함수 | 역할 |
|---|---|
| `openapi_reads()` | 조회 가능한 API 후보 추출 |
| `openapi_route()` | 선택한 API의 매핑 설정 생성 |
| `odata_entities()` | OData 엔터티 및 속성 탐색 |
| `odata_route()` | OData 조회 설정 생성 |
| `mock_route()` | VDF·도담의 사전 정의된 매핑 |
| `purchase_history()` | 구매 이력 조회 및 공통 모델 변환 |

### 4.2 고객사별 매핑 설정 예시

다음은 기존 `Route` 개념을 확장한 설정 예시입니다.

**VDF**

```yaml
erp: vdf
connection_type: rest

purchase_history:
  path: /purchase/purchase-history
  item_filter: item          # ?item=<품목코드>
  fields:                    # PurchaseLine 필드: ERP 응답 필드
    order_id: order_id
    supplier_id: supplier
    item_code: item_code
    ordered_at: awarded_at
    quantity_milli: qty_milli
    unit_price_minor: unit_minor
    promised_on: delivery_on
    currency: currency
```

**도담푸드**

```yaml
erp: dodam
connection_type: rest

purchase_history:
  path: /purchase/sites/{site}/purchase-history
  item_filter: item
  fields:
    order_id: order_no
    supplier_id: vendor_code
    item_code: item_code
    ordered_at: ordered_on
    quantity_milli: ordered_qty_milli
    unit_price_minor: unit_price_minor
    last_received_at: last_received_at
    currency: currency
```

필드 대응은 `mock_route()`에 들어 있는 값 그대로입니다.

이 구조에서는 지원 가능한 ERP가 추가되면 매핑 설정을 등록하고 검증하여 공통 로직을 재사용할 수 있습니다.

---

## 5. API가 없는 ERP

기존 연구의 핵심인 **데이터 값 기반 스키마 탐색**을 적용합니다.

### 문제 상황

고객사 ERP 데이터베이스에 다음과 같은 테이블이 있다고 가정합니다.

| C001 | C002 | C003 | C004 | C005 |
|---|---|---:|---:|---:|
| P001 | MAT01 | 10 | 5,000 | 50,000 |
| P002 | MAT02 | 20 | 3,000 | 60,000 |
| P003 | MAT03 | 5 | 8,000 | 40,000 |

컬럼 이름만 보면 어떤 값이 수량이고 어떤 값이 단가인지 알기 어렵습니다.

하지만 데이터의 관계를 분석하면 후보를 추론할 수 있습니다.

```text
C003 × C004 = C005

10 × 5,000 = 50,000
20 × 3,000 = 60,000
 5 × 8,000 = 40,000
```

| 분석 대상 | 탐색 방법 |
|---|---|
| 테이블 관계 | 참조 키, 값 중복률 및 포함 관계 |
| 수량·단가·금액 | 수량 × 단가 ≈ 금액 |
| 날짜 | 데이터 타입, 날짜 형식, 값의 분포 |
| 거래처 | 거래처 마스터와 값 비교 |
| 품목코드 | 품목 마스터와 값 비교 |
| 발주번호 | 고유성 및 헤더·상세 관계 |
| 상태값 | 고객사 담당자 확인 |
| 소수점 배율 | 실제 거래 표본과 비교 |

### 자동으로 확정할 수 없는 부분

기존 연구에서 확인한 대표적인 두 가지입니다.

**① 상태값의 의미**

```text
A = 승인?
C = 완료?
C = 취소?
```

데이터만으로는 업무상 의미를 확정할 수 없습니다.

**② 숨겨진 소수점 배율**

```text
DB 저장값     10000
실제 수량     10개

DB 저장값     150000
실제 단가     1,500원
```

고객사마다 저장 배율이 다를 수 있습니다.

따라서 최초 설치 시 고객사 IT 담당자에게 실제 거래 표본을 보여주고 확인받습니다.

### 설치 진행 과정

```text
읽기 전용 DB 연결
        ↓
테이블 및 컬럼 메타데이터 수집
        ↓
데이터 관계 분석
        ↓
구매 이력 후보 생성
        ↓
후보별 신뢰도 산정
        ↓
고객사 담당자 확인
        ↓
SQL Recipe 생성
        ↓
발견에 사용하지 않은 품목으로 재검증
        ↓
Template 저장
```

확정한 SQL은 읽기 전용 권한에서 허용된 조회 범위로 제한합니다.

---

## 6. 기존 연구 실험 결과

| 회차 | 담당자 확인 | 기존 ERP 10종 | 신규 ERP 3종 만점 |
|---|---|---:|---:|
| 5차 | 없음 | 52.6% | 0/3 |
| 6차 | 1회 | 90.0% | 0/3 |
| 7차 | 1회 | 100% | 1/3 |
| 8차 | 1회 | 100% | 2/3 |

8차 실험에서 담당자 확인을 제외했을 때는 다음과 같습니다.

| 구분 | 결과 |
|---|---:|
| 기존 ERP 10종 | 55.9% |
| 신규 ERP 3종 | 18.0% |

이 결과를 고려하면 **자동 탐색 후 사람이 최종 확인하는 방식**이 적절합니다.

다만 다음 한계가 있습니다.

- 공개 자료를 기반으로 재구성한 축소 DB에서 실험했습니다.
- 실제 고객사 ERP에서 검증하지 않았습니다.
- 담당자 확인은 스크립트로 대체했습니다.
- 1C의 이진 상태값 처리 오류가 남아 있습니다.
- 값 기반 탐색 실험 코드는 현재 브랜치에 포함되어 있지 않습니다.

따라서 실제 고객사 연결 성공률을 100%라고 설명할 수는 없습니다.

---

# Part 2. 운영 단계 — 요구사항 기반 업무 처리

## 7. ERP Adapter가 제공해야 하는 기능

12월 16일 요구사항 명세서를 기준으로 정리하면 다음과 같습니다.

| 영역 | 기능 | 구분 | 근거 |
|---|---|---|---|
| 인증 | 사용자 정보 및 권한 조회 | READ | FR-COM-003 |
| 품목 | ERP 품목코드, 규격, 단위 조회 | READ | FR-PR |
| 구매요청 | 구매요청 등록 | WRITE | FR-PR-016 |
| 구매요청 | 상태·승인·반려·잔량 조회 | READ | FR-PR |
| 공급업체 | 거래처 및 거래 가능 상태 조회 | READ | FR-SUP |
| 거래 이력 | 과거 거래, 단가, 수량, 납기 조회 | READ | FR-SUP-006 |
| 계약 | 유효 계약 및 적용 가능 수량 조회 | READ | FR-SUP-006 |
| 견적 | 최초 유효 견적 등록 | WRITE | FR-ERP-003, 005 |
| 견적 | 최종 유효 견적 등록 | WRITE | FR-ERP-003, 005 |
| 선정 | 업체 선정 결과 및 근거 등록 | WRITE | FR-ERP-006 |
| 결과 | 실제 ERP 접수 결과 재조회 | VERIFY | FR-ERP-008~013 |
| 복구 | 중복 및 응답 유실 처리 | VERIFY | FR-COM-005~007 |

실제 발주 생성 기능은 제외합니다.

---

## 8. 공통 데이터 모델

기존 연구에서는 `PurchaseLine`이라는 공통 모델을 정의했습니다.

이를 전체 구매 업무로 확장합니다.

```text
ERP Common Model
│
├── ErpUser              사용자
├── Item                 품목
├── Supplier             공급업체
├── PurchaseRequest      구매요청
├── PurchaseRequestLine  구매요청 품목행
├── PurchaseLine         과거 구매 이력
├── Price                거래 단가
├── Contract             계약 정보
├── Quotation            견적
├── SupplierSelection    업체 선정 결과
└── ErpReceipt           ERP 접수 결과
```

### 기존 PurchaseLine 모델

| 필드 | 설명 |
|---|---|
| `order_id` | 발주번호 |
| `supplier_id` | 거래처 코드 |
| `item_code` | 품목코드 |
| `ordered_at` | 발주일 |
| `quantity_milli` | 수량 × 1,000 |
| `unit_price_minor` | 통화 최소 단위 기준 단가 |
| `currency` | 통화 |
| `promised_on` | 약속 납기 |
| `last_received_at` | 마지막 입고일 |

기존의 정수 기반 수량·금액 처리 방식은 유지하는 것을 권장합니다.

ERP별 데이터 차이를 처리할 때는 원본 식별자, 단위, 통화, 수량 배율, 해당 값의 제공 여부도 관리해야 합니다.

---

## 9. 공통 인터페이스

기존 Python 구현체를 확장하는 방식으로 표현하면 다음과 같습니다.

```python
class ErpQueryPort(Protocol):

    def get_user(self, context): ...

    def search_items(self, query): ...

    def search_suppliers(self, query): ...

    def purchase_history(self, item_code): ...

    def get_prices(self, query): ...

    def get_contracts(self, query): ...

    def get_purchase_request(self, request_id): ...
```

```python
class ErpCommandPort(Protocol):

    def create_purchase_request(self, command): ...

    def register_quotation(self, command): ...

    def register_selection(self, command): ...
```

```python
class ErpVerificationPort(Protocol):

    def find_purchase_request(self, reference): ...

    def get_processing_result(self, reference): ...

    def get_capabilities(self): ...
```

세 인터페이스를 분리하는 이유는 고객사마다 가능한 연동 범위가 다르기 때문입니다.

읽기 전용 DB만 제공하는 고객사에는 조회 기능만 활성화할 수 있습니다. 등록과 결과 검증이 필수인 업무는 해당 연동 규격을 확보하기 전까지 완료 처리할 수 없습니다.

---

## 10. 구매요청 등록 및 승인

```text
구매 요청자
    │
    ▼
Ven:Fit 구매요청 작성
    │
    ▼
ERP 품목코드 및 단위 확인
    │
    ▼
사용자 최종 확인
    │
    ▼
ERP Adapter
    │
    ├─ VDF   → 구매요청 등록
    └─ 도담  → 구매품의 등록
    │
    ▼
ERP 등록번호 및 품목행 확인
    │
    ▼
ERP 내부 승인 진행
    │
    ▼
승인 상태 재조회
```

### ERP별 승인 상태

| 공통 상태 | VDF | 도담푸드 |
|---|---|---|
| 작성 중 | 해당 없음 | draft |
| 등록·상신 | 10 | submitted |
| 승인 진행 | 20 | 별도 단계 미제공 |
| 승인 완료 | 30 | approved |
| 반려 | 매핑 확인 필요 | rejected |
| 종결 | 기준 확인 필요 | closed |

견적 반영을 시작하려면 다음 조건을 충족해야 합니다.

- VDF 구매팀 2차 승인 완료
- 도담푸드 구매팀 품의 승인 및 미종결
- 해당 업무에 대한 Ven:Fit 구매 담당자의 유효한 반영 승인

구매요청 등록 응답이 유실되면 요청 키 또는 외부 참조로 기존 등록 건을 조회합니다.

근거는 `FR-PR-016`, `FR-ERP-013`, `NFR-CR-011`입니다.

---

## 11. 계약 조회 및 구매 경로 분기

기존 구매 이력 조회 기능을 계약 조회까지 확장해야 합니다.

```text
구매요청 확인
      │
      ├───────────────┐
      ▼               ▼
기존 계약 조회     공급업체 추천
      │               │
      ▼               │
계약 적용 가능 여부    │
      │               │
      ├─ 전량 충족     │
      │    └─ 담당자 계약 선택
      │          └─ RFQ 생략 → 선정 승인
      │
      ├─ 계약 없음 / 담당자 거절
      │    └─ 추천 결과 활용 → RFQ 진행
      │
      ├─ 일부 충족
      │    └─ 해당 품목행 보류
      │
      └─ 조회 실패
           └─ 해당 품목행 보류
```

계약 상태를 다음과 같이 구분합니다.

```python
class ContractCoverage(Enum):
    FULL = "FULL"
    PARTIAL = "PARTIAL"
    NONE = "NONE"
    UNKNOWN = "UNKNOWN"
```

과거 거래 이력이 존재하더라도 유효 계약이 존재한다고 판단하면 안 됩니다.

또한 일부 수량만 충족하는 경우에는 자동 분할하지 않습니다.

근거는 `FR-SUP-006`입니다.

---

## 12. 견적 및 선정 결과 ERP 반영

이번 요구사항 명세서에서 가장 중요한 부분입니다.

### ERP 반영 유형

| 구분 | 최초 유효 견적 | 최종 유효 견적 | 업체 선정 결과 |
|---|---|---|---|
| 유형 | INITIAL | FINAL | SELECTION |
| 반영 시점 | 최초 견적 검증 후 | 협상 종료 후 | 업체 선정 확정 후 |
| 승인 | 별도 승인 | 별도 승인 | 별도 승인 |
| 선정 여부 | 무관 | 무관 | 확정 |
| 선정 근거 | 불필요 | 별도 관리 | 필수 |
| 발주 생성 | X | X | X |

### 예시

| 공급업체 | 최초 견적 | 최종 견적 | 선정 |
|---|---:|---:|---|
| A | 100,000원 | 95,000원 | |
| B | 110,000원 | 90,000원 | 선정 |
| C | 120,000원 | 120,000원 | |

```text
최초 유효 견적 승인
 ├─ A 최초 견적 저장
 ├─ B 최초 견적 저장
 └─ C 최초 견적 저장

최종 유효 견적 승인
 ├─ A 최종 견적 저장
 ├─ B 최종 견적 저장
 └─ C 기존 견적에 최종 승인 이력 연결

업체 선정 결과 승인
 └─ B 선정 결과 및 근거 저장
```

모두 승인 대상에 포함되었다고 가정하면 실제 ERP에는 견적 5건과 선정 결과 1건이 저장됩니다.

C업체의 최초·최종 견적이 동일하므로 중복 등록을 방지합니다.

### 반드시 지켜야 하는 규칙

- 최초 견적은 순위와 선정 사유 없이 반영
- 최초·최종 견적은 업체 선정 여부와 독립적으로 승인
- 동일한 견적은 실제 등록 한 건에 복수 승인 이력 연결
- 중간 협상 견적과 제외 사유는 Ven:Fit에 보존
- 품목행별 최종 업체는 한 곳만 선정
- 계약 경로에서는 견적 없이 계약을 선정 근거로 사용
- 지연 및 수정 견적은 담당자 재승인 후 변경분만 추가 반영
- 실제 발주서 생성 금지

근거는 `FR-ERP-003~006`, `FR-ERP-009`, `FR-ERP-013`입니다.

---

## 13. ERP 전송 결과 검증 및 장애 처리

```text
사용자 승인
    ↓
승인 대상·내용·버전·권한 대조
    ↓
전송 요청 키 저장
    ↓
ERP API 호출
    ↓
ERP 접수번호 확인
    ↓
실제 ERP 반영 결과 재조회
    ↓
승인 내용과 대조
    │
    ├─ 전체 일치 → 완료
    ├─ 일부 일치 → 일부 완료
    ├─ 결과 불명 → 확인 대기
    └─ 명시적 거절 → 거절
```

HTTP 200이나 ERP 접수번호만으로 완료 처리하지 않습니다.

### 장애 상황별 처리

| 상황 | 처리 방법 |
|---|---|
| 동일 요청 중복 제출 | 기존 처리 결과 반환 |
| ERP 응답 유실 | 기존 요청 키로 재조회 |
| 업체 일부만 등록 | 등록 완료 건 보존, 미확인 건만 조회 |
| ERP 접수번호만 존재 | 확인 대기 |
| 결과 조회 권한 상실 | 확인 대기 |
| 승인 후 내용 변경 | 재승인 |
| 승인 철회·만료 | 실행 보류 |
| ERP 명시적 거절 | 거절 사유 기록 |
| ERP 미수신 확정 | 재실행 조건 충족 시 재전송 |

**ERP에 쓰기 요청을 보낸 후 Timeout이 발생했다고 무조건 재시도하면 중복 등록이 발생할 수 있습니다.**

따라서 조회 요청과 쓰기 요청의 재시도 정책을 구분합니다.

근거는 `FR-ERP-009~013`, `NFR-CR-011~014`입니다.

---

# Part 3. 구현 설계

## 14. 고객사별 지원 기능 관리

ERP 종류별로 어떤 기능을 사용할 수 있는지 관리하는 `Capability` 설정을 둡니다.

```yaml
customer_id: VDF

capabilities:
  item_read: true
  supplier_read: true
  purchase_history_read: true
  purchase_request_write: true

  contract_read: false
  quotation_handoff: true

  initial_quotation_write: false
  final_quotation_write: false
  selection_write: false
  detailed_receipt_verification: false
```

위 예시는 현재 외부 연동 규격에서 입증된 기능만 활성화한 보수적인 설정입니다.

고객사별로 미지원 기능과 조회 실패도 구분해야 합니다.

| 상태 | 의미 |
|---|---|
| `SUPPORTED` | 연동 및 검증 완료 |
| `UNSUPPORTED` | 해당 기능 미제공 |
| `UNVERIFIED` | 지원 여부 미확인 |
| `UNAVAILABLE` | 일시적 장애 |
| `UNAUTHORIZED` | 권한 부족 |

---

## 15. 데이터베이스 설계

ERP Adapter 관련 데이터를 다음 네 영역으로 분리하는 것을 제안합니다.

### 연결 관리

| 테이블 | 역할 |
|---|---|
| `erp_connection` | 고객사별 연결 주소 및 인증정보 참조 |
| `erp_capability` | 지원 기능 |
| `erp_template` | 재사용 가능한 ERP별 템플릿 |
| `erp_mapping` | 고객사별 필드 및 상태 매핑 |
| `erp_validation_log` | 연결 및 매핑 검증 기록 |

### 데이터 연결

| 테이블 | 역할 |
|---|---|
| `erp_reference_mapping` | Ven:Fit ID와 원본 ERP ID 연결 |
| `erp_sync_checkpoint` | 동기화 기준 시점 및 진행 상태 |

### 승인 및 실행 관리

| 테이블 | 역할 |
|---|---|
| `erp_approval_snapshot` | 승인 당시 대상·버전·내용 |
| `erp_transfer` | 전체 전송 요청 |
| `erp_transfer_item` | 업체 및 품목행별 처리 상태 |

### 결과 관리

| 테이블 | 역할 |
|---|---|
| `erp_receipt` | ERP 실제 접수 결과 |
| `erp_transfer_history` | 전송, 검증, 재조회, 정정 이력 |

이 구성은 논리적 설계안이며 최종 물리 테이블은 기존 Ven:Fit ERD와 중복되는 영역을 통합하면 됩니다.

---

## 16. 권장 프로젝트 구조

기존 연구의 Python 구현체를 확장한다는 가정입니다. D1(아래 결정 기록)에 따라 운영 조회·등록·검증은 VenFit_Backend의 Java 모듈로 옮기고, 이 구조는 설치 단계 탐색 도구(`discovery/`, `mapping/`, `templates/`)에만 남깁니다.

```text
erp_adapter/
│
├── core/
│   ├── models.py
│   ├── interfaces.py
│   ├── exceptions.py
│   └── capabilities.py
│
├── discovery/
│   ├── openapi_discovery.py
│   ├── odata_discovery.py
│   ├── schema_discovery.py
│   ├── value_profiler.py
│   └── mapping_inference.py
│
├── connectors/
│   ├── rest_connector.py
│   ├── odata_connector.py
│   ├── database_connector.py
│   └── csv_connector.py
│
├── mapping/
│   ├── mapper.py
│   ├── normalizer.py
│   ├── validator.py
│   └── recipe.py
│
├── templates/
│   ├── vdf.yaml
│   └── dodam.yaml
│
├── services/
│   ├── purchase_history.py
│   ├── purchase_request.py
│   ├── contract.py
│   ├── quotation.py
│   ├── selection.py
│   └── verification.py
│
└── tests/
    ├── test_discovery.py
    ├── test_mapping.py
    ├── test_vdf.py
    ├── test_dodam.py
    └── test_idempotency.py
```

실제 구현은 기존 단일 파일에서 시작해 기능이 늘어날 때 모듈을 분리하는 것이 좋습니다.

구매 담당자의 승인 판단과 업무 정책은 Ven:Fit 업무 서비스에서 관리하고, Adapter는 전달받은 실행 조건에 따라 ERP와 통신합니다.

---

## 17. ERP Adapter와 다른 구성요소의 책임

| 기능 | 담당 구성요소 |
|---|---|
| ERP 연결 탐색 | ERP Adapter |
| 데이터 매핑·표준화 | ERP Adapter |
| 구매 이력 조회 | ERP Adapter |
| 계약 원본 조회 | ERP Adapter |
| 계약 적용 여부 판단 | 구매 업무 서비스 |
| 공급업체 추천 | 추천 에이전트 |
| 견적서 PDF 분석 | 견적 분석 서비스 |
| 견적 비교 및 협상 | 견적 업무 서비스 |
| 사용자 승인 관리 | 승인 서비스 |
| ERP 등록 실행 | ERP Adapter |
| ERP 실제 등록 결과 조회 | ERP Adapter |
| 승인본과 결과 대조 및 완료 판정 | ERP 연동 업무 서비스 |
| 메일 송수신 | Mail Adapter |
| 실제 발주 | 고객사 ERP |

ERP가 메일 기능을 제공하더라도 Mail Adapter의 구현체로 연결하여 ERP 업무 처리와 메일 처리를 분리합니다.

---

## 18. 현재 구현 수준과 추가 개발 범위

| 기능 | 현재 상태 | 추가 작업 |
|---|---|---|
| OpenAPI 탐색 | 구현 | 대상 API 확대 |
| OData 탐색 | 구현 | 실제 ERP 검증 |
| 구매 이력 공통 모델 | 구현 | 추가 업무 모델 확장 |
| VDF·도담 구매 이력 매핑 | 구현 | 통합 검증 확대 |
| 수량·단가 정규화 | 구현 | 단위 및 통화 정책 확정 |
| DB 값 기반 추론 | 연구·실험 | 실험 코드 확보 및 통합 |
| SQL Recipe | 연구·실험 | 저장 및 재검증 구현 |
| CSV Adapter | 방법론 | 구현 필요 |
| 최초 설치 확인 화면 | 실험 | 실제 UI 구현 |
| ERP 템플릿 관리 | 일부 사전 정의 | 저장·버전 관리 |
| 품목 및 거래처 조회 Adapter | 가상 ERP API 존재 | 공통 인터페이스 구현 |
| 구매요청 등록 Adapter | 가상 ERP API 존재 | 공통 등록·복구 구현 |
| 유효 계약 조회 | 연동 규격 미확인 | 가상 ERP 및 Adapter 확장 |
| 최초·최종 견적 구분 | 규격 보완 필요 | 가상 ERP 및 Adapter 확장 |
| 선정 결과 별도 저장 | 규격 보완 필요 | 가상 ERP 및 Adapter 확장 |
| 업체별 실제 결과 검증 | 추가 확인 필요 | 검증 규격 구현 |
| 승인·중복·장애 처리 | 추가 설계 필요 | 업무 서비스 연계 |

---

## 19. 개발 로드맵

명세서에 우선순위가 모두 미정으로 되어 있어 구현 의존성을 기준으로 제안합니다.

| 단계 | 개발 항목 | 완료 기준 |
|---|---|---|
| 1 | 기존 연구 코드 정리 | VDF·도담 구매 이력 공통 조회 |
| 2 | 공통 모델 및 연결 설정 | 고객사 설정으로 ERP 전환 |
| 3 | 읽기 기능 확장 | 품목·거래처·구매요청·거래 이력 조회 |
| 4 | 구매요청 등록 | 중복 없는 ERP 등록 및 결과 복구 |
| 5 | 계약 연동 | 전량·일부·없음·조회 실패 구분 |
| 6 | 견적·선정 규격 확장 | 최초·최종·선정 결과 구분 저장 |
| 7 | 외부 결과 검증 | 부분 실패·응답 유실·재승인 검증 |
| 8 | 설치 자동화 | 신규 ERP 탐색·담당자 확인·템플릿 저장 |
| 9 | 통합 검증 | VDF·도담 시나리오 및 DN30 시연 |

설치 자동화 연구는 운영 기능 개발과 병행할 수 있습니다.

---

## 20. 최종 검수 시나리오

명세서 `FR-OPS-002`에 정의된 DN30 버터플라이 밸브 2개 구매를 기준으로 합니다.

```text
01. 고객사 ERP 연결
02. DN30 밸브 ERP 품목코드 확인
03. 구매요청 2개 등록
04. ERP 내부 승인 상태 확인
05. 기존 거래 이력 및 계약 조회
06. 공급업체 추천
07. 담당자 승인 후 견적요청 메일 발송
08. 공급업체 모의 회신 수신
09. 견적 추출 및 비교
10. 견적 승인 및 ERP 전달
11. ERP 실제 견적번호(QT) 확인
```

추가로 다음 예외 시나리오를 별도 검수합니다.

- 최초·최종 견적 개별 승인
- 동일 견적 중복 저장 방지
- 계약 기반 무견적 선정
- 업체 선정 결과 ERP 반영
- 일부 업체만 접수된 상황
- ERP 응답 유실
- 사용자 승인 철회
- 고객사 간 데이터 접근 차단
- ERP 권한 부족
- 실제 발주서 미생성

---

# 최종 결론

Ven:Fit ERP Adapter의 핵심은 세 가지입니다.

| 핵심 | 설명 |
|---|---|
| **연결 자동화** | 처음 보는 ERP의 연결 후보를 탐색하고 담당자의 확인을 거쳐 템플릿으로 재사용 |
| **데이터 표준화** | 고객사마다 다른 데이터 구조를 공통 구매 업무 모델로 변환 |
| **실행 신뢰성** | 승인받은 내용을 정확히 전달하고 실제 ERP 반영 결과까지 검증 |

프로젝트에서 기술적 차별점으로 강조할 부분은 **기존 ERP별 연결 템플릿을 재사용하면서 신규 ERP에서는 데이터 관계 분석으로 매핑 후보를 자동으로 찾아 설치 부담을 줄이는 것**입니다.

그리고 12월 16일 요구사항 명세서까지 충족하려면 이 연구를 기반으로 구매요청 등록, 계약 조회, 견적·선정 결과 반영 및 장애 복구까지 확장해야 합니다.

## 결정 기록

설계를 진행하며 정한 내용입니다. 앞 절과 다르면 이 표가 우선합니다.

| ID | 날짜 | 결정 | 이유 |
| --- | --- | --- | --- |
| D1 | 2026-12-16 | 운영 조회·등록·검증은 VenFit_Backend(Spring Boot)의 Java 모듈로 만든다. 설치 단계 탐색(OpenAPI·OData·DB 값 추론)은 Python 도구로 두고, 백엔드는 그 결과인 매핑 템플릿만 읽는다 | 수행계획서 v1.6 기술 구성표: ERP 어댑터는 백엔드 API에 있고, AI 에이전트는 ERP를 직접 부르지 않고 백엔드 도구 API를 거친다 |
| D2 | 2026-12-16 | 첫 설계 범위는 FR-OPS-002 시연 경로 한 줄이다: 품목 조회 → PR 등록·승인 상태 → 이력·계약 → 최초·최종 견적·선정 반영 → 결과 검증. 단계마다 얇게 끝까지 | 시연으로 전 구간을 검증할 수 있는 최소 범위 |
| D3 | 2026-12-16 | 가상 ERP(VDF·도담) 외부 API에 계약 조회, 견적 저장(최초·최종), 선정 결과 저장, 접수 결과 조회 경로를 새로 둔다. `venfit-integration.md` 규칙대로 계약 변경 Issue로 팀과 맞춘다 | 지금 외부 API에는 추천 견적 전송(`quote-handoffs`, `quote-inbox`) 하나뿐이라 FR-ERP-003·005·006, FR-SUP-006을 시연할 수 없다 |
| D4 | 2026-12-16 | 백엔드 어댑터는 조회를 템플릿(YAML: 경로·필드 대응·상태표)으로 공통 엔진이 처리하고, PR 등록·견적·선정 쓰기는 회사별 클래스(`VdfWriter`, `DodamWriter`)를 같은 포트 뒤에 둔다 | 조회는 Python `Route`로 템플릿화가 검증됐고 탐색 도구 결과를 그대로 쓴다(D1). 쓰기는 본문 모양·멱등 키·재조회 방식이 ERP마다 달라 코드가 더 분명하다 |
| D5 | 2026-12-16 | ERP 반영 상태(승인 스냅샷, 멱등 키, 접수번호, 재조회 이력)는 새 표 `erp_transfer`(업체·품목행별 줄)에 둔다. DB 통합 명세 v4.4 `award`의 `erp_send_status`·`erp_po_no`·`erp_sent_at`은 뺀다 | 12/16 명세는 발주를 만들지 않고 선정 결과만 기록한다. 최초·최종 견적·선정 세 유형과 FR-ERP-013의 "복수 승인 → 등록 한 건" 연결을 한 표로 담는다. DB 명세 변경은 팀 합의가 필요하다 |
| D6 | 2026-12-16 | 첫 시연 경로에는 계약 조회 API와 FULL·PARTIAL·NONE·UNKNOWN 판단까지만 넣고, DN30 시연은 "계약 없음 → RFQ"로 간다. 계약 선택·무견적 선정은 다음 차수 | D2의 얇은 한 줄 원칙. 계약 경로는 가상 ERP에 계약 데이터와 화면까지 필요하다 |
| D7 | 2026-12-16 | 가상 ERP의 기존 추천 견적 전송(VDF `quote-handoffs`, 도담 `quote-inbox`)은 그대로 두고 이전 방식으로 표시한다. 어댑터는 새 경로만 쓴다 | `venfit_mockup/server/vdf.ts`와 mock ERP 테스트(`test_vdf`, `test_vdf_rfq`, `test_dodam`)가 기존 경로를 쓴다 |
| D8 | 2026-12-16 | 같은 견적의 중복 판단은 Ven:Fit이 한다. 견적 버전 ID를 ERP 멱등 키(VDF `external_id`, 도담 `interface_key`)로 보내고, ERP는 같은 키면 새로 만들지 않고 기존 번호에 승인 이력(`kind`)만 덧붙여 돌려준다 | FR-ERP-013: 같은 견적의 최초·최종 승인은 실제 등록 한 건을 함께 가리킨다. 기존 PR 등록의 `409` + 처음 번호 규칙과 같은 방식이라 ERP마다 비교 기준이 갈리지 않는다 |
| D9 | 2026-12-16 | 가상 ERP의 계약은 물량계약 표로 새로 둔다: 계약번호, 거래처, 품목, 기간, 단가, 계약 수량, 잔량, 상태 | FR-SUP-006은 요청 전량을 충족하는 계약을 찾아야 한다. 기존 `prices`에는 계약 수량·잔량이 없어 PARTIAL을 판단할 수 없다. Odoo Blanket Order, SAP 수량 계약과 같은 모양 |

### 가상 ERP 외부 API 추가안 (D3·D7~D9 초안)

경로 이름과 필드는 초안입니다. 확정 전 `venfit-integration.md` 규칙대로 계약 변경 Issue로 맞춥니다.

| 용도 | VDF (Odoo형) | 도담 (국산 ERP형) |
| --- | --- | --- |
| 계약 조회 | `GET /purchase/agreements?item=&supplier=&on=` | `GET /purchase/sites/IC/contracts?item=&vendor=&on=` |
| 견적 저장 (최초·최종) | `POST /purchase/supplier-quotations` `{request_key, kind, approval_key, quotations[]}`, 견적마다 `external_id` | `POST /purchase/sites/IC/quotations` (같은 필드, 견적마다 `interface_key`) |
| 선정 결과 저장 | `POST /purchase/supplier-selections` `{request_key, approval_key, lines[{request_line, supplier, quotation_no, selected_qty, reason}]}` | `POST /purchase/sites/IC/vendor-selections` |
| 접수 결과 조회 | 위 두 경로의 `GET ?request_key=` → 줄마다 `receipt_no`, `kind`, `approvals[]` | 같음 |

- 품목행마다 선정 업체는 한 곳이다. 이미 선정된 줄에 다른 업체를 보내면 `409`.
- 견적·선정을 저장해도 발주는 만들지 않는다.

## 근거 자료

- 요구사항 명세서 2026-12-16판(중앙 요구사항 시트 내보내기, 저장소 밖): 7~15쪽 기능 요구사항, 16~20쪽 비기능 요구사항. 이후 시트 변경분은 반영하지 않았습니다.
- [ERP 어댑터 README](README.md): 구매 이력 표준화와 5~8차 시험 결과
- [ERP 어댑터 연결 방법론](../erp-adapter-methodology.md): 연결 방식 결정과 설치 흐름
- [`mock_companies/erp_adapter.py`](../../mock_companies/erp_adapter.py): 현재 구현
- [`mock_companies/docs/venfit-integration.md`](../../mock_companies/docs/venfit-integration.md): VDF·도담 외부 API 대응표

현재 내용은 기존 조사 결과와 요구사항을 합친 설계안이며, 추가 개발 항목은 아직 구현된 것으로 보지 않았습니다.
