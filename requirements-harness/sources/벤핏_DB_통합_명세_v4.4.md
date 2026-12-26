# 벤핏 DB 통합 명세서 v4.4 — 팀 공유용 목표 명세

기준일: 2026-12-08 | 상태: DB 담당자 검토·변경안 확정 / **실제 DDL 반영 및 팀 인터페이스 대조 전**.

> 팀원 안내: §4는 신규 구현의 목표 컬럼명이다. 현재 배포된 DB가 v4.3 계열이라면 실제 DB에는 이전 명칭이 남아 있다. 기존 구현과 충돌하는 부분은 DB 담당자에게 공유하고 마이그레이션 적용 시점을 맞춘다. 이 문서는 실제 DB 변경 완료를 의미하지 않는다.

## 1. 범위 및 읽는 방법

- 기준 자료: 첨부 v4.3 공유초안, 직전 `central_final.sql`, 2026-12-08 「벤핏 중앙 DB 최종 수정 전 사전 조사」 및 이후 확정된 변경 사항.
- 중앙 14개 테이블의 목표 물리 구조를 제시한다. 고객사 거래 7개는 v4.3의 미구현 설계 참고로 유지하며 새로 확정하지 않는다. stage/recovery/evidence_archive 등은 서비스 명세 범위 밖이다.
- 기존 vendor 48개 컬럼과 PK, 값, 기존 업체 ID 유지. 한글 물리 컬럼명 유지. 서비스 대상은 `사업자번호_전체` 10자리 및 `국세청상태='계속'` 조건. 동일 사업자번호의 행을 임의 병합하지 않는다.
- 자료형·NULL·기본값·키는 기존 실제 DDL에 확정된 변경을 반영한 목표값이다. 실제 최신 DB를 직접 실행하거나 마이그레이션한 문서가 아니다. C 크롤링 원문 후속 작업은 조사 시점에 진행 중이었으며 완료 여부는 미확인이다.
- 기존 A/B 수집 등급과 데이터 수집 분담 A/B/C는 별개이다. 평가 영역은 별도 산출물로 관리한다.

## 2. v4.3 대비 확정 변경 사항

| 대상 | 기존 | v4.4 목표 |
|---|---|---|
| data_source, raw_doc, evidence, search_log | source_code | data_source_id (TEXT 값 유지) |
| data_source | source_type | data_source_type |
| data_source | dataset_number | external_dataset_id |
| data_source | commercial_use | commercial_use_permission |
| vendor_meta, meta_evidence | observation_id | vendor_meta_id (UUID 값 유지) |
| vendor_meta | supersedes_observation_id | supersedes_vendor_meta_id |
| item, vendor_meta | expires_at | next_refresh_at |
| item, vendor_meta, evidence | identity_status | vendor_match_status |
| evidence | identity_basis | vendor_match_basis |
| meta_def.acceptance_rule | identity_status JSON 키 | vendor_match_status |
| item, vendor_meta | origin_system | 삭제 및 기존 동치 CHECK 제거 |
| item, vendor_meta | collected_for_request_id | 삭제 (search_log에는 유지) |
| meta_def | evaluation_items | 삭제 (기존 평가 영역 매핑 CSV 보존) |
| search_log | target | **기존 TEXT 유지** (삭제 결정 철회) |
| search_log | — | unresolved_targets JSONB, NULL 허용, 기본값 SQL NULL |
| term_spec.role | 기본값 없음 | DEFAULT 'general'; 기존 port_a/port_b 값 보존 |
| meta_def 배열 4개 | 일부 CHECK | 아래 정책으로 강화 |

### 2.1. 배열 정책

| 배열 | SQL NULL | 빈 배열 | 허용 원소 |
|---|---|---|---|
| subject_types | 불허 | 불허 | vendor, corporation, site, item, registered_business |
| accepted_source_types | 허용 | 허용 | SRC-01~09 |
| storage_target | 불허 | 불허 | vendor, item, vendor_meta |
| collection_methods | 불허 | 허용 | file, api, crawl, search, extract, transaction |

모든 비NULL 배열은 NULL 원소 및 중복 원소를 금지한다. accepted_source_types의 기존 NULL 54행은 그대로 유지한다. 빈 배열은 인정 출처 없음, collection_methods 빈 배열은 수집 방법 없음(실행 금지)이다. 임의 기본값을 추가하지 않는다. §4의 `central.valid_text_array`는 제약 구현 예시이며 실제 구현 및 테스트 시 동등한 방식으로 대체할 수 있다.

```sql
CREATE FUNCTION central.valid_text_array(a text[])
RETURNS boolean
LANGUAGE sql IMMUTABLE STRICT
AS $$
    SELECT COALESCE(array_ndims(a), 1) = 1
       AND cardinality(a) = (SELECT count(DISTINCT x) FROM unnest(a) AS u(x));
$$;
```

단일 목록 배열을 전제로 한 구현 예시이며 CHECK 내부 직접 서브쿼리 대신 함수를 사용한다. 실제 PostgreSQL에서 검증 후 배포한다.

### 2.2. 유지·보류 사항

- 유지: item 관측 중심 구조, vendor_meta.item_id 및 적용 대상 구조, reference_date, valid_from/until, period_start/end, applicable_request_id, collection_origin, access_scope, evidence의 reference_date/usage_permission/verification_status, acceptance_rule, license_text, term 계열 구조, attribute_path 및 relation_type.
- 후속: 대표 품목 통합, 추출 상태 분리, dedup_key 규칙 통일 및 동시 적재, JSONB 세부 계약 고도화(일반 컬럼 근거 경로 포함), 용어집 정비, 검색 성능 최적화, 중앙-고객사 동기화 구현. 이번 변경에서 데이터 재평가·재수집은 수행하지 않는다.
- 별도 산출물: `메타데이터_평가영역_매핑.csv`(최신 52개 정의, 63개 연결). BASE-01~03 및 EV-01~10 평가 영역 정의는 기존 v4.2 §9.1 또는 별도 평가 영역 안내를 참고한다. 역사 product_model/product_spec v1 매핑은 v2와 동일하다는 조사 결과를 보존한다.

## 3. 전체 구조 및 ERD

| 테이블 | 역할 | 컬럼 수 |
|---|---|---:|
| `vendor` | 기존 업체 원장 한 행 | 48 |
| `item` | 공급 품목에 관한 개별 관측 | 26 |
| `meta_def` | 메타데이터 정의의 한 버전 | 17 |
| `vendor_meta` | 특정 업체·대상·시점·출처의 개별 관측값 | 24 |
| `data_source` | 데이터 출처 및 이용 정책 | 16 |
| `raw_doc` | 원문의 특정 버전 | 15 |
| `evidence` | 업체에 귀속된 원천 근거 | 16 |
| `item_evidence` | 품목/속성과 근거의 연결 | 4 |
| `meta_evidence` | 관측/속성과 근거의 연결 | 4 |
| `search_log` | 개별 수집·탐색 시도 | 23 |
| `term` | 표준 개념 | 10 |
| `term_alias` | 개념의 표기 변형 | 8 |
| `term_relation` | 개념 간 의미 관계 | 6 |
| `term_spec` | 품목/분류와 규격축의 연결 | 7 |

목표: 총 14개 테이블, 224개 컬럼. PK 14개, FK 25개, UNIQUE 제약 3개, 기존 별도 인덱스 9개 유지. CHECK 개수 및 실제 이름은 마이그레이션 후 대조한다.

다음 ERD는 v4.4 목표 FK를 나타낸다. FK가 nullable이면 부모 쪽 0 또는 1, 자식은 0 이상이다. 자기 참조도 표시한다. 복합 FK는 하나의 관계로 표현하고 상세 키는 각 테이블 DDL 항목을 참조한다.

```mermaid
erDiagram
    item o|--o{ item : "supersedes_item_id"
    term o|--o{ item : "term_id"
    vendor ||--o{ item : "vendor_id"
    item o|--o{ vendor_meta : "item_id, vendor_id"
    meta_def ||--o{ vendor_meta : "meta_code, meta_version"
    vendor_meta o|--o{ vendor_meta : "supersedes_vendor_meta_id"
    vendor ||--o{ vendor_meta : "vendor_id"
    data_source ||--o{ raw_doc : "data_source_id"
    raw_doc o|--o{ evidence : "raw_doc_id, data_source_id"
    data_source ||--o{ evidence : "data_source_id"
    vendor ||--o{ evidence : "vendor_id"
    evidence ||--o{ item_evidence : "evidence_id"
    item ||--o{ item_evidence : "item_id"
    evidence ||--o{ meta_evidence : "evidence_id"
    vendor_meta ||--o{ meta_evidence : "vendor_meta_id"
    item o|--o{ search_log : "item_id, vendor_id"
    raw_doc o|--o{ search_log : "raw_doc_id"
    data_source o|--o{ search_log : "data_source_id"
    vendor ||--o{ search_log : "vendor_id"
    term o|--o{ term : "merged_into_term_id"
    term ||--o{ term_alias : "term_id"
    term ||--o{ term_relation : "from_term_id"
    term ||--o{ term_relation : "to_term_id"
    term ||--o{ term_spec : "axis_id"
    term ||--o{ term_spec : "term_id"
```

## 4. 테이블별 목표 물리 명세 (v4.4)

`—`는 명시적 DEFAULT 없음. FK·PK·UNIQUE·CHECK 및 별도 인덱스는 기존 DDL에 확정 변경을 반영한 목표 형태로 수록한다. 아래 SQL은 최종 상태 설명용이며 기존 DB에 그대로 실행하는 마이그레이션 스크립트가 아니다. 실제 제약 이름은 구현 시 맞춘다. 컬럼 의미는 v4.2-draft 기반이며 원장 컬럼의 일부 의미는 이름을 바탕으로 설명한 것이므로 원천 정의 확인이 필요하다.

### 4.1. `vendor`

기존 업체 원장 한 행.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `vendor_id` | `text` | 불허 | — | 기존 원장 행의 불변 식별자 |
| `"상호_원본"` | `text` | 허용 | — | 원본 상호 |
| `"상호_정규화"` | `text` | 허용 | — | 정규화 상호 |
| `"법인여부"` | `text` | 허용 | — | 원천 법인 구분 표시 |
| `"시도"` | `text` | 허용 | — | 시·도 |
| `"시군구"` | `text` | 허용 | — | 시·군·구 |
| `"도로명"` | `text` | 허용 | — | 도로명 |
| `"건물번호"` | `text` | 허용 | — | 건물번호 원문 |
| `"법정동"` | `text` | 허용 | — | 법정동 |
| `"산업단지명"` | `text` | 허용 | — | 산업단지 이름 |
| `"대표업종코드"` | `text` | 허용 | — | 대표 업종코드 |
| `"업종코드목록"` | `text` | 허용 | — | 복수 업종코드 원천 직렬화 문자열 |
| `"업종명"` | `text` | 허용 | — | 원천 업종명 |
| `"KSIC_중분류"` | `text` | 허용 | — | KSIC 중분류 |
| `"주생산품_원본"` | `text` | 허용 | — | 주생산품 원문 |
| `"주생산품_목록"` | `text` | 허용 | — | 주생산품 목록 원천 직렬화 문자열 |
| `"종업원수_공장등록"` | `integer` | 허용 | — | 공장등록 자료의 종업원 수 |
| `"최초공장등록일"` | `text` | 허용 | — | 최초 공장등록일 원문 |
| `"홈페이지"` | `text` | 허용 | — | 원장 홈페이지 |
| `"사업자번호_법인"` | `text` | 허용 | — | 법인 관련 사업자번호 원천 필드 |
| `"번호있음"` | `text` | 허용 | — | 번호 보유 표시 |
| `"번호종류"` | `text` | 허용 | — | 번호 유형 |
| `"번호출처"` | `text` | 허용 | — | 번호 출처 |
| `"주의표시"` | `text` | 허용 | — | 주의 표시 |
| `"국세청상태"` | `text` | 허용 | — | 국세청 사업자 상태 |
| `"국세청확인일"` | `date` | 허용 | — | 국세청 확인일 |
| `"상시근로자수_근로복지공단"` | `integer` | 허용 | — | 근로복지공단 자료 상시근로자 수 |
| `"성립일_근로복지공단"` | `text` | 허용 | — | 근로복지공단 성립일 원문 |
| `"가입자수_국민연금"` | `integer` | 허용 | — | 국민연금 가입자 수 |
| `"국민연금기준월"` | `text` | 허용 | — | 국민연금 기준월 |
| `"카카오확인"` | `text` | 허용 | — | 카카오 확인 표시 |
| `"확인수준"` | `text` | 허용 | — | 원천 확인 수준 |
| `"충돌여부"` | `text` | 허용 | — | 충돌 여부 |
| `"확인필요후보"` | `text` | 허용 | — | 추가 확인 필요 후보 표시 |
| `"기존거래처여부"` | `text` | 허용 | — | 기존 거래처 표시(원장 원천 필드) |
| `"표본층"` | `text` | 허용 | — | 표본층 표시 |
| `"기준일_공장등록"` | `text` | 허용 | — | 공장등록 자료 기준일 원문 |
| `"기준일_근로복지공단"` | `date` | 허용 | — | 근로복지공단 자료 기준일 |
| `"기준일_국민연금"` | `text` | 허용 | — | 국민연금 자료 기준일 원문 |
| `"목록출처"` | `text` | 허용 | — | 목록 출처 |
| `"업종출처"` | `text` | 허용 | — | 업종 출처 |
| `"생산품출처"` | `text` | 허용 | — | 생산품 출처 |
| `"사업자번호_전체"` | `text` | 허용 | — | 전체 사업자번호 원천 필드 |
| `"충돌후보번호"` | `text` | 허용 | — | 충돌 후보 번호 |
| `"충돌정리방법"` | `text` | 허용 | — | 충돌 정리 방법 |
| `"대표자해시"` | `text` | 허용 | — | 대표자 해시(익명화 보장 아님) |
| `"카카오장소ID"` | `text` | 허용 | — | 카카오 장소 ID |
| `"금융위조회"` | `text` | 허용 | — | 금융위 조회 표시 |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.vendor ADD CONSTRAINT vendor_pkey PRIMARY KEY (vendor_id);


```

### 4.2. `item`

공급 품목에 관한 개별 관측.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `item_id` | `uuid` | 불허 | `gen_random_uuid()` | 품목 관측 ID |
| `vendor_id` | `text` | 불허 | — | 기존 공급 주체 ID |
| `factory_number` | `text` | 허용 | — | 확인된 공장관리번호 |
| `site_ref` | `text` | 허용 | — | 공장번호 이외의 검증된 사업장 식별자 |
| `raw_name` | `text` | 불허 | — | 원문 품목명 |
| `term_id` | `text` | 허용 | — | 표준 품목/분류 |
| `normalization_status` | `text` | 불허 | `'unmapped'::text` | confirmed/ambiguous/unmapped |
| `supply_kind` | `text` | 불허 | `'미확인'::text` | 제조/유통/주문제작/외주공급/미확인 |
| `specificity` | `text` | 불허 | — | 구체/포괄/공정 |
| `specs` | `jsonb` | 불허 | `'{"attributes": [], "schema_version": 1}'::jsonb` | 규격 속성 구조 |
| `is_main_product` | `boolean` | 허용 | — | 명부 주생산품 여부 |
| `part_number` | `text` | 허용 | — | 공급사 품번 |
| `oem_company` | `text` | 허용 | — | OEM 원제조사 |
| `oem_number` | `text` | 허용 | — | OEM 품번 |
| `reference_date` | `date` | 허용 | — | 자료 기준일 |
| `collected_at` | `timestamp with time zone` | 불허 | — | 최초 수집 시각(승인된 과거 자료 대체값은 별도 표시) |
| `next_refresh_at` | `timestamp with time zone` | 허용 | — | 재확인 예정 시각 |
| `status` | `text` | 불허 | `'candidate'::text` | 관측 상태 |
| `vendor_match_status` | `text` | 불허 | `'uncertain'::text` | 귀속 확인 상태 |
| `verification_status` | `text` | 불허 | `'unreviewed'::text` | 검증 상태 |
| `collection_origin` | `text` | 불허 | — | 수집 계기 |
| `access_scope` | `text` | 불허 | — | 접근 및 배포 범위 |
| `applicable_request_id` | `text` | 허용 | — | 해당 요청에만 적용되는 PR |
| `applicability` | `jsonb` | 불허 | `'{}'::jsonb` | 사업장·조건·공급 범위 |
| `supersedes_item_id` | `uuid` | 허용 | — | 대체하는 이전 품목 관측 |
| `dedup_key` | `text` | 불허 | — | 동일 원천 관측 중복 제거 키 |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.item ADD CONSTRAINT item_item_id_vendor_id_key UNIQUE (item_id, vendor_id);
ALTER TABLE central.item ADD CONSTRAINT item_pkey PRIMARY KEY (item_id);
ALTER TABLE central.item ADD CONSTRAINT item_supersedes_item_id_fkey FOREIGN KEY (supersedes_item_id) REFERENCES central.item(item_id);
ALTER TABLE central.item ADD CONSTRAINT item_term_id_fkey FOREIGN KEY (term_id) REFERENCES central.term(term_id);
ALTER TABLE central.item ADD CONSTRAINT item_vendor_id_fkey FOREIGN KEY (vendor_id) REFERENCES central.vendor(vendor_id);
ALTER TABLE central.item ADD CONSTRAINT item_access_scope_check CHECK ((access_scope = ANY (ARRAY['COMMON'::text, 'CUSTOMER_ONLY'::text])));
ALTER TABLE central.item ADD CONSTRAINT item_check CHECK (((normalization_status = 'confirmed'::text) = (term_id IS NOT NULL)));
ALTER TABLE central.item ADD CONSTRAINT item_check2 CHECK (((jsonb_typeof(applicability) = 'object'::text) AND (specs ? 'attributes'::text) AND (jsonb_typeof((specs -> 'attributes'::text)) = 'array'::text)));
ALTER TABLE central.item ADD CONSTRAINT item_check3 CHECK (((status <> 'accepted'::text) OR ((vendor_match_status = 'confirmed'::text) AND (verification_status <> ALL (ARRAY['rejected'::text, 'unreviewed'::text])))));
ALTER TABLE central.item ADD CONSTRAINT item_collection_origin_check CHECK ((collection_origin = ANY (ARRAY['BASE'::text, 'CUSTOMER'::text, 'REQUEST'::text, 'TRANSACTION'::text])));
ALTER TABLE central.item ADD CONSTRAINT item_vendor_match_status_check CHECK ((vendor_match_status = ANY (ARRAY['confirmed'::text, 'uncertain'::text, 'mismatch'::text])));
ALTER TABLE central.item ADD CONSTRAINT item_normalization_status_check CHECK ((normalization_status = ANY (ARRAY['confirmed'::text, 'unmapped'::text, 'ambiguous'::text])));
ALTER TABLE central.item ADD CONSTRAINT item_specificity_check CHECK ((specificity = ANY (ARRAY['구체'::text, '포괄'::text, '공정'::text])));
ALTER TABLE central.item ADD CONSTRAINT item_specs_check CHECK ((jsonb_typeof(specs) = 'object'::text));
ALTER TABLE central.item ADD CONSTRAINT item_status_check CHECK ((status = ANY (ARRAY['candidate'::text, 'accepted'::text, 'superseded'::text, 'withdrawn'::text])));
ALTER TABLE central.item ADD CONSTRAINT item_supply_kind_check CHECK ((supply_kind = ANY (ARRAY['제조'::text, '유통'::text, '주문제작'::text, '외주공급'::text, '미확인'::text])));
ALTER TABLE central.item ADD CONSTRAINT item_verification_status_check CHECK ((verification_status = ANY (ARRAY['unreviewed'::text, 'source_checked'::text, 'cross_checked'::text, 'conflict'::text, 'rejected'::text])));
CREATE INDEX item_lookup ON central.item USING btree (vendor_id, status);
```

### 4.3. `meta_def`

메타데이터 정의의 한 버전.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `meta_code` | `text` | 불허 | — | 불변 영문 정의 코드 |
| `version` | `integer` | 불허 | — | 정의 버전(1 이상) |
| `name` | `text` | 불허 | — | 표시명 |
| `description` | `text` | 불허 | — | 의미와 대상 정의 |
| `subject_types` | `text[]` | 불허 | — | 허용 대상 유형 목록 |
| `value_type` | `text` | 불허 | — | number/string/boolean/date/object/array |
| `unit` | `text` | 허용 | — | 표준 단위 |
| `value_schema` | `jsonb` | 허용 | — | 값 구조와 추가 검증 조건 |
| `accepted_source_types` | `text[]` | 허용 | — | 인정 가능한 출처 유형; NULL은 별도 유형 제한 없음, 빈 배열은 모두 불허 |
| `acceptance_rule` | `jsonb` | 허용 | — | 관측 인정 지침(평가 합격 기준 아님); 범용 실행기는 미구현 |
| `central_collection_mode` | `text` | 불허 | — | primary/opportunistic/none |
| `client_on_demand_collection` | `boolean` | 불허 | — | 고객사 요청 기반 추가 수집 허용 |
| `storage_target` | `text[]` | 불허 | — | vendor/item/vendor_meta 등 저장 대상 |
| `refresh_interval_days` | `integer` | 허용 | — | 중앙 수집 정보 재확인 주기(양수) |
| `collection_methods` | `text[]` | 불허 | — | 허용 수집 방법 |
| `owner_scope` | `text` | 불허 | — | COMMON/CUSTOMER_ONLY |
| `status` | `text` | 불허 | `'draft'::text` | draft/active/deprecated |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_pkey PRIMARY KEY (meta_code, version);
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_central_collection_mode_check CHECK ((central_collection_mode = ANY (ARRAY['primary'::text, 'opportunistic'::text, 'none'::text])));
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_owner_scope_check CHECK ((owner_scope = ANY (ARRAY['COMMON'::text, 'CUSTOMER_ONLY'::text])));
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_refresh_interval_days_check CHECK ((refresh_interval_days > 0));
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_status_check CHECK ((status = ANY (ARRAY['draft'::text, 'active'::text, 'deprecated'::text])));
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_value_type_check CHECK ((value_type = ANY (ARRAY['number'::text, 'string'::text, 'boolean'::text, 'date'::text, 'object'::text, 'array'::text])));
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_version_check CHECK ((version > 0));
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_subject_types_check CHECK (
    cardinality(subject_types) > 0 AND
    subject_types <@ ARRAY['vendor','corporation','site','item','registered_business']::text[] AND
    central.valid_text_array(subject_types));
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_storage_target_check CHECK (
    cardinality(storage_target) > 0 AND
    storage_target <@ ARRAY['vendor','item','vendor_meta']::text[] AND
    central.valid_text_array(storage_target));
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_collection_methods_check CHECK (
    collection_methods <@ ARRAY['file','api','crawl','search','extract','transaction']::text[] AND
    central.valid_text_array(collection_methods));
ALTER TABLE central.meta_def ADD CONSTRAINT meta_def_accepted_source_types_check CHECK (
    accepted_source_types IS NULL OR (
        accepted_source_types <@ ARRAY['SRC-01','SRC-02','SRC-03','SRC-04','SRC-05','SRC-06','SRC-07','SRC-08','SRC-09']::text[] AND
        central.valid_text_array(accepted_source_types)));

```

### 4.4. `vendor_meta`

특정 업체·대상·시점·출처의 개별 관측값.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `vendor_meta_id` | `uuid` | 불허 | `gen_random_uuid()` | 개별 관측 ID |
| `vendor_id` | `text` | 불허 | — | 기존 공급 주체 |
| `item_id` | `uuid` | 허용 | — | 관련 품목 관측 |
| `meta_code` | `text` | 불허 | — | 정의 코드 |
| `meta_version` | `integer` | 불허 | — | 정의 버전 |
| `subject_type` | `text` | 불허 | — | 적용 대상 유형 |
| `subject_ref` | `text` | 허용 | — | 구체적 대상 식별자 |
| `value` | `jsonb` | 불허 | — | 정제된 실제 값 |
| `reference_date` | `date` | 허용 | — | 자료 기준일 |
| `period_start` | `date` | 허용 | — | 회계/측정기간 시작 |
| `period_end` | `date` | 허용 | — | 회계/측정기간 종료 |
| `applicability` | `jsonb` | 불허 | `'{}'::jsonb` | 회계 범위·인증 범위·적용 조건 |
| `collected_at` | `timestamp with time zone` | 불허 | — | 최초 수집 시각(승인된 과거 자료 대체값은 별도 표시) |
| `next_refresh_at` | `timestamp with time zone` | 허용 | — | 재확인 예정 시각 |
| `valid_from` | `date` | 허용 | — | 사실/인증 유효 시작 |
| `valid_until` | `date` | 허용 | — | 사실/인증 유효 종료 |
| `status` | `text` | 불허 | `'candidate'::text` | 관측 관리 상태 |
| `vendor_match_status` | `text` | 불허 | `'uncertain'::text` | 귀속 확인 상태 |
| `verification_status` | `text` | 불허 | `'unreviewed'::text` | 검증 상태 |
| `collection_origin` | `text` | 불허 | — | 수집 계기 |
| `access_scope` | `text` | 불허 | — | 공통/고객사 전용 |
| `applicable_request_id` | `text` | 허용 | — | 요청에 한정된 적용 범위 |
| `supersedes_vendor_meta_id` | `uuid` | 허용 | — | 대체하는 이전 관측 |
| `dedup_key` | `text` | 불허 | — | 동일 관측 중복 방지 키 |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_pkey PRIMARY KEY (vendor_meta_id);
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_item_id_vendor_id_fkey FOREIGN KEY (item_id, vendor_id) REFERENCES central.item(item_id, vendor_id);
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_meta_code_meta_version_fkey FOREIGN KEY (meta_code, meta_version) REFERENCES central.meta_def(meta_code, version);
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_supersedes_vendor_meta_id_fkey FOREIGN KEY (supersedes_vendor_meta_id) REFERENCES central.vendor_meta(vendor_meta_id);
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_vendor_id_fkey FOREIGN KEY (vendor_id) REFERENCES central.vendor(vendor_id);
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_access_scope_check CHECK ((access_scope = ANY (ARRAY['COMMON'::text, 'CUSTOMER_ONLY'::text])));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_applicability_check CHECK ((jsonb_typeof(applicability) = 'object'::text));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_check CHECK ((period_start <= period_end));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_check1 CHECK ((valid_from <= valid_until));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_check2 CHECK (((subject_type <> 'item'::text) OR (item_id IS NOT NULL)));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_check4 CHECK (((status <> 'accepted'::text) OR ((vendor_match_status = 'confirmed'::text) AND (verification_status <> ALL (ARRAY['rejected'::text, 'unreviewed'::text])))));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_collection_origin_check CHECK ((collection_origin = ANY (ARRAY['BASE'::text, 'CUSTOMER'::text, 'REQUEST'::text, 'TRANSACTION'::text])));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_vendor_match_status_check CHECK ((vendor_match_status = ANY (ARRAY['confirmed'::text, 'uncertain'::text, 'mismatch'::text])));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_status_check CHECK ((status = ANY (ARRAY['candidate'::text, 'accepted'::text, 'superseded'::text, 'withdrawn'::text])));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_subject_type_check CHECK ((subject_type = ANY (ARRAY['vendor'::text, 'corporation'::text, 'site'::text, 'item'::text, 'registered_business'::text])));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_value_check CHECK ((value <> 'null'::jsonb));
ALTER TABLE central.vendor_meta ADD CONSTRAINT vendor_meta_verification_status_check CHECK ((verification_status = ANY (ARRAY['unreviewed'::text, 'source_checked'::text, 'cross_checked'::text, 'conflict'::text, 'rejected'::text])));
CREATE INDEX vendor_meta_code_status ON central.vendor_meta USING btree (meta_code, status, vendor_id);
CREATE INDEX vendor_meta_dedup ON central.vendor_meta USING btree (dedup_key);
CREATE INDEX vendor_meta_lookup ON central.vendor_meta USING btree (vendor_id, meta_code, status);
CREATE INDEX vendor_meta_supersedes ON central.vendor_meta USING btree (supersedes_vendor_meta_id) WHERE (supersedes_vendor_meta_id IS NOT NULL);
```

### 4.5. `data_source`

데이터 출처 및 이용 정책.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `data_source_id` | `text` | 불허 | — | 출처 코드 |
| `data_source_type` | `text` | 불허 | — | SRC-01~09 유형(코드별 의미 확인 필요) |
| `title` | `text` | 불허 | — | 자료명 |
| `provider` | `text` | 허용 | — | 제공 기관 |
| `external_dataset_id` | `text` | 허용 | — | 데이터셋 번호 |
| `url` | `text` | 허용 | — | 출처 위치 |
| `access_method` | `text` | 불허 | — | file/api/web/transaction |
| `license_text` | `text` | 허용 | — | 이용조건 설명/원문 |
| `license_url` | `text` | 허용 | — | 이용조건 URL |
| `commercial_use_permission` | `text` | 불허 | `'unknown'::text` | allowed/restricted/prohibited/unknown |
| `storage_permission` | `text` | 불허 | `'unknown'::text` | allowed/restricted/prohibited/unknown |
| `redistribution_permission` | `text` | 불허 | `'unknown'::text` | allowed/restricted/prohibited/unknown |
| `rate_limit` | `jsonb` | 허용 | — | 호출 제한/계약 조건 |
| `refresh_hint` | `text` | 허용 | — | 원천 갱신 정보 |
| `checked_at` | `timestamp with time zone` | 허용 | — | 이용조건 확인 시각 |
| `access_scope` | `text` | 불허 | — | 공통/고객사 전용 |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.data_source ADD CONSTRAINT data_source_pkey PRIMARY KEY (data_source_id);
ALTER TABLE central.data_source ADD CONSTRAINT data_source_access_method_check CHECK ((access_method = ANY (ARRAY['file'::text, 'api'::text, 'web'::text, 'transaction'::text])));
ALTER TABLE central.data_source ADD CONSTRAINT data_source_access_scope_check CHECK ((access_scope = ANY (ARRAY['COMMON'::text, 'CUSTOMER_ONLY'::text])));
ALTER TABLE central.data_source ADD CONSTRAINT data_source_commercial_use_permission_check CHECK ((commercial_use_permission = ANY (ARRAY['allowed'::text, 'restricted'::text, 'prohibited'::text, 'unknown'::text])));
ALTER TABLE central.data_source ADD CONSTRAINT data_source_redistribution_permission_check CHECK ((redistribution_permission = ANY (ARRAY['allowed'::text, 'restricted'::text, 'prohibited'::text, 'unknown'::text])));
ALTER TABLE central.data_source ADD CONSTRAINT data_source_data_source_type_check CHECK ((data_source_type ~ '^SRC-0[1-9]$'::text));
ALTER TABLE central.data_source ADD CONSTRAINT data_source_storage_permission_check CHECK ((storage_permission = ANY (ARRAY['allowed'::text, 'restricted'::text, 'prohibited'::text, 'unknown'::text])));

```

### 4.6. `raw_doc`

원문의 특정 버전.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `raw_doc_id` | `uuid` | 불허 | `gen_random_uuid()` | 원문 버전 ID |
| `data_source_id` | `text` | 불허 | — | 출처 |
| `canonical_url` | `text` | 허용 | — | 원문 URL |
| `document_key` | `text` | 불허 | — | 원천 문서/응답 식별 키 |
| `document_type` | `text` | 불허 | — | html_text/pdf/api/file/quote 등 |
| `s3_key` | `text` | 허용 | — | 허용된 파일 저장 위치 |
| `s3_version_id` | `text` | 허용 | — | 파일 저장 버전 |
| `sha256` | `text` | 허용 | — | 실제 콘텐츠 해시 |
| `fetched_at` | `timestamp with time zone` | 불허 | — | 수집 시각 |
| `reference_date` | `date` | 허용 | — | 자료 기준일 |
| `http_status` | `integer` | 허용 | — | HTTP 응답 코드 |
| `size_bytes` | `bigint` | 허용 | — | 바이트 크기 |
| `retention_until` | `timestamp with time zone` | 허용 | — | 보관 종료 예정 시각 |
| `storage_status` | `text` | 불허 | — | stored/reference_only/deleted |
| `access_scope` | `text` | 불허 | — | 공통/고객사 전용 |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.raw_doc ADD CONSTRAINT raw_doc_pkey PRIMARY KEY (raw_doc_id);
ALTER TABLE central.raw_doc ADD CONSTRAINT raw_doc_raw_doc_id_data_source_id_key UNIQUE (raw_doc_id, data_source_id);
ALTER TABLE central.raw_doc ADD CONSTRAINT raw_doc_data_source_id_fkey FOREIGN KEY (data_source_id) REFERENCES central.data_source(data_source_id);
ALTER TABLE central.raw_doc ADD CONSTRAINT raw_doc_access_scope_check CHECK ((access_scope = ANY (ARRAY['COMMON'::text, 'CUSTOMER_ONLY'::text])));
ALTER TABLE central.raw_doc ADD CONSTRAINT raw_doc_check CHECK (((storage_status <> 'stored'::text) OR ((sha256 IS NOT NULL) AND (s3_key IS NOT NULL))));
ALTER TABLE central.raw_doc ADD CONSTRAINT raw_doc_sha256_check CHECK ((sha256 ~ '^[a-fA-F0-9]{64}$'::text));
ALTER TABLE central.raw_doc ADD CONSTRAINT raw_doc_size_bytes_check CHECK ((size_bytes >= 0));
ALTER TABLE central.raw_doc ADD CONSTRAINT raw_doc_storage_status_check CHECK ((storage_status = ANY (ARRAY['stored'::text, 'reference_only'::text, 'deleted'::text])));

```

### 4.7. `evidence`

업체에 귀속된 원천 근거.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `evidence_id` | `uuid` | 불허 | `gen_random_uuid()` | 근거 ID |
| `vendor_id` | `text` | 불허 | — | 공급 주체 |
| `data_source_id` | `text` | 불허 | — | 정보 원천 |
| `raw_doc_id` | `uuid` | 허용 | — | 원문 버전 |
| `snippet` | `text` | 허용 | — | 허용 범위의 짧은 원문 표현 |
| `url` | `text` | 허용 | — | 원문 URL |
| `location` | `text` | 허용 | — | 페이지/문단/행/JSON 경로 |
| `reference_date` | `date` | 허용 | — | 자료 기준일 |
| `checked_at` | `timestamp with time zone` | 불허 | — | 확인 시각 |
| `evidence_type` | `text` | 불허 | — | 근거 성격 코드 |
| `vendor_match_status` | `text` | 불허 | `'uncertain'::text` | 귀속 상태 |
| `verification_status` | `text` | 불허 | `'unreviewed'::text` | 검증 상태 |
| `vendor_match_basis` | `text` | 허용 | — | 귀속 판단 근거 |
| `usage_permission` | `jsonb` | 불허 | `'{}'::jsonb` | 개별 근거의 저장·이용·배포 조건 |
| `access_scope` | `text` | 불허 | — | 공통/고객사 전용 |
| `dedup_key` | `text` | 불허 | — | 원천 근거 중복 방지 키 |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.evidence ADD CONSTRAINT evidence_pkey PRIMARY KEY (evidence_id);
ALTER TABLE central.evidence ADD CONSTRAINT evidence_raw_doc_id_data_source_id_fkey FOREIGN KEY (raw_doc_id, data_source_id) REFERENCES central.raw_doc(raw_doc_id, data_source_id);
ALTER TABLE central.evidence ADD CONSTRAINT evidence_data_source_id_fkey FOREIGN KEY (data_source_id) REFERENCES central.data_source(data_source_id);
ALTER TABLE central.evidence ADD CONSTRAINT evidence_vendor_id_fkey FOREIGN KEY (vendor_id) REFERENCES central.vendor(vendor_id);
ALTER TABLE central.evidence ADD CONSTRAINT evidence_access_scope_check CHECK ((access_scope = ANY (ARRAY['COMMON'::text, 'CUSTOMER_ONLY'::text])));
ALTER TABLE central.evidence ADD CONSTRAINT evidence_evidence_type_check CHECK ((evidence_type = ANY (ARRAY['official_record'::text, 'supplier_claim'::text, 'third_party_claim'::text, 'transaction_record'::text, 'inference'::text])));
ALTER TABLE central.evidence ADD CONSTRAINT evidence_vendor_match_status_check CHECK ((vendor_match_status = ANY (ARRAY['confirmed'::text, 'uncertain'::text, 'mismatch'::text])));
ALTER TABLE central.evidence ADD CONSTRAINT evidence_usage_permission_check CHECK ((jsonb_typeof(usage_permission) = 'object'::text));
ALTER TABLE central.evidence ADD CONSTRAINT evidence_verification_status_check CHECK ((verification_status = ANY (ARRAY['unreviewed'::text, 'source_checked'::text, 'cross_checked'::text, 'conflict'::text, 'rejected'::text])));
CREATE INDEX evidence_doc ON central.evidence USING btree (raw_doc_id);
```

### 4.8. `item_evidence`

품목/속성과 근거의 연결.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `item_id` | `uuid` | 불허 | — | 품목 관측 |
| `evidence_id` | `uuid` | 불허 | — | 근거 |
| `attribute_path` | `text` | 불허 | — | 대상 속성 경로, 전체는 `/` |
| `relation_type` | `text` | 불허 | — | supports/contradicts/contextual |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.item_evidence ADD CONSTRAINT item_evidence_pkey PRIMARY KEY (item_id, evidence_id, attribute_path);
ALTER TABLE central.item_evidence ADD CONSTRAINT item_evidence_evidence_id_fkey FOREIGN KEY (evidence_id) REFERENCES central.evidence(evidence_id);
ALTER TABLE central.item_evidence ADD CONSTRAINT item_evidence_item_id_fkey FOREIGN KEY (item_id) REFERENCES central.item(item_id);
ALTER TABLE central.item_evidence ADD CONSTRAINT item_evidence_relation_type_check CHECK ((relation_type = ANY (ARRAY['supports'::text, 'contradicts'::text, 'contextual'::text])));
CREATE INDEX item_evidence_lookup ON central.item_evidence USING btree (evidence_id);
```

### 4.9. `meta_evidence`

관측/속성과 근거의 연결.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `vendor_meta_id` | `uuid` | 불허 | — | 관측값 |
| `evidence_id` | `uuid` | 불허 | — | 근거 |
| `attribute_path` | `text` | 불허 | — | 대상 속성 경로, 전체는 `/` |
| `relation_type` | `text` | 불허 | — | supports/contradicts/contextual |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.meta_evidence ADD CONSTRAINT meta_evidence_pkey PRIMARY KEY (vendor_meta_id, evidence_id, attribute_path);
ALTER TABLE central.meta_evidence ADD CONSTRAINT meta_evidence_evidence_id_fkey FOREIGN KEY (evidence_id) REFERENCES central.evidence(evidence_id);
ALTER TABLE central.meta_evidence ADD CONSTRAINT meta_evidence_vendor_meta_id_fkey FOREIGN KEY (vendor_meta_id) REFERENCES central.vendor_meta(vendor_meta_id);
ALTER TABLE central.meta_evidence ADD CONSTRAINT meta_evidence_relation_type_check CHECK ((relation_type = ANY (ARRAY['supports'::text, 'contradicts'::text, 'contextual'::text])));
CREATE INDEX meta_evidence_lookup ON central.meta_evidence USING btree (evidence_id);
```

### 4.10. `search_log`

개별 수집·탐색 시도.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `search_id` | `uuid` | 불허 | `gen_random_uuid()` | 시도 ID |
| `run_id` | `text` | 불허 | — | 배치/Agent 실행 단위 |
| `vendor_id` | `text` | 불허 | — | 탐색 대상 업체 |
| `item_id` | `uuid` | 허용 | — | 관련 품목 |
| `subject_ref` | `text` | 허용 | — | 특정 법인/사업장/사업자 대상 |
| `target` | `text` | 불허 | — | 탐색 목적·대상 범주 (자유 TEXT; 메타데이터 단일 코드로 제한하지 않음) |
| `target_scope` | `jsonb` | 불허 | `'{}'::jsonb` | 탐색 범위와 조건; 신규 targets 배열 선택 지원 |
| `unresolved_targets` | `jsonb` | 허용 | — (SQL NULL) | 항목별 미확보 결과 배열; NULL은 미기록 |
| `data_source_id` | `text` | 허용 | — | 선택한 출처 |
| `method` | `text` | 불허 | — | 수집/탐색 방법 |
| `query_or_url` | `text` | 허용 | — | 검색어/URL/조회 조건 |
| `raw_doc_id` | `uuid` | 허용 | — | 확보한 원문 버전 |
| `result` | `text` | 불허 | — | 수집 결과 코드 |
| `fail_reason` | `text` | 허용 | — | 실패/미확보 사유 |
| `error_code` | `text` | 허용 | — | 오류 코드 |
| `budget_used` | `jsonb` | 허용 | — | 실제 사용 예산 |
| `metrics` | `jsonb` | 허용 | — | 요청 수/시간 등 실제 측정값 |
| `tried_at` | `timestamp with time zone` | 불허 | — | 시도 시각 |
| `retry_after` | `timestamp with time zone` | 허용 | — | 재시도 검토 시각 |
| `by_whom` | `text` | 불허 | — | 배치/Agent/수동 실행 구분 |
| `collection_origin` | `text` | 불허 | — | 수집 계기 |
| `access_scope` | `text` | 불허 | — | 공통/고객사 전용 |
| `collected_for_request_id` | `text` | 허용 | — | 수집 계기 PR |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.search_log ADD CONSTRAINT search_log_pkey PRIMARY KEY (search_id);
ALTER TABLE central.search_log ADD CONSTRAINT search_log_item_id_vendor_id_fkey FOREIGN KEY (item_id, vendor_id) REFERENCES central.item(item_id, vendor_id);
ALTER TABLE central.search_log ADD CONSTRAINT search_log_raw_doc_id_fkey FOREIGN KEY (raw_doc_id) REFERENCES central.raw_doc(raw_doc_id);
ALTER TABLE central.search_log ADD CONSTRAINT search_log_data_source_id_fkey FOREIGN KEY (data_source_id) REFERENCES central.data_source(data_source_id);
ALTER TABLE central.search_log ADD CONSTRAINT search_log_vendor_id_fkey FOREIGN KEY (vendor_id) REFERENCES central.vendor(vendor_id);
ALTER TABLE central.search_log ADD CONSTRAINT search_log_access_scope_check CHECK ((access_scope = ANY (ARRAY['COMMON'::text, 'CUSTOMER_ONLY'::text])));
ALTER TABLE central.search_log ADD CONSTRAINT search_log_collection_origin_check CHECK ((collection_origin = ANY (ARRAY['BASE'::text, 'CUSTOMER'::text, 'REQUEST'::text, 'TRANSACTION'::text])));
ALTER TABLE central.search_log ADD CONSTRAINT search_log_result_check CHECK ((result = ANY (ARRAY['found'::text, 'no_result'::text, 'access_blocked'::text, 'error'::text, 'ambiguous'::text, 'skipped'::text])));
ALTER TABLE central.search_log ADD CONSTRAINT search_log_unresolved_targets_check CHECK (unresolved_targets IS NULL OR jsonb_typeof(unresolved_targets) = 'array');

```

### 4.11. `term`

표준 개념.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `term_id` | `text` | 불허 | — | 중앙 할당 개념 ID |
| `standard_name` | `text` | 불허 | — | 표준 명칭(동명이의어 허용) |
| `term_type` | `text` | 불허 | — | category/item/spec_axis/spec_value |
| `definition` | `text` | 허용 | — | 개념 정의 |
| `confusion_note` | `text` | 허용 | — | 혼동 주의 |
| `ksic_codes` | `text[]` | 불허 | `'{}'::text[]` | 관련 KSIC 코드 |
| `attributes` | `jsonb` | 불허 | `'{}'::jsonb` | 영문명, 관련 표준 등 가변 속성 |
| `status` | `text` | 불허 | `'draft'::text` | draft/active/quarantine/deprecated |
| `merged_into_term_id` | `text` | 허용 | — | 병합된 대표 개념 |
| `updated_at` | `timestamp with time zone` | 불허 | `CURRENT_TIMESTAMP` | 갱신 시각 |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.term ADD CONSTRAINT term_pkey PRIMARY KEY (term_id);
ALTER TABLE central.term ADD CONSTRAINT term_merged_into_term_id_fkey FOREIGN KEY (merged_into_term_id) REFERENCES central.term(term_id);
ALTER TABLE central.term ADD CONSTRAINT term_attributes_check CHECK ((jsonb_typeof(attributes) = 'object'::text));
ALTER TABLE central.term ADD CONSTRAINT term_check CHECK ((term_id IS DISTINCT FROM merged_into_term_id));
ALTER TABLE central.term ADD CONSTRAINT term_status_check CHECK ((status = ANY (ARRAY['active'::text, 'draft'::text, 'quarantine'::text, 'deprecated'::text])));
ALTER TABLE central.term ADD CONSTRAINT term_term_id_check CHECK ((term_id ~ '^T-[0-9]{6}$'::text));
ALTER TABLE central.term ADD CONSTRAINT term_term_type_check CHECK ((term_type = ANY (ARRAY['category'::text, 'item'::text, 'spec_axis'::text, 'spec_value'::text])));

```

### 4.12. `term_alias`

개념의 표기 변형.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `alias_id` | `uuid` | 불허 | `gen_random_uuid()` | 표기 ID |
| `term_id` | `text` | 불허 | — | 표준 개념 |
| `alias` | `text` | 불허 | — | 원래 표기 |
| `normalized_alias` | `text` | 불허 | — | 검색 정규화 표기 |
| `alias_type` | `text` | 불허 | — | exact_variant/abbreviation/search_hint |
| `needs_context` | `boolean` | 불허 | — | 문맥 확인 필요 여부 |
| `context_rule` | `jsonb` | 허용 | — | 구분 단서 |
| `status` | `text` | 불허 | `'draft'::text` | draft/active/deprecated |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.term_alias ADD CONSTRAINT term_alias_pkey PRIMARY KEY (alias_id);
ALTER TABLE central.term_alias ADD CONSTRAINT term_alias_term_id_alias_alias_type_key UNIQUE (term_id, alias, alias_type);
ALTER TABLE central.term_alias ADD CONSTRAINT term_alias_term_id_fkey FOREIGN KEY (term_id) REFERENCES central.term(term_id);
ALTER TABLE central.term_alias ADD CONSTRAINT term_alias_alias_type_check CHECK ((alias_type = ANY (ARRAY['exact_variant'::text, 'abbreviation'::text, 'search_hint'::text])));
ALTER TABLE central.term_alias ADD CONSTRAINT term_alias_status_check CHECK ((status = ANY (ARRAY['draft'::text, 'active'::text, 'deprecated'::text])));

```

### 4.13. `term_relation`

개념 간 의미 관계.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `from_term_id` | `text` | 불허 | — | 출발 개념 |
| `to_term_id` | `text` | 불허 | — | 도착 개념 |
| `relation_type` | `text` | 불허 | — | is_a/part_of/related/confusable/substitute_candidate/incompatible/value_of |
| `applicability` | `jsonb` | 불허 | `'{}'::jsonb` | 관계 적용 조건 |
| `note` | `text` | 허용 | — | 설명 |
| `status` | `text` | 불허 | `'draft'::text` | draft/active/deprecated (초안) |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.term_relation ADD CONSTRAINT term_relation_pkey PRIMARY KEY (from_term_id, to_term_id, relation_type);
ALTER TABLE central.term_relation ADD CONSTRAINT term_relation_from_term_id_fkey FOREIGN KEY (from_term_id) REFERENCES central.term(term_id);
ALTER TABLE central.term_relation ADD CONSTRAINT term_relation_to_term_id_fkey FOREIGN KEY (to_term_id) REFERENCES central.term(term_id);
ALTER TABLE central.term_relation ADD CONSTRAINT term_relation_check CHECK ((from_term_id <> to_term_id));
ALTER TABLE central.term_relation ADD CONSTRAINT term_relation_relation_type_check CHECK ((relation_type = ANY (ARRAY['is_a'::text, 'part_of'::text, 'related'::text, 'confusable'::text, 'substitute_candidate'::text, 'incompatible'::text, 'value_of'::text])));
ALTER TABLE central.term_relation ADD CONSTRAINT term_relation_status_check CHECK ((status = ANY (ARRAY['draft'::text, 'active'::text, 'deprecated'::text])));
CREATE UNIQUE INDEX term_parent ON central.term_relation USING btree (from_term_id) WHERE (relation_type = 'is_a'::text);
```

### 4.14. `term_spec`

품목/분류와 규격축의 연결.

| 컬럼 | PostgreSQL 타입 | NULL | 기본값 | 의미 |
|---|---|---|---|---|
| `term_id` | `text` | 불허 | — | 품목/분류 |
| `axis_id` | `text` | 불허 | — | 규격축 |
| `role` | `text` | 불허 | `'general'::text` | 적용 위치(required role 등은 품목별) |
| `required_for_clarification` | `boolean` | 불허 | — | 기본 확인 필요 축 |
| `value_kind` | `text` | 허용 | — | numeric/enum/nominal/text/range |
| `canonical_unit` | `text` | 허용 | — | 표준 단위 |
| `constraints` | `jsonb` | 불허 | `'{}'::jsonb` | 범위/허용 단위/표준 |

**목표 제약조건 및 별도 인덱스**

```sql
ALTER TABLE central.term_spec ADD CONSTRAINT term_spec_pkey PRIMARY KEY (term_id, axis_id, role);
ALTER TABLE central.term_spec ADD CONSTRAINT term_spec_axis_id_fkey FOREIGN KEY (axis_id) REFERENCES central.term(term_id);
ALTER TABLE central.term_spec ADD CONSTRAINT term_spec_term_id_fkey FOREIGN KEY (term_id) REFERENCES central.term(term_id);
ALTER TABLE central.term_spec ADD CONSTRAINT term_spec_value_kind_check CHECK ((value_kind = ANY (ARRAY['numeric'::text, 'enum'::text, 'nominal'::text, 'text'::text, 'range'::text])));

```

## 5. 사용 계약과 설계 경계

### 5.1. 관측과 근거

- item은 상품 마스터가 아니라 공급 관측이다. 미정규화 품목도 검색할 수 있어야 한다. 대표 품목 통합은 후속 개선으로 보류한다.
- vendor_meta는 `(vendor_id, meta_code)` 유일키가 아니다. 다른 출처·시점·대상·조건의 값과 이전 이력을 유지한다. value는 실제 값, applicability는 적용 조건과 기존 원천 추적 정보를 담는다. 재무는 amount/currency 객체, 인원은 0 이상 정수, 주소는 raw_address 포함 객체이다.
- subject_types, subject_type, subject_ref, item_id는 유지한다. 적용 대상과 관련 품목은 별개일 수 있다. registered_business의 등록 공급품목도 item_id를 참조할 수 있다. subject_type=item이면 item_id가 필수이며 복합 FK는 같은 업체의 품목 연결을 강제한다. 대상 유형이 정의에 허용되는지는 서비스에서 검증한다. 기존 중복 subject_ref 값은 이번 변경에서 정리하지 않는다.
- status, vendor_match_status, verification_status는 별개이다. vendor_match_status는 대상 업체 귀속 확인이며 기존 confirmed/uncertain/mismatch의 의미를 유지한다. evidence.vendor_match_basis는 그 판단 근거이다. verification_status는 명칭과 기존 허용값 유지. accepted에 필요한 근거·권한·출처·적용 범위·값 검증은 서비스/적재 트랜잭션에서 강제하며 DDL CHECK만으로 충분하지 않다.
- evidence.reference_date와 usage_permission은 유지한다. 근거별 권한은 문서/출처의 권한과 함께 검토한다. 원문 파일은 허용 범위에서 S3에 보관하는 목표이며 raw_doc은 위치·해시·수집 시각을 관리한다. reference_only는 실제 파일 보관을 의미하지 않는다. S3 적재 완료 여부는 최종 인계에서 확인한다.
- item_evidence.attribute_path는 item 레코드, meta_evidence.attribute_path는 value 내부 경로를 기본으로 한다. `/`는 프로젝트의 전체 표시이다. 현재 연결은 모두 `/`이며 일반 컬럼/applicability 경로 확장은 보류한다. 근거와 관측의 업체 귀속·권한 일치를 서비스에서 검사한다.
- term의 외부 분류(UNSPSC 등)는 필수 검색 관문이 아니다. KSIC는 원장 및 term의 관련 분류. 규격축 상속 및 순환 검증은 애플리케이션 책임이다. 현재 부분 UNIQUE는 폐기된 is_a도 포함하며 이번에는 유지한다.
- dedup_key는 기존 값·결정적 ID·적재 경로별 키 생성 규칙을 보존한다. 전 이력에 dedup_key 단독 UNIQUE를 추가하지 않는다. 동일 출처 계열 재확인과 값 변경을 구분하고 A→B→A 이력을 보존한다. 재확인은 search_log 신규 행, 동일 관측 재사용 및 next_refresh_at 갱신 가능, 정정은 신규 관측 및 이전 관측 참조. 다른 기간/대상/출처를 무조건 대체하지 않는다.

### 5.2. 시간과 수집 범위

- reference_date는 정보 기준일, period_start/end는 회계·측정 기간, valid_from/until은 사실·인증의 실제 유효기간, next_refresh_at은 다음 재확인·갱신 예정 시각이다. 유효기간과 갱신 주기는 독립적이다.
- collected_at은 NOT NULL 유지. 확인된 실제 취득 시각 우선. 기존 A/B 승인 대체값 2026-12-04 00:00:00+09:00, C의 시각만 부족한 승인 대상은 2026-12-03 00:00:00+09:00을 사용한 기존 기록을 보존한다. applicability.collection_time_basis 및 기존 collection_time_is_substitute 표식/원천 계보를 유지한다. 표식이 없는 과거 행을 실제 시각으로 단정하지 않는다. 대체값은 실제 취득 시각이나 최신성의 증거가 아니다.
- item/vendor_meta의 collection_origin과 access_scope는 유지. origin_system은 삭제하고 기존 중앙/로컬 구분은 access_scope 및 독립 DB 경계로 관리한다. COMMON은 중앙 공통 데이터, CUSTOMER_ONLY는 해당 고객사만 사용하는 데이터이다. 공통 행은 로컬에서 읽기 전용; 고객사 요청 수집·ERP 거래 데이터는 해당 고객사에만 저장하고 역전송하지 않는다. 실제 접근권한과 재배포 권한은 별도 강제한다.
- collected_for_request_id는 search_log에만 유지한다. item/vendor_meta의 applicable_request_id는 요청에만 유효한 정보를 구분하기 위해 유지한다. 특정 관측과 탐색 실행의 직접 FK는 없으므로 관측별 수집 계기를 완전 복원할 수 있다고 가정하지 않는다.
- 기본 메타데이터의 중앙 요청은 업체 단위, 갱신 필요 여부는 항목별로 관리한다. 중앙의 기본 메타데이터 요청에서 업체별 데이터 레코드의 존재를 전제로 하더라도 개별 값 미확보는 가능하다. 일일 갱신은 재확인이 필요한 항목만 수행한다. 갱신 정책과 client push 주기는 별개이며 실제 운영 설정은 미확정이다.

### 5.3. search_log JSONB 계약

기존 target은 탐색 목적/대상 범주인 TEXT로 유지한다. 기존 target과 target_scope(페이지, 회계연도, 매칭 조건 등)는 그대로 보존한다. 신규 탐색의 선택적 항목별 조건 예시는 다음과 같다.

```json
{
  "targets": [
    {"meta_code": "management_certification", "conditions": {"standard": "ISO 9001"}},
    {"meta_code": "production_equipment_type", "conditions": {}}
  ]
}
```

target_scope는 객체이며 targets가 있다면 배열이다. 각 원소는 meta_code 문자열과 conditions 객체를 갖는다. 코드 존재 여부 및 내부 형식은 서비스에서 검증한다. 특정 항목을 지정하지 않은 일반 탐색은 `{}`로 기록할 수 있으며, 모든 52개 항목을 확인했다는 뜻은 아니다. 기존 키 및 값은 유지하고 신규 형식과 공존한다.

unresolved_targets는 NULL 허용, 기본값 SQL NULL. JSON 배열이면 각 원소에 meta_code, conditions, result(필수), reason(선택)을 기록한다. result는 no_result/ambiguous/access_blocked/error 중 하나이다.

```json
[
  {"meta_code": "management_certification", "conditions": {"standard": "ISO 9001"}, "result": "no_result", "reason": "page_no_relevant_fact"}
]
```

| 값 | 의미 |
|---|---|
| SQL NULL | 항목별 결과 미기록(기존 247,831행 포함) |
| [] | 항목별 확인을 수행했고 그 확인 범위 내 미확보 항목 없음 |
| 객체 배열 | 실제 탐색했지만 미확보한 항목과 사유 |

전체 result는 기존 허용값을 유지한다. 일부 성공이면 found와 미확보 항목 배열을 함께 기록할 수 있다. 성공 관측은 item/vendor_meta 및 근거 연결로 관리한다. 미시도 항목을 미확보로 생성하지 않는다. 전체 실패 원인은 fail_reason, 전체 재시도 검토 시각은 retry_after에 둔다. 매 탐색 시도는 새 로그 행을 생성한다. 기존 이력에서 항목별 성패를 추론해 채우지 않는다.

### 5.4. 정의 및 평가 정책

- 기본 메타데이터 52종(최신 정의 52행, 역사 버전 포함 54행)은 별도 v4.4 항목 명세 참조. 정의 버전 및 기존 코드 유지. evaluation_items는 삭제하며 기존 매핑 CSV는 별도로 관리한다.
- accepted_source_types의 SQL NULL은 별도 출처 유형 제한 미설정(공통 검증 면제 아님), 빈 배열은 인정 출처 없음(관리자 알림 및 accepted 금지), 비어 있지 않은 배열은 명시된 유형만 인정 가능하다. 수집 실행 여부는 central_collection_mode/client_on_demand_collection/collection_methods에 따른다. 기존 54행의 NULL 유지. 특수값 UNSPECIFIED는 도입하지 않는다.
- acceptance_rule은 유지하며 내부 identity_status 키는 vendor_match_status로 변경한다. 규칙 JSON 자체를 변경해도 실제 검증이 자동 실행되지 않는다. 기존 SQL 판정은 유지하고 범용 실행기 구현은 보류한다.
- 중앙 갱신 정책·SRC 유형 제한·자료형 검사 등은 실제 적용 구현을 확인한다. 평가 영역과 합격 기준은 별도 추천 정책으로 관리하며 종합 점수를 신설하지 않는다.

## 6. 추가 인덱스 후보 (구현된 인덱스와 별개)

실제 조회 계획에 맞춰 B-tree부터 적용하며 PK/UNIQUE가 이미 제공하는 인덱스를 중복 생성하지 않는다. 아래 목록은 성능 측정 전 후보이다.

| 테이블 | 인덱스 컬럼/조건 | 용도 |
|---|---|---|
| item | (term_id, vendor_id) | 품목→후보 업체 |
| item | (vendor_id, factory_number) | 업체/공장별 품목 |
| vendor_meta | (vendor_id, meta_code, reference_date DESC) | 업체별 항목/시점 조회 |
| vendor_meta | (vendor_id, subject_ref, meta_code) | 대상별 관측 |
| vendor_meta | (meta_code, meta_version) | 정의 FK 조회/변경 검토 |
| term_alias | (normalized_alias) | 표기 조회 |
| term_relation | (to_term_id, relation_type) | 역방향 계층 조회 |
| item_evidence, meta_evidence | (evidence_id) | 근거 역방향 조회 |
| evidence | (vendor_id), (raw_doc_id), (data_source_id) 후보 | 업체/원문/출처 참조 |
| search_log | (vendor_id, target, tried_at DESC) | 수집 이력/재시도 |
| raw_doc | (data_source_id, document_key, sha256, access_scope) | 원문 중복 확인 |
| item/vendor_meta/evidence | dedup_key 관련 인덱스 | 중복 조회(유일성 범위는 §5) |
| 거래 | 기존 FK/유일성 및 실제 조회 패턴에 필요한 인덱스 | 업무 모듈 확인 후 |

조회에 사용하지 않는 JSONB에 일괄 GIN 인덱스를 만들지 않는다. 후보 업체 집합 조회는 업체당 반복 쿼리보다 일괄 조회를 기본으로 한다. BM25/벡터 검색, pgvector, 추가 확장 설치, 1차 필터링의 구체 알고리즘은 별도 성능 실험 후 결정한다. 용어집 정규화 여부만으로 후보를 누락시키지 않는다. vendor 인덱스 변경은 기존 목록 모듈의 책임이다.

현재 PC 자원 제약으로 후보를 제외하지 않는다. 실제 서비스 서버에서 조회 계획과 성능을 검증하여 확정한다.

## 7. 고객사 전용 거래 테이블 — 미구현 설계 참고

아래는 v4.2-draft의 제안으로, 현재 중앙 DDL과 1:1 대응하는 구현 명세가 아니다. 업무 담당자와 외부 계약을 확인해야 한다.

기존 v4.1 §7.2의 모든 필드를 유지한다. 아래 자료형과 NULL은 **물리 설계 제안**으로, PR ID 및 ERP 데이터 형식, 금액 정밀도, 업무 상태값을 확정하지 않는다. 실제 업무 모듈에서 같은 테이블을 이미 관리하면 이중 구현하지 않는다. 고객사 전용 DB에만 저장하고 중앙에 전송하지 않는다.

```mermaid
erDiagram
    rfq ||--o{ rfq_vendor : invites
    vendor ||--o{ rfq_vendor : receives
    rfq_vendor ||--o{ quote : replies
    quote ||--o{ quote_line : contains
    rfq_vendor ||--o{ negotiation : negotiates
    rfq_vendor ||--o{ award : selected
    quote ||--o{ award : approved_quote
    vendor ||--o{ erp_txn : trades
    term o|--o{ quote_line : normalized
    term o|--o{ erp_txn : normalized
```

### 7.1 `rfq`

견적 요청.

| 컬럼 | PostgreSQL 자료형 | NULL | 키 / 기본값 | 의미 |
|---|---|:---:|---|---|
| rfq_id | UUID | N | PK, gen_random_uuid() | 견적 요청 ID |
| request_id | TEXT (가정) | N | PR FK 보류 | 구매 요청 ID |
| request_version | INTEGER (가정) | N | — | 요청 버전 |
| request_snapshot | JSONB | N | — | 품목·규격·수량·조건 스냅샷 |
| created_at | TIMESTAMPTZ | N | CURRENT_TIMESTAMP | 생성 시각 |
| deadline | TIMESTAMPTZ | Y | — | 회신 기한 |
| status | TEXT | N | — | 업무 상태 |

### 7.2 `rfq_vendor`

업체별 견적 요청 및 회신.

| 컬럼 | PostgreSQL 자료형 | NULL | 키 / 기본값 | 의미 |
|---|---|:---:|---|---|
| rfq_vendor_id | UUID | N | PK, gen_random_uuid() | 업체별 요청 ID |
| rfq_id | UUID | N | FK rfq | 견적 요청 |
| vendor_id | TEXT | N | FK vendor | 요청 대상 업체 |
| sent_at | TIMESTAMPTZ | Y | — | 발송 시각 |
| due_at | TIMESTAMPTZ | Y | — | 업체별 기한 |
| replied_at | TIMESTAMPTZ | Y | — | 응답 시각 |
| status | TEXT | N | — | 작성/발송/회신/무응답/거절/기한초과/취소 |
| decline_reason | TEXT | Y | — | 거절 사유 |

UNIQUE(rfq_id,vendor_id). 상태 저장 코드는 업무 모듈과 합의한다.

### 7.3 `quote`

업체가 제출한 견적서의 특정 차수.

| 컬럼 | PostgreSQL 자료형 | NULL | 키 / 기본값 | 의미 |
|---|---|:---:|---|---|
| quote_id | UUID | N | PK, gen_random_uuid() | 견적 ID |
| rfq_vendor_id | UUID | N | FK rfq_vendor | 업체별 요청 |
| round | INTEGER | N | — | 견적 차수 |
| prev_quote_id | UUID | Y | FK quote | 직전 차수 |
| is_final | BOOLEAN | N | false (초안) | 현재 최종안 여부 |
| total | NUMERIC | Y | — | 견적 총액 |
| currency | TEXT | Y | — | 통화 |
| valid_until | DATE | Y | — | 견적 유효일 |
| terms | JSONB | N | 빈 객체 | 견적 전체 거래 조건 |
| received_at | TIMESTAMPTZ | N | — | 수신 시각 |
| raw_doc_id | UUID | TBD | FK raw_doc | 견적 원문 |
| file_sha256 | TEXT | Y | — | 파일 해시 |

UNIQUE(rfq_vendor_id,round). 현 최종안은 최대 1개(부분 UNIQUE 제안). 견적 내용은 append-only, 현 최종안 플래그 등 운영 상태만 수정 가능. 원문 필수 여부는 실제 회신 형태 확인.

### 7.4 `quote_line`

품목별 견적 내용 및 조건.

| 컬럼 | PostgreSQL 자료형 | NULL | 키 / 기본값 | 의미 |
|---|---|:---:|---|---|
| quote_id | UUID | N | PK 일부, FK quote | 견적 ID |
| line_no | INTEGER | N | PK 일부 | 견적 줄 번호 |
| request_line_id | TEXT (가정) | Y | PR 품목 FK 보류 | 대응 요청 품목 |
| raw_name | TEXT | N | — | 원문 품목명 |
| term_id | TEXT | Y | FK term | 표준 품목 |
| specs | JSONB | N | 빈 규격 구조 | 품목 규격 |
| quoted_part_no | TEXT | Y | — | 업체 품번 |
| qty | NUMERIC | Y | — | 견적 수량 |
| qty_unit | TEXT | Y | — | 수량 단위 |
| unit_price | NUMERIC | Y | — | 단가 |
| amount | NUMERIC | Y | — | 금액 |
| moq | NUMERIC | Y | — | 최소주문수량 |
| moq_unit | TEXT | Y | — | MOQ 단위 |
| price_tiers | JSONB | Y | — | 수량별 단가 |
| tax_included | BOOLEAN | Y | — | 세금 포함 여부 |
| shipping_cost | NUMERIC | Y | — | 운송비 |
| packaging_cost | NUMERIC | Y | — | 포장비 |
| lead_days | INTEGER | Y | — | 약정 납기 일수 |
| promised_date | DATE | Y | — | 약정 일자 |
| match_status | TEXT | N | — | 요청 품목 대응 상태 |
| match_reason | TEXT | Y | — | 대응 이유 |

PK(quote_id,line_no). 견적 전체 조건은 quote.terms에 저장하며 중복 저장하지 않는다. 단가의 기준 통화·수량·세금 등과 price_tiers 구조는 견적 담당자와 합의한다.

### 7.5 `negotiation`

협상 이력.

| 컬럼 | PostgreSQL 자료형 | NULL | 키 / 기본값 | 의미 |
|---|---|:---:|---|---|
| negotiation_id | UUID | N | PK, gen_random_uuid() | 협상 ID |
| rfq_vendor_id | UUID | N | FK rfq_vendor | 협상 대상 |
| from_quote_id | UUID | Y | FK quote | 협상 이전 견적 |
| to_quote_id | UUID | Y | FK quote | 협상 이후 견적 |
| proposal | TEXT | Y | — | 제안 |
| response | TEXT | Y | — | 답변 |
| legal_check | JSONB | Y | — | 검토 결과 |
| actor_id | TEXT (가정) | Y | 사용자 FK 보류 | 수행 주체 |
| occurred_at | TIMESTAMPTZ | N | — | 발생 시각 |

견적 차수가 변경되지 않은 협상도 보존. from/to_quote가 있다면 동일 rfq_vendor에 속해야 한다.

### 7.6 `award`

선정 결과 및 ERP 발주 연계.

| 컬럼 | PostgreSQL 자료형 | NULL | 키 / 기본값 | 의미 |
|---|---|:---:|---|---|
| award_id | UUID | N | PK, gen_random_uuid() | 선정 ID |
| rfq_vendor_id | UUID | N | FK rfq_vendor | 선정 대상 업체 |
| quote_id | UUID | N | FK quote | 선정 견적 |
| request_line_id | TEXT (가정) | Y | PR 품목 FK 보류 | NULL이면 전체 선정 |
| selected_qty | NUMERIC | Y | — | 선정 수량 |
| award_reason | TEXT | Y | — | 선정 근거 |
| approver_id | TEXT (가정) | Y | 사용자 FK 보류 | 승인자 |
| approved_at | TIMESTAMPTZ | Y | — | 승인 시각 |
| status | TEXT | N | — | 선정 상태 |
| erp_send_status | TEXT | Y | — | 발주 전송 상태 |
| erp_po_no | TEXT | Y | — | ERP 발주번호 |
| erp_sent_at | TIMESTAMPTZ | Y | — | ERP 전송 시각 |

선정 견적이 동일 rfq_vendor에 속해야 한다. 품목 분할 선정/복수 PO가 필요할 경우 실제 업무 계약 확인 후 확장한다.

### 7.7 `erp_txn`

ERP의 발주/입고/검수/반품 등의 원천 이벤트.

| 컬럼 | PostgreSQL 자료형 | NULL | 키 / 기본값 | 의미 |
|---|---|:---:|---|---|
| txn_id | UUID | N | PK, gen_random_uuid() | 거래 이벤트 ID |
| vendor_id | TEXT | N | FK vendor | 기존 업체 ID |
| erp_system_id | TEXT | N | — | ERP 시스템 식별자 |
| erp_vendor_code | TEXT | Y | — | ERP 거래처 코드 |
| external_record_id | TEXT | N | — | 원천 이벤트 ID |
| po_no | TEXT | Y | — | 발주번호 |
| line_no | TEXT (가정) | Y | — | 원천 발주 품목 줄 번호 |
| receipt_id | TEXT | Y | — | 입고 식별자 |
| record_type | TEXT | N | — | ORDER/RECEIPT/QUALITY/RETURN/CANCEL 등 |
| raw_name | TEXT | Y | — | 원문 품목명 |
| term_id | TEXT | Y | FK term | 표준 품목 |
| specs | JSONB | N | 빈 규격 구조 | 규격 |
| qty | NUMERIC | Y | — | 수량 |
| qty_unit | TEXT | Y | — | 수량 단위 |
| unit_price | NUMERIC | Y | — | 단가 |
| currency | TEXT | Y | — | 통화 |
| promised_date | DATE | Y | — | 약정일 |
| event_date | DATE | Y | — | 원천 이벤트 일자 |
| inspected_qty | NUMERIC | Y | — | 검수 수량 |
| defect_qty | NUMERIC | Y | — | 불량 수량 |
| returned_qty | NUMERIC | Y | — | 반품 수량 |
| fetched_at | TIMESTAMPTZ | N | — | 수집 시각 |
| raw_doc_id | UUID | Y | FK raw_doc | 원천 자료 |

원천 키와 변경 버전의 구체적인 UNIQUE 계약은 ERP API 확인 후 정한다. 현재 컬럼으로 원천 버전을 충분히 표현할 수 있는지 확인 필요. 분할 입고와 발주 수량을 중복 합산하지 않는다. 연결이 불명확한 ERP 거래처를 임의로 vendor 생성/병합하지 않는다.

## 8. 적용 전 확인 및 변경분 검증

### 8.1. 조사 시점 데이터 현황 (2026-12-08, 마이그레이션 전)

| 대상 | 조사 결과 |
|---|---:|
| item | 2,417,356행 |
| vendor_meta | 10,921,357행 |
| evidence | 5,748,550행 |
| item_evidence | 2,443,107행 |
| meta_evidence | 10,923,778행 |
| search_log | 247,831행 |
| meta_def | 54행 (최신 52: active 47, draft 5) |

- item_id가 연결된 메타 관측 1,693,440건: registered_supply_product 1,528,004건, product_certification 165,436건. subject_ref 사용 9,386,549건. 따라서 적용 대상과 품목 연결을 유지한다.
- evidence 기준일 349,968건, 동일 문서의 근거 간 권한 JSON 차이 3,981개 문서: 기존 필드 유지. 실제 법적 권한 차이를 입증한 것은 아니다.
- item.specs.attributes에 원소가 있는 행 0건. 기본 빈 규격 객체 2,047,355건. 나머지는 원문 규격·모델 등 추가 키가 존재할 수 있으나 구조화 규격 비교 가능성을 의미하지 않는다. 두 근거 연결 테이블의 경로는 모두 `/`이다.
- item/vendor_meta의 origin_system은 전부 CENTRAL, 삭제할 요청 계기 ID는 모두 NULL. next_refresh_at의 이전 expires_at은 모두 NULL이었다. 최신 병합 결과에 변경이 있다면 삭제 전 확인한다.
- C 크롤링 원문 후속 작업이 조사 당시 진행 중이었다. 위 통계는 최종 커버리지나 최종 인계 검증 수치가 아니다.

### 8.2. 마이그레이션 요구사항

1. 최종 병합 완료와 기준 스냅샷을 확인하고 별도 백업을 보존한다. 명세 변경과 실제 DB 적용 시점을 팀원과 합의한다.
2. RENAME으로 기존 PK/FK 값과 관계를 보존한다. 기존 제약·인덱스·뷰·쿼리·seed·적재 코드·Entity/DTO/Agent Tool 계약을 대조한다. 원천 CSV, stage/recovery 및 기존 JSON 추적 키는 중앙 스키마 명칭과 구분한다. 역사 스냅샷은 그대로 보관한다.
3. 삭제 전 evaluation_items의 전체 매핑과 삭제 컬럼 실제 값을 보존한다. 기존 origin_system 동치 CHECK를 제거하되 access_scope 권한 정책은 유지한다. 신규 unresolved_targets는 기존 행 SQL NULL이며 target/target_scope 원값을 그대로 유지한다.
4. acceptance_rule JSON 키 변경은 역사 버전까지 적용하고 의미·값을 유지한다. 배열 제약은 기존 seed 값 검사 후 적용. term_spec.role의 DEFAULT 추가로 기존 역할값을 일괄 수정하지 않는다.
5. 변경 전후 테이블 행 수, 기존 ID/참조, 유지 컬럼 값, 삭제 필드 보존, 제약/기본값 및 대표 서비스 쿼리를 대조한다. 기존 적재 스크립트 재실행 안전성을 확인한다. 전체 원천 재수집·전수 의미 검증은 제외한다.
6. 실제 최신 pg_dump --schema-only와 seed를 이 목표 명세에 대조하고, 차이 및 미구현 사항을 기록한 뒤 인계한다. 거래 영역 7개 및 PR/RFI/RFQ 인터페이스는 별도 업무 담당자와 확정한다.

이 문서는 목표 설계 명세이다. 실제 DB 수정·코드 실행·마이그레이션 검증은 수행하지 않았다.
