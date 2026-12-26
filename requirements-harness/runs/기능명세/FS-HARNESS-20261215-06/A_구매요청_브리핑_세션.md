# A 담당 작성지시서 · 구매요청·브리핑·세션

**제출할 결과물**은 본인 담당 기능의 명세 초안 한 부다. 기존 기능 ID 18개를 기준으로 아래 PO 59행의 수용 조건을 추적한다. 구매요청의 품목행별 등록·변경 사실을 B와 C가 구분할 수 있고, 사용자는 현재 권한과 보존기간에 맞춰 과거 대화와 구매 근거를 찾을 수 있다.

**이미 초안을 작성한 경우** · 이전 지시서로 완성한 초안은 그대로 제출한다. 작성 중이면 같은 파일에서 남은 담당 기능만 마무리한다. 이전 배포본이나 초안 끝에 적힌 팀원 간 검토 배정은 이번 절차에서 제외한다.

**시작점** · 기존 초안은 아래 사례를 설명하는 절과 검수 사례부터 찾는다. 빈 분기만 보완한다. 처음 쓰는 경우에는 다음 순서로 작성한다. INT-05로 시작한다. PR-07·08·10을 참조하고, 같은 제출의 두 행 중 하나만 ERP 원본과 대응할 때 요청자가 보는 상태, 보존할 행 근거, B가 받는 완료 사건 수를 적는다. 두 번째 행까지 확인된 경우와 대조한다.

[공유 PO 요구사항명세서](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401) · [기능명세 이관표](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431) · [기존 기능명세 v0.4](../../../sources/벤핏_기능_명세서_v0.4_공유용.xlsx)

## 담당 기능과 작성 범위

한 기능에는 본문 한 곳을 둔다. 화면·데이터·운영 조건은 그 동작을 소유한 기능에 연결한다. 아래 기능명은 구판의 위치를 찾기 위한 표기이며, 현재 동작은 PO 본문·수용 조건과 이관표의 추가·정정 열을 따른다.

| 단독 작성할 기능 ID | v0.4 기능명 | 기능명세 행 | 관련 PO 행 수(참조 포함) |
|---|---|---:|---:|
| SYS-01 | 입력 라우팅과 이벤트 연결 | 6 | 5 |
| SYS-02 | 인증·권한·재개 | 8 | 14 |
| SYS-03 | 실행 멱등성과 감사 | 10 | 4 |
| SYS-07 | 구매 담당자 채팅 의도 판단 | 18 | 5 |
| SYS-08 | 응답 시간 측정 | 20 | 2 |
| SYS-10 | LLM 장애 3단계 전환 | 23 | 3 |
| SYS-11 | 세션·턴 추적과 관측 | 25 | 8 |
| SYS-12 | LLM 전달 항목 제한과 처리 리전 | 26 | 4 |
| INT-01 | 자연어 추출과 접수 초안 | 36 | 5 |
| INT-02 | ERP 표준 품목 조회 | 38 | 3 |
| INT-03 | 수량 환산·긴급 조건 확인 | 40 | 3 |
| INT-04 | 등록 전 초안 수정·취소 | 42 | 4 |
| INT-05 | ERP 등록과 결과 확정 | 44 | 9 |
| INT-06 | 내 구매요청 상태 | 46 | 6 |
| BRF-01 | 새 PR 알림과 업무 목록 | 48 | 8 |
| BRF-02 | PR 상세와 업무 진입 | 50 | 7 |
| OPS-03 | 업무 기록과 원본 추적 | 101 | 20 |
| OPS-07 | 코드형 인프라 설치 | 109 | 3 |

## 다른 담당자의 산출물을 기다리지 않고 시작하는 방법

아래 입력·출력은 기능 초안 작성에 사용하는 업무 조건이다. 예시값으로 정상·보류·실패 사례를 작성한다. 상대의 API 필드명·상태 코드가 정해져야 하는 부분은 논리적 의미와 확인할 항목을 적어 두고 통합 시 대조한다.

| 접점 | 접점 설명 주작성자 | 작성에 사용할 입력·출력·보류 조건 | PO 근거 |
|---|:---:|---|---|
| 등록 완료 및 중복 통지 | A | A가 등록을 확인한 고객사·PR·품목행·버전을 전달한다. B는 품목행별 계약 확인부터 시작한다. 동일 사건 재전달 시 기존 실행을 사용한다. | PR-10, COM-02, COM-06, SUP-12 |
| 등록 후 변경·삭제 | A | A가 변경된 PR과 영향 행·버전을 특정한다. B는 해당 행의 미발송 초안과 발송 이력을 구분한다. C는 변경 전 승인본에 따른 신규 쓰기를 보류하고 이미 시작한 호출은 결과를 확인한다. | PR-12, RFQ-02, RFQ-12, COM-09 |
| 권한, 승인과 외부 처리 결과 | C | 인증 주체·현재 권한의 기준은 A의 SYS-02를 참조한다. 실행 전 승인 내용·버전 대조와 응답 유실 시 조회·재시도 판단은 C가 SYS-05·SYS-04에 작성한다. A의 PR 등록과 B의 메일은 각 외부 요청을 식별하는 값과 사용자에게 보이는 상태를 작성한다. | COM-03, COM-08, COM-09, PR-08, RFQ-05, ERP-06 |
| ERP 조회와 등록 | C | C가 OPS-01에 고객사별 ERP 연결·결과 계약을 작성한다. A는 품목 조회·PR 등록에 필요한 입력·업무 결과를, B는 거래·계약 조회에 필요한 입력·업무 결과를 각 담당 기능에 작성한다. 실제 제공 여부가 불명인 응답은 검증 전제로 남긴다. | OPS-01, OPS-05, OPS-06, OPS-08, OPS-10 |
| 기록 보존과 조회 | A | A가 구매 결정에 필요한 업무 기록·대화 맥락, 일반 대화·초안, 운영 로그의 보존 기준을 작성한다. B는 회신 원본·귀속, C는 견적 버전·승인·ERP 결과를 업무 기록과 연결하는 조건을 각자의 기능에 쓴다. | COM-11, DB-07, DB-08, DB-09, TMP-10-OPEN22-D-06 |

## 제출본에 쓸 항목

기능별로 목적과 상위 PO ID, 시작 주체·사건, 선행 조건과 입력, 처리와 검증, 출력·상태, 권한·승인, 실패·재개, 관련 인터페이스, 확인 사례를 기록한다. 공통 규칙은 담당 기능 ID를 인용하고 이 기능에 적용할 값과 결과를 적는다.

**결정 대기 사항** · 세션 보존 유형은 현재 사용자 채택 기준을 적용한다. 실제 고객사별 기간·기산점·파기 예외 및 ERP 등록 결과를 확인할 식별자는 해당 분기에 확인 사항으로 표시한다. 미정인 분기는 두 선택이 실제 결과를 어떻게 바꾸는지 표시하고, 그 앞뒤의 확정 동작은 작성한다.

**완료 확인**

- 아래 주담당 행마다 그 수용 조건을 다룬 본인 기능과 검수 사례를 찾을 수 있다. 운영 설계 및 PO의 검토 항목은 관련 기능의 검수 사례로 연결한다.
- 소관 후보 행을 검토해 기존 기능 확장 위치를 적는다. 기존 기능에 맞지 않으면 필요한 추가 기능과 근거를 제안으로 표시한다.
- 다음 사례를 본인의 명세만으로 설명할 수 있다.

1. ERP 응답이 끊겼고 등록 결과가 불명이다 → 기존 요청을 조회할 때까지 중복 등록과 추천 시작을 보류한다.
2. 두 품목행 중 한 행만 변경됐다 → 변경 행·버전을 식별해 전달하고 다른 독립 행의 진행 상태를 유지한다.
3. 일반 채팅 보존기간이 끝났고 납기 변경의 구매 증빙은 보존기간 안이다 → 권한 있는 담당자가 그 결정과 필요한 맥락을 구매 기록에서 확인할 수 있다.

## 담당자가 다음 단계로 넘길 설계 근거

**논리 ERD** · 요청자 대화와 초안 버전, 초안 행, 제출, ERP 원본 행, 완료 사건과 소비 결과를 연결한다. 대화가 만료된 뒤에도 업무 증빙을 열 수 있는 관계를 포함한다.

**API·비기능** · 등록 명령, 기존 제출의 결과 조회, 완료·행 변경 통지를 나눈다. 동일 제출의 응답 유실과 재전달을 대입해 B가 받는 행·버전, 요청자에게 공개되는 번호, 권한 철회 시의 결과를 명시한다.

**WBS 인계** · 초안·등록 처리, 고객사 ERP 어댑터 계약 검수(C), 알림·계약 확인 접점(B), 세션·증빙 보존을 구분한다. P17의 두 행 중 한 행만 변경된 사례로 선행 조건과 완료 증거를 남긴다.

[DB v4.4 목표 명세](../../../sources/벤핏_DB_통합_명세_v4.4.md) · [공통 작성 지시문](../../../prompts/기능명세_작성.md)

**예외 처리 검수** · INT-05에서 ERP 명시 거절, 응답 유실, 완료 통지 실패를 같은 제출 키로 비교한다. 요청자 상태, 보존된 원본 행, B 통지 횟수와 재개 주체를 표시한다. 기존 초안에서 이 조건을 다룬 경우 해당 절과 검수 사례를 인용한다.

## 기능명세 작성 지시문

담당 기능의 초안을 작성한다. 개발자가 어떤 입력에서 무엇을 처리할지, QA가 그 결과를 어떻게 판정할지 같은 문서에서 찾을 수 있어야 한다. 기능별로 한 곳에 본문을 두고, 담당자별 지시서의 기능 소유권과 업무 접점을 따른다.

### 1. 같은 요구사항의 두 기록을 함께 읽는다

[PO 요구사항명세서](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401)에서 목적·필수 수용 조건·예시·미정 사항과 확정 전 확인 범위를 읽는다. 목적·범위·필수 수용 조건·채택된 정책은 PO ID와 해당 조건을 가리키는 짧은 말로 참조한다. 하나의 조건을 여러 기능이 나누어 맡으면 이 기능이 결과를 보장하는 지점을 적는다. 이어서 [기능명세 이관](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431)에서 같은 **요구사항 ID**를 찾아 연관 **기능 ID**, 기존 v0.4 내용, 추가·정정할 내용, 추가로 정할 내용을 대조한다. 두 탭의 행 번호나 같은 모양의 기능 ID를 연결 키로 쓰면 잘못된 항목을 읽을 수 있다.

- 기존 상세는 현재 수용 조건과 양립하는 부분을 재사용한다. 추가·정정 사항은 해당 기능의 입력·처리·결과·검수 중 적용할 자리에 쓴다. 중요한 기술 선택은 이관 셀의 결정 근거와 후속 변경을 확인한다.
- 팀 결정, 사용자 채택 작업 전제, 설계 재량, 고객사 연동 확인을 구분한다. 전제를 적용한 문장은 그 지위를 표시한다. 실제 사용자 결과가 갈리는 새 쟁점은 두 결과가 갈리는 사례로 바로 묻는다. 이미 미정으로 답한 분기는 보류 범위와 결정 주체를 쓰고 나머지를 작성한다.
- 기능 연결이 ‘소관 후보’이거나 두 자료가 충돌하면 어느 행의 어느 조건이 문제인지 추적표에 남긴다. 기존 기능 확장이나 신규 기능은 근거와 함께 제안한다. 최신 두 탭에 접근하면 기준 일시·변경 여부를 확인한다. 접근이 어려우면 담당자 파일에 수록된 날짜의 본문을 사용하고 그 기준일을 표시한다.

### 2. 기능당 한 묶음으로 작성한다

아래 양식은 기존 v0.4의 기능 ID·요구사항 ID·기능 설명·사전 조건·입력 항목과 조건·처리 결과·예외 처리에 대응한다. 관련 화면·우선순위는 근거가 있는 값을 계승한다. 화면·DB·운영·비기능 요구는 해당 기능의 동작, 품질 조건 또는 검수 근거에 연결한다.

| 작성 항목 | 기능 초안에 적을 내용 |
|---|---|
| 기능 ID · 이름 · 상위 요구사항 ID | 담당 기능과 출처 PO ID를 구분하고 업무 목적을 한 문장으로 쓴다. |
| 시작 주체·사건 · 사전 조건 | 사람 또는 서비스, 시작 시점, 대상 단위와 현재 상태를 적는다. 권한·승인이 결과를 바꾸면 확인 시점과 대상을 적는다. |
| 입력 · 판정 · 처리 | 어떤 값과 근거가 필요하고 어떤 조건에서 어느 처리를 선택하는지 순서대로 쓴다. 세부 구현은 실제 제약 또는 설계 결정의 근거가 있을 때 구체화한다. |
| 출력 · 상태 · 다음 기능 | 사용자에게 보이는 결과, 후속 기능이 받는 값·상태, 확인 가능한 이력을 적는다. 다른 담당자가 소유한 동작은 기능 ID와 전달 조건으로 연결한다. |
| 예외 · 보류 · 재개 | 해당되는 경우 실패한 값·업체·품목행·버전 중 무엇이 멈추고 무엇이 계속되는지 쓴다. 외부 처리 여부가 불명인 경우, 중복 요청과 재개에 필요한 확인을 현행 근거로 적는다. |
| 검수 사례 · 미정 분기 | ‘주어진 입력과 상태 → 사건 → 관찰할 결과’로 쓴다. PO 조건이 적용되는 실제 입력을 택한다. 조건 하나를 바꿨을 때 응답·저장·후속 실행 중 무엇이 달라지는지 확인한다. 예시값은 사례에 둔다. 미정 분기에는 가능한 결과와 확인할 근거를 붙인다. |

#### 예외 처리 작성과 검수

기능 본문에서 예외가 발생한 **대상과 시점**을 특정한다. 현재 PO·이관 조건과 양립하는 v0.4의 예외를 재사용한다. 기존 표나 검수 사례가 아래 질문에 답하면 그 위치를 참조하고 빠진 내용만 채운다.

| 발생 조건·판정 근거 | 사용자 또는 호출자가 받는 결과 | 보존·중단 범위 | 재개 주체·조건과 검수 근거 |
|---|---|---|---|
| 어느 입력·권한·버전·외부 응답에서 분기가 갈리는가? | 화면 안내, 허용되는 다음 행동 또는 내부 처리 결과는 무엇인가? | 어떤 행·버전·성공 이력이 남고, 어떤 후속 조회·쓰기·알림이 보류되는가? | 누가 무엇을 확인하면 어디부터 재개하는가? 재시도할 수 없는 경우의 종료 또는 확인 경로와 PO 검수 사례를 적는다. |

예를 들어 INT-05에서 ERP가 명시적으로 거절하면 사유와 정정할 초안을 보여 준다. 전송 후 응답만 끊기면 같은 제출을 확인 대기로 보존하고 기존 참조로 결과부터 조회한다. 유사한 PR만 발견된 동안에는 완료 통지와 추가 등록이 각각 0건이어야 한다(PR-08). 해당되는 기능에서는 정상 무결과와 조회 실패, 일부 대상 성공과 외부 처리 여부 불명을 구별한다. 예외의 업무 상태·보존 기록·재개 조건은 §5의 논리 ERD, API 응답·이벤트 및 WBS 완료 사례에도 같은 의미로 연결한다. 미확정 고객사 오류 코드·재시도 횟수·대기 시간은 도입 근거가 확인될 때 정한다.

### 3. 적용 예시 — 일반 질문의 라우팅

**PO COM-01 → 기능 SYS-01·SYS-07**. 이 두 기능에 걸친 한 분기의 작성 예다. 제출본에서는 담당자 표에 따라 라우팅과 구매 담당자의 업무 의도 판별을 각 소유 기능에 배치한다.

- **입력과 판정** · 사용자가 “PR이 뭐예요?”라고 묻고 앞선 대화에도 특정 PR의 조회 요청이 없다. 일반 개념 질문으로 분류한다.
- **처리 결과와 검수** · 구매요청의 의미를 설명한다. 이 요청에서 구매 업무 도구 호출과 구매 업무 저장소 조회가 각각 0건인지 확인한다. “이 PR은 어디까지 진행됐나요?”라면 권한 있는 대상과 업무 단계로 연결하는 분기를 검수한다.
- **구판과 미정 분기** · v0.4의 ‘일반 질문은 무도구 응답’ 중 구매 업무 접근 제한은 현행 기준에 반영한다. 비업무용 도구 허용과 혼합 요청의 접수 결과는 팀 확인 대상으로 남긴다. 의도 판별 알고리즘과 에이전트 호출 필요성은 설계에서 다룬다.

### 4. 제출 전 양방향으로 확인한다

1. 담당 PO의 각 필수 조건에서 아래 추적표를 따라 본문과 검수 사례를 찾는다. 이미 대응하는 행은 재사용한다. 한 PO가 여러 기능에 걸치면 각 기능이 보장하는 부분을 적는다. 공통 정책은 주관 기능을 참조하고 여기에서 달라지는 입력·결과를 명시한다.
2. 반대로 각 기능의 분기·수치·금지 조건에서 출처를 찾는다. 구판이나 예시에서만 가져온 제약, 합의된 기술 조건의 누락, 본문에는 없는 미정 사항의 확정을 바로잡는다.
3. 담당 접점의 대표 흐름에 실제 예시 입력을 대입한다. 독자는 정상 결과와 적용되는 부분 실패·재개를 본문에서 예측할 수 있어야 한다. 상대 담당자는 같은 입력과 결과를 자기 기능에서 이어받을 수 있어야 한다.
4. 초안과 추적표, 미정 분기를 한 문서로 제출한다. A·B·C는 각자 담당 초안을 제출한다. 세 초안을 기능 ID 기준으로 합친 뒤 통합본에서 PO 대응, 기능 간 입출력, 계약·경쟁 경로의 예외와 재개를 검수한다. 발견한 누락·충돌을 통합본에 수정하고 해당 사례를 다시 확인한 뒤 최종 기능명세서를 확정한다. 이전 지시서로 완성한 초안은 그대로 제출한다. 작성 중이면 같은 파일에서 남은 담당 기능만 마무리한다. 이전 배포본이나 초안 끝에 적힌 팀원 간 검토 배정은 이번 절차에서 제외한다. 문서 검수와 실제 고객사 시스템 실증은 각각의 근거를 기록한다.

| PO ID · 필수 조건 | 담당 기능 ID · 본문 위치 | 이관 상세의 반영 위치 또는 처리 근거 | 검수 사례 · 남은 확인 |
|---|---|---|---|
| PO ID와 조건을 식별할 짧은 표현 | 기능명과 절 | 재사용·정정·설계 재량·결정 대기 중 해당 사항 | 기대 결과 또는 해당 분기의 확인 주체 |

### 5. 논리 ERD와 다음 단계의 API·WBS로 인계한다

수행계획서의 범위와 PO의 수용 조건에서 출발한다. **현재 단계**의 결과는 기능·비기능 동작과 그 동작을 설명하는 논리 ERD다. **다음 단계**에서는 같은 기능 ID와 검수 사례를 기준으로 API 명세·상세 ERD·WBS를 작성한다. 담당 기능별로 아래 근거를 채우고, 여러 기능이 공유하는 기록·연산은 한 곳에서 정의해 참조한다.

| 인계 항목 | 이번 초안에서 답할 질문 | 제출 형태 |
|---|---|---|
| 논리 데이터 | 무엇이 한 건인가? 어느 고객사·원천의 어떤 키로 식별하는가? 필수 속성, 연결 대상, 양 끝의 최소·최대 개수는 무엇인가? 어느 사건에서 생성·조회·변경되며 어떤 버전·증빙을 보존하는가? | 주요 관계를 그린 ERD와 엔터티·관계 설명. v0.4 ‘논리 데이터 모델’ 및 DB v4.4와 대조하여 재사용·확장·외부 참조를 표시한다. 권한 원천과 운영 기록 등 업무 DB 밖 경계를 적는다. |
| API·이벤트 | 누가 누구에게 어떤 연산을 요청하는가? 필수 입력과 조건부 입력, 정상·대기·거절·부분 성공 결과의 반환값, 권한, 중복 키, 재시도 가능한 시점과 외부 효과는 무엇인가? | 조회·명령·이벤트를 연산별로 나눈 표. 사용자 호출·내부 처리·외부 어댑터·비동기 통지를 구별한다. 외부 계약의 미확인 필드는 확인 주체와 대체 동작을 적는다. |
| 비기능 조건 | 어느 연산·저장 경계에서 권한·격리·보존·성능·관측·복구 조건을 확인하는가? 실패하면 무엇이 멈추는가? | PO와 기능 ID, 관찰 지점·측정 구간·기대 결과. 근거가 있는 목표와 실측 후 정할 목표를 구분한다. |
| WBS 인계 | 어떤 결과물을 구현·연동·검증해야 한 단위가 끝나는가? 선행 산출물, 상대 담당자의 접점, 병렬로 가능한 작업과 외부 확인이 필요한 작업은 무엇인가? | 작업 단위별 기능·연산·데이터, 선행 작업, 산출물, 완료를 판정할 검수 사례. 일정·공수·실명은 팀이 배정할 때 정한다. |

**제출 전 확인** · 담당 기능 각각에서 관련 데이터, 연산, 작업 단위, PO 검수까지 따라간다. 읽기만 하는 기능은 읽는 기록과 무변경 조건을, 배포·측정·내부 판정은 실행 주체와 운영 증거를 적는다. 대표 정상 사례와 부분 실패 또는 재전달 사례에 같은 예시 식별자를 넣어 ERD의 행 수·버전, 응답의 상태·필드, 후속 실행 횟수, WBS의 완료 증거가 서로 맞는지 대조한다. 물리 컬럼명·인덱스·HTTP 경로·상태 코드는 다음 단계에서 결정할 수 있다.

#### 본문과 인계 자료에 둘 내용

기능 본문에는 시작 주체, 업무 입력, 판정 조건, 정상·예외 결과와 사용자가 확인할 수 있는 차이를 쓴다. 각 결과에서 간단한 검수 기준을 찾을 수 있게 한다. 아래 자료는 기존 절·탭·파일을 사용하고 기능 ID와 해당 사례로 연결한다. 이미 작성한 초안은 통합할 때 필요한 상세만 옮긴다.

| 둘 곳 | 남길 내용 | 이전 검토본 조회 사례 |
|---|---|---|
| 기능 본문 | 사용자 행동, 업무 규칙, 보이는 결과와 금지되는 효과 | 이전 검토본을 열면 그때의 견적·계약 근거와 대기 사유를 볼 수 있다. |
| API 명세 인계 | 연산별 호출자, 요청·응답 후보, 오류·중복·재시도 계약. 필드명·자료형·경로·상태 코드가 제안이면 표시 | 검토 묶음과 버전을 식별하는 조회 입력 후보 및 권한 거절 응답 |
| 논리 ERD · 상세 ERD 인계 | 이번 단계에서 식별 단위, 관계·다중성, 버전·이력 보존을 설명한다. 물리 키·컬럼·인덱스 선택은 상세 설계로 인계 | 검토 버전과 품목행을 연결하고, 행에서 당시 견적 버전 또는 계약 근거를 참조한다. |
| QA 테스트 자료 | 재현할 데이터·선행 상태, 사건, 관찰값과 통과 조건. 대표 정상·실패·재개 사례를 적는다. 실제 실행 결과는 시험 후 기록한다. | 같은 행의 과거·현재 버전을 열어 각 버전의 당시 근거가 보이는지 비교한다. |
| 비기능명세 | PO 목표와 적용 기능을 참조하고 측정 경계·조건·기대 결과 또는 확인할 근거를 적는다. 미정 수치는 확인 대상으로 둔다. | 권한 철회 뒤 과거 검토본과 근거가 노출되는지 확인한다. |
| WBS 인계 | 구현·연동·검증 작업, 의존성, 작업 완료를 판단할 사례 참조 | 버전별 저장·조회 구현 후 위 QA 사례로 완료 판단 |

#### 이미 작성한 초안 이어서 보완하기

기존 초안·추적표·검수 사례가 있으면 그 판을 입력으로 삼는다. 먼저 기능 ID별로 위 네 항목을 훑고 이미 있는 내용에는 본문 위치만 연결한다. 같은 입력을 주었을 때 두 사람이 서로 다른 결과를 예상할 수 있는 곳을 보완한다. 예를 들어 제출·조회가 한 줄에 묶여 조회로도 쓰기가 가능한지 모호하면 연산을 나누고 각각의 외부 효과를 명시한다. 본문과 검수 사례에서 이미 결과가 정해지는 항목은 그대로 인용한다. 선행판과 같은 PO·이관 행은 기존 대응을 재사용하고 정책·연동 조건이 바뀐 행만 원문을 다시 대조한다. 기존 초안의 형식을 일괄 변환하거나 완료한 도출을 재실행할 필요가 없다. 제출 시 보충한 기능·관계·연산·작업과 재검수한 사례를 적는다.

팀원용 요청 예시 · “기존 초안·추적표에서 §2의 예외 처리와 §5의 설계 인계 근거를 찾아 연결하고, 빠진 부분과 변경된 접점만 보완·검수해줘.”

## 주담당 요구사항

이 표의 각 요구사항은 이 담당자가 수용 조건의 반영 위치를 추적한다. 여러 사람의 기능에 걸친 행에서는 자기 기능 쪽의 동작을 작성하고 상대 기능은 참조한다.

| 주담당 PO ID | 요구사항명 | 본인이 작성할 기능 | 상대 기능 참조 | 이관 근거 |
|---|---|---|---|---|
| [COM-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B3) | 대화 요청의 구분 | SYS-01, SYS-07 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D3:G3) |
| [COM-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B4) | 업무 사건에 따른 시작과 재개 | SYS-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D4:G4) |
| [COM-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B5) | 고객사 인증과 업무 권한 | SYS-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D5:G5) |
| [COM-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B6) | 세션 만료 후 업무 재개 | SYS-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D6:G6) |
| [COM-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B7) | 작업 대상 확인과 선행 결과 | SYS-07 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D7:G7) |
| [COM-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B8) | 동일 업무의 중복 실행 방지 | SYS-03 | SUP-05(B) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D8:G8) |
| [COM-11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B13) | 업무 이력과 고객사 데이터 보호 | SYS-03, SYS-11, SYS-12, OPS-03 | SYS-06(C), OPS-05(C) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D13:G13) |
| [PR-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B21) | 구매요청 조건 추출 및 확인 | INT-01 | DAT-03(B) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D21:G21) |
| [PR-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B22) | ERP 품목 식별 | INT-02 | DAT-03(B) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D22:G22) |
| [PR-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B23) | 구매요청 수량 및 단위 확인 | INT-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D23:G23) |
| [PR-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B24) | 구매요청 초안 수정 및 재개 | INT-01, INT-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D24:G24) |
| [PR-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B25) | 등록 전 구매요청 취소 | INT-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D25:G25) |
| [PR-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B26) | ERP 구매요청 등록 | INT-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D26:G26) |
| [PR-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B27) | 구매요청 오류 및 등록 결과 처리 | INT-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D27:G27) |
| [PR-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B28) | 구매요청 등록 완료 및 후속 업무 연결 | INT-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D28:G28) |
| [PR-11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B29) | 요청자 상태 조회 | INT-06 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D29:G29) |
| [PR-12](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B30) | 등록 이후 구매요청 변경·삭제 대응 | BRF-02 | RFQ-01(B) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D30:G30) |
| [BRF-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B31) | 신규 구매요청 알림 | BRF-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D31:G31) |
| [BRF-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B32) | 구매 업무 브리핑 | SYS-07, BRF-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D32:G32) |
| [BRF-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B33) | 구매요청 상세 및 진행 상태 조회 | BRF-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D33:G33) |
| [BRF-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B34) | 구매 업무 실행 연결 | SYS-02, SYS-07, BRF-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D34:G34) |
| [BRF-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B35) | 브리핑 부분 실패 | BRF-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D35:G35) |
| [TMP-10-OPEN22-D-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B82) | 세션 및 대화 이력 저장 | INT-01, SYS-11, OPS-03 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D82:G82) |
| [TMP-10-OPEN22-D-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B83) | 과거 세션 조건 검색 및 목록 조회 | INT-06, BRF-01 | DAT-03(B) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D83:G83) |
| [TMP-10-OPEN22-D-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B84) | 과거 세션 상세 및 관련 업무 기록 조회 | OPS-03 | OPS-01(C), OPS-02(B) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D84:G84) |
| [TMP-10-OPEN22-D-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B85) | 세션과 구매 업무의 참조 및 시점 구분 | OPS-03, BRF-02 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D85:G85) |
| [TMP-10-OPEN22-D-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B86) | 세션 검색 및 열람 권한 | SYS-02, OPS-03 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D86:G86) |
| [TMP-10-OPEN22-D-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B87) | 세션 및 업무 기록 보존 | OPS-03, SYS-11 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D87:G87) |
| [TMP-10-OPEN22-D-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B88) | 세션 조회와 업무 실행 분리 및 이어쓰기 | SYS-01, SYS-02 | SYS-05(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D88:G88) |
| [TMP-10-OPEN22-D-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B89) | 세션 조회 실패 및 재조회 처리 | SYS-02, SYS-11 | SYS-04(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D89:G89) |
| [TMP-11D-UI-D-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B90) | 요청자 채팅과 초안 확인 | INT-01, INT-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D90:G90) |
| [TMP-11D-UI-D-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B91) | 요청자 PR 확인 | INT-05, INT-06 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D91:G91) |
| [TMP-11D-UI-D-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B92) | 구매 업무 목록과 상세 조회 | SYS-07, BRF-01, BRF-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D92:G92) |
| [TMP-11D-UI-D-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B97) | 권한·부분 실패 및 외부 실행의 공통 화면 조건 | SYS-02, SYS-10 | SYS-05(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D97:G97) |
| [TMP-11D-UI-D-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B98) | 세션 목록·당시 기록 열람과 진행 업무 이어쓰기 | INT-06, BRF-02, SYS-02 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D98:G98) |
| [DB-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B99) | 접수 초안과 ERP PR 연결 | INT-01, INT-05, OPS-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D99:G99) |
| [DB-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B100) | 요청값과 ERP 환산값 | INT-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D100:G100) |
| [NFR-D01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B109) | 응답 성능 | SYS-08 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D109:G109) |
| [NFR-D04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B112) | LLM 장애 전환과 업무 복구 | SYS-10, OPS-07 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D112:G112) |
| [NFR-D05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B113) | 관측성과 감사 정보 보호 | SYS-11 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D113:G113) |
| [NFR-D06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B114) | 데이터 처리 리전과 보호 | SYS-12 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D114:G114) |
| [NFR-D07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B115) | 코드형 인프라 | OPS-07 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D115:G115) |
| [NFR-D09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B117) | 시스템 자원 접근 통제 | SYS-02 | SYS-06(C), OPS-01(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D117:G117) |
| [NFR-D10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B118) | 누적 세션 검색·열람의 성능 측정 | SYS-08, SYS-11 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D118:G118) |
| [NFR-D11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B119) | 복원 후 업무 이력과 재개 | OPS-07 | SYS-04(C), DAT-02(B) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D119:G119) |
| [OPS-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B121) | 업무 데이터 식별과 추적 | OPS-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D121:G121) |
| [OPS-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B124) | ERP 품목 조회 계약 | INT-02 | OPS-01(C) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D124:G124) |
| [OPS-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B125) | ERP PR 등록·조회 계약 | INT-05 | OPS-01(C) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D125:G125) |
| [OPS-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B126) | 업무 상태 조회 계약 | INT-06, BRF-01 | OPS-01(C) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D126:G126) |
| [OD-N02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B134) | 자동 업무 기동과 재개 권한 | SYS-01, SYS-02 | SYS-05(C), SYS-06(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D134:G134) |
| [OD-N05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B137) | 감사·모니터링·고객사 격리 | SYS-11, SYS-12, OPS-03 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D137:G137) |
| [OD-N06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B138) | 구매 이력 보존과 현재 권한에 따른 열람 | SYS-02, OPS-03 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D138:G138) |
| [검토-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B139) | 신원 및 ERP 권한 | SYS-02 | OPS-01(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D139:G139) |
| [검토-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B140) | 품목·수량 확인 | INT-02, INT-03 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D140:G140) |
| [검토-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B141) | PR 등록·불명 결과 | INT-04, INT-05 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D141:G141) |
| [검토-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B142) | 등록 사건·후속 전달 | INT-05, SYS-01, BRF-01 | SUP-01(B) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D142:G142) |
| [검토-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B145) | 업무 상태·본인 PR 조회 | INT-06, BRF-01, BRF-02 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D145:G145) |
| [검토-16](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B154) | 고객사 데이터·감사 | SYS-11, SYS-12, OPS-03 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D154:G154) |
| [검토-18](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B156) | 이력의 외부 접근 경계 | SYS-02, OPS-03 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D156:G156) |

## 타 담당 요구사항에서 받아 쓰는 조건

아래 행의 원 규칙은 주담당자가 관리한다. 링크에서 수용 조건을 읽고 오른쪽에 적힌 본인 기능의 입력 또는 결과에 반영한다.

| 참조 PO ID | 요구사항명 | 원 규칙 담당 | 본인 기능 |
|---|---|:---:|---|
| [DB-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B101) | 업체 증빙과 적용 범위 | B | OPS-03 |
| [DB-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B102) | PR 품목행의 평가 기록 | B | OPS-03 |
| [DB-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B104) | RFQ별 업체 상태 | B | OPS-03 |
| [DB-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B105) | 메일 원본과 회신 식별 | B | OPS-03 |
| [DB-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B106) | 견적 버전과 비교 결과 연결 | C | OPS-03 |
| [DB-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B107) | 승인 당시 내용 보존 | C | OPS-03 |
| [DB-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B108) | 외부 실행 결과 연결 | C | SYS-03, OPS-03 |
| [OD-N03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B135) | 외부 효과 대조 및 중단 작업 복구 | C | OPS-03 |
| [OD-N04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B136) | 모델 장애·수집 한도 및 부분 결과 | C | SYS-10 |
| [검토-14](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B152) | 서비스 계정·대기 중 쓰기 | C | SYS-02 |
| [검토-20](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B158) | 대상 특정·멱등·부분 복구 | C | SYS-03, INT-05 |

## 담당 범위 원문 사본

2026-12-15 조회한 공유 두 탭의 같은 ID를 짝지었다. 주담당과 타 담당 참조 행을 모두 수록했다. 셀 메모의 결정 원문과 이후 변경은 해당 공유 시트에서 확인한다.

### COM-01 · 대화 요청의 구분

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 대화 맥락에서 일반 질문, 요청 부서의 구매 접수, 구매 담당자의 업무 요청을 구분한다. 업무 요청은 해당 사용자가 수행할 수 있는 대상과 단계에 연결한다.
- 필수 수용 조건 · 일반 질문에 답할 때 구매 업무 도구를 호출하거나 구매 업무 저장소를 조회하지 않는다. 구매 접수는 외부 구매 부품·자재를 대상으로 하며 유지보수용 부품·소모품·대체품을 포함한다. 설비·자산 도입, 도면 기반 주문제작, 외주 가공·용역, 위탁 재고·사업장 간 재고 이전은 이 접수 범위 밖이다.
- 설명용 예시 · “PR이 뭐예요?”와 “이 PR은 어디까지 진행됐나요?”는 다른 요청이다.
- 미정 사항·작업 전제 · 일반 질문에서 허용할 비업무용 도구와 호출 기준은 팀 미정이다.
- 기능명세 확정 전 확인 범위 · [제품] 비업무용 호출과 혼합 요청의 접수 결과만 확인. 부품 접수·용역 제외와 최종 확인 전 등록 금지는 적용한다.
- 연관 기능 ID · SYS-01, SYS-07

**기능명세 이관**

- 연관 기능 ID · SYS-01, SYS-07
- 기존 기능명세 v0.4에 있는 내용 · SYS-01·07에 역할별 경로와 일반 질문의 무도구 응답이 있다.
- 추가·정정할 내용 · 권한 있는 업무 조회와 일반 정보용 도구를 구분해 허용 범위와 비용을 검토한다.
- 추가로 정할 내용 · 의도 판별 방식과 에이전트 호출 필요성을 설계한다.
- 기존 기능명세 위치 · SYS-01 · 입력 라우팅과 이벤트 연결 (6행)
  SYS-07 · 구매 담당자 채팅 의도 판단 (18행)
- 기존 추적표 행 · 5

### COM-02 · 업무 사건에 따른 시작과 재개

**PO 요구사항명세서**

- PO 요구사항 · 업무 사건에 따른 시작과 재개
- 필수 수용 조건 · COM-03에 따라 출처·고객사·서비스 권한을 확인한 사건만 연결한다. 등록 완료 사건은 PR-10의 담당자 알림과 품목행별 거래·계약 확인, 변경·삭제 사건은 PR-12, 메일 회신과 일일 확인은 각각 RFQ-06과 RFQ-09로 연결한다. 재전달은 COM-06의 기존 실행으로 연결하고 COM-09의 승인이 필요한 단계는 자동으로 넘기지 않는다.
- 연관 기능 ID · SYS-01

**기능명세 이관**

- 연관 기능 ID · SYS-01
- 기존 기능명세 v0.4에 있는 내용 · SYS-01은 코드 이벤트 연결표와 LLM 미호출을 명시한다.
- 추가·정정할 내용 · 현재의 검증된 출처·고객사·상태와 PR 등록 후 거래·계약 분기를 반영한다.
- 추가로 정할 내용 · 매핑 표나 분기 구조 및 비모델 처리의 보장 방식을 설계한다.
- 기존 기능명세 위치 · SYS-01 · 입력 라우팅과 이벤트 연결 (6행)
- 기존 추적표 행 · 6

### COM-03 · 고객사 인증과 업무 권한

**PO 요구사항명세서**

- PO 요구사항 · 사용자는 고객사 인증기관(IdP)과 직접 연동한 OIDC 통합 로그인으로 접속하고 고객사가 허용한 업무만 수행한다. 벤핏과 ERP는 각자 접근 대상과 현재 권한을 확인한다. 자동 업무도 허용된 서비스 주체의 권한과 승인 조건을 따른다.
- 필수 수용 조건 · 다른 고객사의 데이터, 현재 권한 밖의 도구, 검증되지 않은 사용자·권한 주장은 허용하지 않는다. 사용자 기반 ERP 호출은 벤핏용과 구별된 ERP용 토큰으로 수행한다. 토큰 교환으로 발급한 허용 범위를 벗어나거나 ERP가 자체 권한을 거절하면 조회·실행을 허용하지 않는다. 자동 업무는 검증된 사건·일정·접수된 작업에만 연결한다. 벤핏 운영자의 접근은 중앙 공통 데이터로 제한한다.
- 미정 사항·작업 전제 · Keycloak은 가상 고객사의 인증 서버로 정한 구성이다(DEC-055). 실제 고객사의 토큰 교환 세부 계약·현재 권한 조회와 서비스 인증 지원은 대상별 확인이 필요하다(DEC-057).
- 기능명세 확정 전 확인 범위 · [연동] 토큰 교환, 권한 철회와 거절 응답을 재현하는 고객사별 계약·실증.
- 연관 기능 ID · SYS-02

**기능명세 이관**

- 연관 기능 ID · SYS-02
- 기존 기능명세 v0.4에 있는 내용 · SYS-02는 구판 Cognito와 사번 전달을 전제로 한다.
- 추가·정정할 내용 · 고객사 IdP 직접 OIDC SSO, 벤핏·ERP 토큰 분리와 Token Exchange, 백엔드·ERP의 독립 검증을 현 결정과 대조한다.
- 추가로 정할 내용 · 인증 제품 대체 가능성, 토큰·현재 권한 조회 및 서비스 인증 계약을 확인한다.
- 기존 기능명세 위치 · SYS-02 · 인증·권한·재개 (8행)
- 기존 추적표 행 · 7

### COM-04 · 세션 만료 후 업무 재개

**PO 요구사항명세서**

- PO 요구사항 · 사용자 세션이 만료되면 사용자 권한이 필요한 작업을 멈추고 초안과 버전, 대기 단계를 보존한다. 같은 고객사에서 다시 인증하면 현재 권한·승인·업무 상태가 유효한 단계부터 재개한다.
- 필수 수용 조건 · 허용된 서비스 계정의 독립 백그라운드 작업은 계속할 수 있다. 담당자가 요청한 수집은 적법하게 접수된 건으로 현재 요청자 권한·상태·한도를 확인할 수 있을 때만 계속한다. 대기 중인 외부 쓰기는 COM-09, 이미 시작한 호출은 결과 확인·이력 보존을 따른다.
- 기능명세 확정 전 확인 범위 · [연동] 사용자 요청 수집과 승인 대기 쓰기를 서비스가 이어갈 수 있는 정상 분기의 고객사 검수. 확인 불가 시 보류는 작성 가능하다.
- 연관 기능 ID · SYS-02

**기능명세 이관**

- 연관 기능 ID · SYS-02
- 기존 기능명세 v0.4에 있는 내용 · SYS-02에 재로그인 시 권한·승인·업무 상태 재확인이 있다.
- 추가·정정할 내용 · 사용자 요청 수집 및 승인 대기 쓰기 각각의 계속 조건과 호출 후 대사 경로를 구분한다.
- 추가로 정할 내용 · 고객사별 현재 권한 확인 및 재인증 계약을 설계한다.
- 기존 기능명세 위치 · SYS-02 · 인증·권한·재개 (8행)
- 기존 추적표 행 · 8

### COM-05 · 작업 대상 확인과 선행 결과

**PO 요구사항명세서**

- PO 요구사항 · 요청이 가리키는 업무 대상을 하나로 정할 수 없으면 사용자에게 확인한다. 앞 작업의 결과가 필요한 다음 작업은 그 결과가 업무 기록에 반영된 뒤에 시작한다.
- 필수 수용 조건 · 대상이 여러 개면 임의로 선택해 실행하지 않는다. 선행 결과 반영이 확인되지 않으면 그 결과를 사용하는 작업만 기다린다. 구매요청·업체·초안과 한 번에 승인할 대상 목록은 각각 식별 대상이 될 수 있다.
- 설명용 예시 · 업체 선택이 저장되기 전에 해당 업체의 발송 초안을 만들지 않는다.
- 연관 기능 ID · SYS-07

**기능명세 이관**

- 연관 기능 ID · SYS-07
- 기존 기능명세 v0.4에 있는 내용 · SYS-07은 의도·대상과 상태, 필수 입력 확인을 다룬다.
- 추가·정정할 내용 · 선후 관계별로 반영 완료를 확인할 대상과 재개 지점을 명시한다.
- 추가로 정할 내용 · 데이터베이스나 외부 시스템의 저장 확인 방법을 정한다.
- 기존 기능명세 위치 · SYS-07 · 구매 담당자 채팅 의도 판단 (18행)
- 기존 추적표 행 · 9

### COM-06 · 동일 업무의 중복 실행 방지

**PO 요구사항명세서**

- PO 요구사항 · 동일한 제출이나 승인, 업무 사건이 다시 접수되면 기존 실행 상태 또는 결과를 돌려준다. 사용자가 독립적으로 시작한 업무는 입력 내용이 같아도 새 실행으로 구분한다.
- 필수 수용 조건 · 같은 요청을 다시 처리해 PR이나 메일·ERP 반영을 중복 생성하지 않는다. 무엇이 같은 사건인지는 해당 업무의 기준을 따른다. 별도로 도착한 정정 견적과 이전 원본의 보존은 RFQ-08·QTE-03에서 검수한다.
- 연관 기능 ID · SYS-03, SUP-05

**기능명세 이관**

- 연관 기능 ID · SYS-03, SUP-05
- 기존 기능명세 v0.4에 있는 내용 · SYS-03은 고객사·유형·대상·요청 키를, 기능 SUP-05는 갱신의 재사용을 다룬다.
- 추가·정정할 내용 · 각 업무의 식별 기준, 동일 키의 상이한 내용, 버전이 다른 회신을 구분한다.
- 추가로 정할 내용 · 업무별 중복 식별자와 유효 범위를 설계한다.
- 기존 기능명세 위치 · SYS-03 · 실행 멱등성과 감사 (10행)
  SUP-05 · 업체별 갱신 선점과 관측 공개 (60행)
- 기존 추적표 행 · 10

### COM-11 · 업무 이력과 고객사 데이터 보호

**PO 요구사항명세서**

- PO 요구사항 · 요청·승인·실행의 주체와 대상을 추적할 수 있게 하고 업무 감사 기록과 장애·성능 로그의 접근 범위를 구분한다. 고객사 업무 기록은 공통 업체 데이터와 분리해 보호한다.
- 필수 수용 조건 · 요청자·승인자·실행 서비스·에이전트와 도구 호출 주체, 승인 대상·버전·처리 결과·외부 참조를 추적한다. 도구 입출력과 비용은 목적에 필요한 범위만 기록하며 인증 비밀은 로그에 남기지 않는다. 원문은 보호된 저장소를 참조한다. 고객사 전용 데이터·로그는 중앙으로 보내지 않는다. COM-03의 운영자 접근 범위에서 고객사 업무 기록이 노출되지 않아야 한다. 모델에는 업무에 필요한 최소 정보만 전달한다.
- 기능명세 확정 전 확인 범위 · [운영] 보존 및 파기일·백업 반영의 인수 기준만 확인한다.
- 연관 기능 ID · SYS-03, SYS-06, SYS-11, SYS-12, OPS-03, OPS-05

**기능명세 이관**

- 연관 기능 ID · SYS-03, SYS-06, SYS-11, SYS-12, OPS-03, OPS-05
- 기존 기능명세 v0.4에 있는 내용 · SYS-03·06·11·12, OPS-03·05에 이력과 모델 입력 및 관측 기록이 있다.
- 추가·정정할 내용 · 업무 감사와 운영 로그의 대상·열람자·보존 조건, 마스킹·삭제와 위변조 방지를 상세화한다.
- 추가로 정할 내용 · 필드별 보존 기간과 고객사 예외는 보안·운영에서 확인한다.
- 기존 기능명세 위치 · SYS-03 · 실행 멱등성과 감사 (10행)
  SYS-06 · 하네스 실행 상한·출력 검증 (16행)
  SYS-11 · 세션·턴 추적과 관측 (25행)
  SYS-12 · LLM 전달 항목 제한과 처리 리전 (26행)
  OPS-03 · 업무 기록과 원본 추적 (101행)
  OPS-05 · 평가 세트 측정과 모델 비용 비교 (105행)
- 기존 추적표 행 · 15

### PR-01 · 구매요청 조건 추출 및 확인

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 요청자의 대화와 기존 초안에서 구매 의도와 품목·규격·수량·단위·희망 입고일을 파악한다. 여러 품목은 행별로 나누고 빠졌거나 모호한 정보만 요청자에게 다시 묻는다.
- 필수 수용 조건 · 확인한 값과 아직 확인할 값을 초안에 구분해 보존한다. 품목을 특정할 필수 규격이 부족하면 해당 행의 ERP 품목 조회를 기다린다. 긴급 요청은 긴급으로 기록하고 희망 입고일이 없으면 날짜를 별도로 물으며, 확인 전에는 해당 PR을 등록하지 않는다.
- 설명용 예시 · “최대한 빨리”라고 요청하면 긴급 표시는 남지만 희망 입고일은 요청자가 정해야 한다.
- 연관 기능 ID · DAT-03, INT-01

**기능명세 이관**

- 연관 기능 ID · DAT-03, INT-01
- 기존 기능명세 v0.4에 있는 내용 · INT-01은 여러 품목행, 기존 초안, 누락·모호한 규격 재질문, 날짜 없는 긴급 및 대기 상태를 다룬다. DAT-03을 이용한 용어 통일이 남아 있다.
- 추가·정정할 내용 · INT-01에서 고객사 품목 조건의 확인과 공통 표준 개념 변환을 구분하고 PR 등록에 후자를 요구하는 연결을 정정한다.
  초안이 없는 최초 요청과 저장된 초안을 이어가는 요청을 구별한다. 첫 요청은 대화로 초안을 작성한다.
- 기존 기능명세 위치 · DAT-03 · 공통 품목·규격 정규화 (32행)
  INT-01 · 자연어 추출과 접수 초안 (36행)
- 기존 추적표 행 · 21

### PR-02 · ERP 품목 식별

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 고객사 ERP의 품목 기준정보에서 요청 품목을 식별한다. 불명확하면 품목명·규격·모델 등 구별에 필요한 정보를 요청자에게 묻고, 미등록이 확인되면 고객사의 품목 등록 절차를 안내한다.
- 필수 수용 조건 · 품목코드가 확정되기 전에는 초안과 다른 확인 정보를 보존하고 해당 PR 등록을 보류한다. 정보 보완 또는 고객사의 품목 등록 뒤 ERP에서 해당 품목을 다시 식별해야 등록을 재개한다. 조회 실패를 미등록으로 간주하지 않는다.
- 연관 기능 ID · DAT-03, INT-02

**기능명세 이관**

- 연관 기능 ID · DAT-03, INT-02
- 기존 기능명세 v0.4에 있는 내용 · INT-02는 ERP 후보·규격·단위 조회, 복수 후보 질문, 미일치 초안 보존·재조회 및 조회 실패를 다룬다. DAT-03은 공통 용어 정규화 기능이다.
- 추가·정정할 내용 · INT-02에 미등록 확인 시 고객사 절차 안내 및 등록 후 식별 재개를 추가한다. PR 접수에 공통 개념 변환을 요구하는 DAT-03 연결을 바로잡는다.
- 기존 기능명세 위치 · DAT-03 · 공통 품목·규격 정규화 (32행)
  INT-02 · ERP 표준 품목 조회 (38행)
- 기존 추적표 행 · 22

### PR-03 · 구매요청 수량 및 단위 확인

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 요청 수량과 단위를 고객사 ERP의 해당 품목 주문 단위로 정확히 등록할 수 있는지 확인한다. 환산이 필요하면 확인된 해당 품목의 환산 근거를 사용한다.
- 필수 수용 조건 · 원래 수량·단위와 환산한 수량·단위 및 근거를 함께 보존한다. 수량·단위나 환산 근거가 불명확하거나 ERP가 허용하는 정밀도로 정확히 표현할 수 없으면 해당 수량과 PR 등록을 보류하고 요청자에게 확인한다. 확인 전 임의 반올림·수량 변경·등록은 0건이다.
- 설명용 예시 · 한 상자가 10개로 확인된 품목이라도 0.25상자가 2.5개이고 ERP가 정수 개수만 받는다면, 등록 수량을 요청자에게 다시 확인한다.
- 기능명세 확정 전 확인 범위 · [연동] ERP별 허용 소수점·환산 근거가 있는 실자료의 정상 등록 검수. 근거 미확인 시 보류는 작성 가능하다.
- 연관 기능 ID · INT-03

**기능명세 이관**

- 연관 기능 ID · INT-03
- 기존 기능명세 v0.4에 있는 내용 · INT-03은 ERP 주문 단위·허용 정밀도, 환산 근거와 요청값, 근거가 없는 경우 낱개 수량 확인 및 표현 불가능한 수량 대기를 기술한다.
- 추가로 정할 내용 · 품목별 환산 자료와 ERP 허용 정밀도를 조회·대조하는 연동 방식을 정한다.
- 기존 기능명세 위치 · INT-03 · 수량 환산·긴급 조건 확인 (40행)
- 기존 추적표 행 · 23

### PR-05 · 구매요청 초안 수정 및 재개

**PO 요구사항명세서**

- PO 요구사항 · 요청자는 ERP 등록 전에 자기 권한에 속한 초안의 일부를 수정하거나 중단한 접수를 이어 쓸 수 있다. 변경과 무관한 유효 정보는 유지한다.
- 필수 수용 조건 · 수량·희망일 등 일부 값만 바꾸면 나머지 유효 값이 남는다. 품목이 바뀌면 기존 규격의 적용 여부를 요청자에게 확인한 뒤 ERP 품목을 다시 식별한다. 대화 중단·새로고침 후에는 현재 권한을 확인하여 저장된 초안과 진행 지점에서 재개한다.
- 연관 기능 ID · INT-01, INT-04

**기능명세 이관**

- 연관 기능 ID · INT-01, INT-04
- 기존 기능명세 v0.4에 있는 내용 · INT-01은 기존 초안 병합·복구와 품목 변경 시 규격 확인을, INT-04는 대상 초안과 버전·등록 진행 상태 확인을 다룬다.
- 추가·정정할 내용 · 품목 변경 시 규격 적용 의사 확인에서 ERP 재식별까지의 연결 및 새로고침 후 현재 권한 재확인을 명시한다.
- 기존 기능명세 위치 · INT-01 · 자연어 추출과 접수 초안 (36행)
  INT-04 · 등록 전 초안 수정·취소 (42행)
- 기존 추적표 행 · 25

### PR-06 · 등록 전 구매요청 취소

**PO 요구사항명세서**

- PO 요구사항 · 요청자가 ERP 등록 전에 취소하면 해당 초안의 접수를 끝내고 등록하지 않는다. 등록이 이미 진행 중이면 그 제출의 실제 등록 결과에 따라 취소 요청을 처리한다.
- 필수 수용 조건 · 미등록이 확인되면 접수를 취소한다. 이미 등록됐다면 확인된 PR 번호와 등록 사실, ERP에서 변경·삭제하는 절차를 안내한다. 등록 여부가 불명확하면 결과 확인 대기로 남기고 추가 등록하지 않는다.
- 연관 기능 ID · INT-04

**기능명세 이관**

- 연관 기능 ID · INT-04
- 기존 기능명세 v0.4에 있는 내용 · INT-04는 취소 초안의 접수 종료와 등록 진행 중 기존 실행 결과 우선 조회를 기술한다.
- 추가·정정할 내용 · 조회 결과를 미등록·등록 완료·불명으로 나누어 각각 접수 종료, 번호와 변경·삭제 절차 안내, 추가 등록 없는 결과 확인 대기를 명시한다.
- 기존 기능명세 위치 · INT-04 · 등록 전 초안 수정·취소 (42행)
- 기존 추적표 행 · 26

### PR-07 · ERP 구매요청 등록

**PO 요구사항명세서**

- PO 요구사항 · 요청자가 최종 확인한 구매요청을 현재 등록 권한으로 ERP에 한 번 등록한다. 등록 전에 품목행별 필수 정보와 ERP 등록 가능 여부를 검증한다.
- 필수 수용 조건 · 희망 입고일을 포함한 필수 값, PR-02에서 확인한 ERP 품목코드, PR-03에서 검증한 수량과 주문 단위, 등록 권한 및 요청자의 최종 확인이 모두 필요하다. 어느 하나라도 충족되지 않으면 등록하지 않는다. COM-06에 따라 동일 제출에는 기존 진행 상태나 결과를 반환한다. 등록에 성공한 제출에만 하나의 PR이 남는다.
- 연관 기능 ID · INT-05

**기능명세 이관**

- 연관 기능 ID · INT-05
- 기존 기능명세 v0.4에 있는 내용 · INT-05는 필수 항목·권한 검증, 요청 키별 제출 이력 조회와 기존 결과 재사용, ERP 번호·품목행 보존을 기술한다.
- 추가로 정할 내용 · ERP별 수량 정밀도·주문 단위 검증과 제출을 식별하는 참조 전달 방식을 정한다.
- 기존 기능명세 위치 · INT-05 · ERP 등록과 결과 확정 (44행)
- 기존 추적표 행 · 27

### PR-08 · 구매요청 오류 및 등록 결과 처리

**PO 요구사항명세서**

- PO 요구사항 · 구매요청 접수·등록 오류가 발생하면 초안과 확인된 정보·오류 사유를 보존하고 요청자에게 안내한다. 등록 응답을 잃으면 해당 제출의 실제 ERP 등록 결과부터 확인한다.
- 필수 수용 조건 · 같은 제출을 식별하는 요청 키로 이력을 찾고, 그 키 또는 ERP가 지원하는 외부 참조로 고객사·원천 ERP의 PR 번호·원본 품목행이 해당 제출과 유일하게 일치해야 기존 PR로 완료한다. 유사한 품목·수량만 있거나 확정 참조가 없으면 결과 확인 대기를 유지하며 자동 연결·추가 등록·완료 안내를 하지 않는다. 재시도는 COM-08에 따라 해당 제출의 미등록과 현재 권한 등 재실행 조건이 확인된 경우에만 가능하다.
- 미정 사항·작업 전제 · 실제 고객사 ERP가 원 요청·PR·원본 행을 유일하게 확인할 참조와 조회 권한을 제공하는지 연동 확인이 필요하다.
- 기능명세 확정 전 확인 범위 · [연동] 고객사별 자동 복구·완료 정상 경로와 미등록 증빙을 전제로 한 재시도. 임의 연결·재등록 금지는 고정한다.
- 연관 기능 ID · INT-05

**기능명세 이관**

- 연관 기능 ID · INT-05
- 기존 기능명세 v0.4에 있는 내용 · INT-05는 응답 유실 시 지원 키·참조 조회, 불명 시 결과 확인 대기, 명시 거절 시 초안·사유 보존 및 같은 제출 재사용을 기술한다.
- 추가·정정할 내용 · 동일 제출·원본 품목행 대조, 유사 PR 자동 연결 금지와 미등록·현재 권한·재실행 가능성이 모두 확인된 경우만 재시도하는 조건을 명시한다.
- 추가로 정할 내용 · ERP별 키·대체 참조와 조회 결과 대조 항목을 정한다.
- 기존 기능명세 위치 · INT-05 · ERP 등록과 결과 확정 (44행)
- 기존 추적표 행 · 28

### PR-10 · 구매요청 등록 완료 및 후속 업무 연결

**PO 요구사항명세서**

- PO 요구사항 · ERP 등록이 확인되면 요청자에게 PR 번호와 등록 결과를 알리고 구매 부서로 연결한다. 품목행별로 기존 거래와 계약을 먼저 확인한 뒤 RFQ가 필요한 행만 백그라운드 업체 추천을 시작한다.
- 필수 수용 조건 · BRF-01에 따라 담당 구매자에게 알리고, SUP-12의 판단 결과가 추천·RFQ인 품목행만 백그라운드 추천으로 넘긴다. 계약 경로 또는 계약 확인·담당자 의사 대기인 행에서는 추천을 시작하지 않는다. 후속 연결 장애로 이미 등록된 PR이 되돌아가지 않는다. 동일 통지·부분 실패는 COM-06·COM-07을 따라 성공한 알림과 추천을 보존하고 실패한 처리만 재개한다.
- 설명용 예시 · 한 행에 계약 조회 장애가 있고 다른 행에는 적용 계약 없음이 확인됐다면, 앞 행의 조회만 재개하며 뒤 행의 추천은 진행할 수 있다.
- 연관 기능 ID · INT-05

**기능명세 이관**

- 연관 기능 ID · INT-05
- 기존 기능명세 v0.4에 있는 내용 · INT-05는 PR 번호 안내, 등록 완료 사건의 저장·재전달 및 알림·추천 연결을 기술한다. 추천 전 품목행별 계약 분기가 없다.
- 추가·정정할 내용 · INT-05의 등록 완료 연결에 품목행별 계약 확인·의사 확인·부분 충족 대기를 넣고 알림·조회·추천의 성공분을 재사용하도록 고친다.
- 기존 기능명세 위치 · INT-05 · ERP 등록과 결과 확정 (44행)
- 기존 추적표 행 · 30

### PR-11 · 요청자 상태 조회

**PO 요구사항명세서**

- PO 요구사항 · 요청자는 현재 열람 권한이 있는 본인 PR의 진행 상태를 조회할 수 있다.
- 필수 수용 조건 · 대상이 특정되면 본인 권한 범위에서 해당 PR의 상태를 안내한다. 어느 PR인지 불명확하면 본인이 열람할 수 있는 후보만 제시해 확인한다. 다른 요청자의 PR 내용·존재·건수가 드러나지 않는다.
- 연관 기능 ID · INT-06

**기능명세 이관**

- 연관 기능 ID · INT-06
- 기존 기능명세 위치 · INT-06 · 내 구매요청 상태 (46행)
- 기존 추적표 행 · 31

### PR-12 · 등록 이후 구매요청 변경·삭제 대응

**PO 요구사항명세서**

- PO 요구사항 · ERP에서 등록된 PR의 변경·삭제가 확인되면 영향을 받는 구매 업무를 변경 내용에 맞게 중단·재개하거나 종료한다. 기존 세션과 업무 이력을 보존하고 견적·협상 중이면 이후 처리를 위한 새 세션을 만든다.
- 필수 수용 조건 · 변경된 행의 미발송 RFQ는 RFQ-02에 따라 이전 승인으로 발송할 수 없고, 발송본은 RFQ-12에 따라 후속 업무를 중단해 담당자에게 알린다. 행 삭제 시 그 행의 연결 업무를, 전체 PR 삭제 시 해당 PR의 구매 업무 전체를 종료한다. 변경·삭제가 한 품목행에 한정되면 다른 행의 독립 RFQ는 계속 진행한다. 변경 조건에 기존 견적·승인을 자동 적용하지 않는다. 이미 시작한 호출은 COM-08·COM-11에 따라 결과와 이력을 남긴다.
- 기능명세 확정 전 확인 범위 · [연동] 변경 감지·영향 행 식별의 실제 ERP 입력/검수. 확인된 사건에 대한 중단·종료 결과는 작성 가능하다.
- 연관 기능 ID · 소관 후보 · BRF-02, RFQ-01

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · BRF-02, RFQ-01
- 기존 기능명세 v0.4에 있는 내용 · 매핑 대기. 관련 기능 후보 BRF-02는 PR 상태·업무 재개와 버전 변경 재승인을, RFQ-01은 초안 버전과 기발송 이력 보존을 다룬다. ERP 변경·삭제의 전파 범위나 새 세션 생성은 두 기능에 명시되지 않았다.
- 추가·정정할 내용 · 행 변경·삭제와 PR 전체 삭제의 영향 범위, 기존 세션·발송 이력 보존, 새 세션에서의 재개·종료 및 담당자 안내를 기능에 연결한다.
- 추가로 정할 내용 · ERP별 변경·삭제 식별 및 영향받는 품목행과 RFQ의 연결 방법을 정한다.
- 기존 기능명세 위치 · BRF-02 · PR 상세와 업무 진입 (50행)
  RFQ-01 · 업체별 RFQ 초안 생성·수정 (64행)

### BRF-01 · 신규 구매요청 알림

**PO 요구사항명세서**

- PO 요구사항 · ERP 등록이 확인된 신규 PR에 대해 담당 구매자를 확인해 해당 담당자에게 화면과 메일로 알린다. 알림에서 해당 PR의 현재 상태를 확인할 수 있다.
- 필수 수용 조건 · 등록 완료와 담당자가 확인된 PR만 알린다. 담당자를 확인할 수 없는 알림은 보류한다. 동일 등록 통지가 반복돼도 성공한 알림은 중복하지 않고, 계약 조회나 추천 연결 실패가 기존 알림을 무효화하지 않는다.
- 연관 기능 ID · BRF-01

**기능명세 이관**

- 연관 기능 ID · BRF-01
- 기존 기능명세 v0.4에 있는 내용 · BRF-01은 등록 사건, 담당자 검증과 화면·메일 알림, 대상 검증 실패 시 보류, PR 상태 링크를 기술한다.
- 추가·정정할 내용 · 알림 완료 후 추천 또는 계약 확인에만 장애가 발생한 경우 동일 사건 재전달로 알림을 되풀이하지 않는 기준을 명시한다.
- 기존 기능명세 위치 · BRF-01 · 새 PR 알림과 업무 목록 (48행)
- 기존 추적표 행 · 32

### BRF-02 · 구매 업무 브리핑

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자가 접속하거나 브리핑을 요청하면, 현재 열람 권한 안에서 요청 범위에 맞는 업무 현황과 다음에 처리할 일·우선순위를 제공한다.
- 필수 수용 조건 · 신규 PR, 계약 적용 확인 및 진행 의사 대기, 업체 추천 진행·결과, 견적 회신, 승인 대기를 업무 상태별로 확인할 수 있다. 승인 대기 질의에는 현재 승인 권한이 있는 대상만 포함한다. 해당 업무가 실제로 없으면 없다고 안내하며 조회 실패로 확인하지 못한 범위는 따로 표시한다.
- 기능명세 확정 전 확인 범위 · [제품] 업무 간 기본 순위의 정확한 기대값만 보류한다. 목록·권한·다음 단계는 작성 가능하며 동점 표시 방법은 설계에 둔다.
- 연관 기능 ID · SYS-07, BRF-01

**기능명세 이관**

- 연관 기능 ID · SYS-07, BRF-01
- 기존 기능명세 v0.4에 있는 내용 · BRF-01은 접속·질의, 신규·회신·승인 목록과 우선순위·다음 업무를, SYS-07은 현재 권한·상태에 따른 의도 판단을 기술한다.
- 추가·정정할 내용 · 계약 적용 확인·진행 의사 대기, 추천 진행·결과, 승인 대기 목록에 대한 승인 권한 필터와 빈 결과 안내를 명시한다.
- 추가로 정할 내용 · 우선순위 정렬·동점 표시 기준과 브리핑 표현을 정한다.
- 기존 기능명세 위치 · SYS-07 · 구매 담당자 채팅 의도 판단 (18행)
  BRF-01 · 새 PR 알림과 업무 목록 (48행)
- 기존 추적표 행 · 33

### BRF-03 · 구매요청 상세 및 진행 상태 조회

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 자신이 열람할 수 있는 PR의 구매 조건과 품목행별 계약 분기, 추천·견적 비교·협상·ERP 인계 상태를 확인할 수 있다. 업체별 발송·회신·견적·승인 상태와 PR 변경·삭제 사실을 구분해 보여 준다.
- 필수 수용 조건 · SUP-12의 계약 판단 결과에 따라 일부 수량의 적용 확인 대기, 조회 실패·적용 미확인, 조건을 충족한 계약에 대한 담당자 선택 대기, 계약 진행과 추천·RFQ 진행을 각각 표시한다. 한 업체의 회신·승인으로 다른 업체의 상태가 바뀌지 않는다. PR-12의 변경·삭제 사실과 해당 행의 중단·종료·재개 상태를 각각 볼 수 있다.
- 연관 기능 ID · BRF-02

**기능명세 이관**

- 연관 기능 ID · BRF-02
- 기존 기능명세 v0.4에 있는 내용 · BRF-02는 권한 내 PR·업체별 진행 상태와 업무 진입, 권한 변경과 승인 대상 변경을 기술한다.
- 추가·정정할 내용 · 계약 부분 충족·조회 실패·의사 대기·정상 분기와 PR 변경·삭제가 업체별 발송·회신·견적·승인 상태에 표시되는 기준을 추가한다.
- 기존 기능명세 위치 · BRF-02 · PR 상세와 업무 진입 (50행)
- 기존 추적표 행 · 34

### BRF-04 · 구매 업무 실행 연결

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자가 브리핑이나 PR 상세에서 후속 업무를 요청하면 대상의 현재 단계에서 가능한 업무로 연결한다. 화면을 열었다는 사실만으로 외부 작업을 실행하지 않는다.
- 필수 수용 조건 · COM-05에 따라 대상이 모호하면 선택을 요청한다. 외부 쓰기는 COM-03·COM-09를 적용한다. 상세 화면이나 예전 링크를 열어도 대상 업체·품목행의 권한·상태·승인이 달라졌다면 발송·ERP 반영은 보류되고, 유효한 조건을 다시 갖춘 업무만 실행할 수 있다.
- 연관 기능 ID · SYS-02, SYS-07, BRF-02

**기능명세 이관**

- 연관 기능 ID · SYS-02, SYS-07, BRF-02
- 기존 기능명세 위치 · SYS-02 · 인증·권한·재개 (8행)
  SYS-07 · 구매 담당자 채팅 의도 판단 (18행)
  BRF-02 · PR 상세와 업무 진입 (50행)
- 기존 추적표 행 · 35

### BRF-05 · 브리핑 부분 실패

**PO 요구사항명세서**

- PO 요구사항 · 브리핑의 일부 조회에 실패해도 현재 열람 권한과 상태를 확인할 수 있는 업무는 보여 주고 확인하지 못한 범위를 표시한다. AI 요약에 실패하면 시스템이 확인한 상태를 직접 보여 준다.
- 필수 수용 조건 · 일부 조회 실패를 해당 업무가 없는 것으로 표시하지 않는다. 실패한 범위와 분리할 수 있고 권한이 확인된 목록·상태는 열람할 수 있고, 요약만 실패했을 때도 확인된 상태를 확인할 수 있다.
- 연관 기능 ID · BRF-01

**기능명세 이관**

- 연관 기능 ID · BRF-01
- 기존 기능명세 위치 · BRF-01 · 새 PR 알림과 업무 목록 (48행)
- 기존 추적표 행 · 36

### TMP-10-OPEN22-D-01 · 세션 및 대화 이력 저장

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 각 대화창을 하나의 세션으로 저장한다. 사용자는 TMP-10-OPEN22-D-06의 보존기간 안에서 현재 권한이 허용하는 입력과 답변을 고객사 안에서 대화 순서대로 다시 열 수 있다.
- 필수 수용 조건 · PR 등록 전이나 품목을 식별하지 못한 대화도 저장한다. 같은 품목·PR을 다룬 별개 대화창과 각 턴·업무·실행은 구별한다. 새로고침·인증 만료 후에도 현재 권한이 확인되면 기록을 열 수 있다. COM-11을 적용하여 고객사 대화는 사내에 보존하며 내부 지시·인증 비밀·처리 로그가 사용자에게 열린 대화 이력에 섞이지 않는다.
- 설명용 예시 · 같은 센서의 규격을 두 대화창에서 각각 문의했다면 나중에도 각 창에서 주고받은 내용이 따로 열린다.
- 연관 기능 ID · 소관 후보 · INT-01, SYS-11, OPS-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · INT-01, SYS-11, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · INT-01은 대화별 접수 초안을 복원하고 SYS-11은 세션·턴의 실행을 추적한다. OPS-03은 고객사별 업무 행과 원본 참조를 보존한다.
- 추가·정정할 내용 · FS-PRE-20261211-01 과거 세션 초안과 연결해 PR이 없는 대화의 입력·실제 응답을 저장하고 대화창·턴과 구매 업무·실행 관계를 각각 기록한다.
  일반 세션은 해당 보존기간 안에서 현재 권한으로 열고, 이전 대화 화면에서도 고객사가 원본 열람을 금지한 첨부에는 동일한 열람 제한을 적용한다.
- 추가로 정할 내용 · 인증 갱신 뒤 같은 대화의 순서와 부분 접근 범위를 복원하는 방법.
  메일 원본·첨부의 열람 권한과 고객사 제한을 확인할 수 있는 연동 범위.
- 기존 기능명세 위치 · INT-01 · 자연어 추출과 접수 초안 (36행)
  SYS-11 · 세션·턴 추적과 관측 (25행)
  OPS-03 · 업무 기록과 원본 추적 (101행)

### TMP-10-OPEN22-D-02 · 과거 세션 조건 검색 및 목록 조회

**PO 요구사항명세서**

- PO 요구사항 · 사용자는 기본 목록에서 열람 가능한 과거 대화를 보거나 같은 품목에 관한 대화를 찾아 선택할 수 있다. DEC-137의 사용자 채택 작업 기준에서는 고객사 품목코드·품목명·PR 번호·기간으로 검색한다. 각 대화의 시점과 열람이 허용된 관련 업무를 확인할 수 있다.
- 필수 수용 조건 · 미등록·미식별 대화는 기본 목록에, RFQ를 생략한 계약 대화도 검색 범위에 포함한다. 확인된 품목 식별 정보를 우선하고, 이름만 같거나 의미가 비슷해도 같은 제품으로 단정하지 않는다. 규격이나 대상이 모호하면 허용된 후보를 직접 고르거나 지원되는 조건으로 좁힐 수 있다. 조건 보완 뒤에도 같은 확인 기준을 적용한다. 당시 상태와 별도로 확인한 현재 상태는 각 기준 시점과 함께 표시한다. 현재 조회에 실패하면 당시 상태와 현재 조회 실패 안내를 함께 보여 준다.
- 설명용 예시 · 같은 품목명으로 규격이 다른 두 대화가 나오면 허용된 후보 중 하나를 직접 열 수 있다. 그 선택만으로 두 제품을 같은 것으로 판단하지 않는다.
- 미정 사항·작업 전제 · OPEN-22. DEC-137의 네 검색 조건에 대한 팀 승인 여부와 조합·부분 일치·기간 기준은 확인 대상이다.
- 기능명세 확정 전 확인 범위 · [제품] 네 조건을 MVP 필수 검색 범위로 확정하는 판단만 보류. 작업안 기반 명세와 권한 내 기본 목록은 작성 가능하다.
- 연관 기능 ID · 소관 후보 · INT-06, BRF-01, DAT-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · INT-06, BRF-01, DAT-03
- 기존 기능명세 v0.4에 있는 내용 · INT-06은 본인 PR 후보만 반환하고 BRF-01은 현재 담당 업무를 모은다. DAT-03은 고객사 품목 대응과 규격 불확실성을 구별한다.
- 추가·정정할 내용 · FS-PRE 세션 초안의 검색 조건·기본 목록·대화 후보 선택 및 현재 조회 실패를 반영한다. DAT-03의 표준화 처리로 세션을 합치거나 PR 등록 조건을 추가하지 않는다.
- 추가로 정할 내용 · 복합 조건, 부분 일치, 기간의 기준 시각, 정렬과 페이지 처리.
- 기존 기능명세 위치 · INT-06 · 내 구매요청 상태 (46행)
  BRF-01 · 새 PR 알림과 업무 목록 (48행)
  DAT-03 · 공통 품목·규격 정규화 (32행)

### TMP-10-OPEN22-D-03 · 과거 세션 상세 및 관련 업무 기록 조회

**PO 요구사항명세서**

- PO 요구사항 · 사용자는 선택한 대화에서 당시의 대화와 업무 판단 근거를 보고 현재 열람 권한과 이용조건이 허용하는 관련 자료를 열 수 있다.
- 필수 수용 조건 · 당시 상태·근거와 현재 정보의 확인 시점 또는 조회 실패를 구별한다. ERP·메일 원문은 허용된 연동 범위까지만 제공하고 내부 지시·인증 비밀은 숨긴다. TMP-10-OPEN22-D-05의 현재 권한 기준을 첨부에도 적용하고, 고객사 보안 절차가 원본 열람을 금지한 첨부는 이력 화면에서도 열 수 없다. 이름 열람 권한이 불명하면 이름·건수·존재를 숨긴다. 이름은 볼 수 있어도 원본을 열 때 현재 파일 권한이 철회됐거나 확인되지 않으면 원본 열기만 막는다.
- 설명용 예시 · 담당자가 견적서 이름은 볼 수 있고 원본 열람권을 잃었다면 이름은 남고 원본 열기는 차단된다.
- 기능명세 확정 전 확인 범위 · [연동] 실제 원문 열기와 시점별 데이터 범위·현재 권한 거절의 외부 검수.
- 연관 기능 ID · 소관 후보 · OPS-01, OPS-02, OPS-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · OPS-01, OPS-02, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · OPS-01은 ERP 조회 결과·권한 부족·판정 불가를 구분하고 OPS-02는 메일 원문을, OPS-03은 업체·행·버전별 참조를 다룬다.
- 추가·정정할 내용 · FS-PRE 세션 초안에 있는 자료별 현재 권한·이용조건, 첨부 이름 표시와 원본 열기의 별도 검사를 기능 상세에 연결한다. ERP 메일함 가정을 독립 메일 시스템으로 고친다.
  일반 세션은 해당 보존기간 안에서 현재 권한으로 열고, 이전 대화 화면에서도 고객사가 원본 열람을 금지한 첨부에는 동일한 열람 제한을 적용한다.
- 추가로 정할 내용 · ERP·메일이 허용하는 과거 원문·시점과 현재 파일 권한 조회 계약.
  메일 원본·첨부의 열람 권한과 고객사 제한을 확인할 수 있는 연동 범위.
- 기존 기능명세 위치 · OPS-01 · ERP 어댑터 등록·계약 변환 (97행)
  OPS-02 · 메일 송수신 연동 계약 (99행)
  OPS-03 · 업무 기록과 원본 추적 (101행)

### TMP-10-OPEN22-D-04 · 세션과 구매 업무의 참조 및 시점 구분

**PO 요구사항명세서**

- PO 요구사항 · 사용자는 대화 당시 어느 PR 품목행과 업무 버전을 참고했는지 확인할 수 있다. PR을 바꾸거나 삭제한 뒤에도 이전 대화와 후속 업무를 구별할 수 있어야 한다.
- 필수 수용 조건 · 여러 품목행은 별도로 추적하고 미등록·품목 미식별·등록 및 행 연결 미확인을 구별한다. 대화에 번호가 있어도 연결을 확인하지 못하면 ‘연결된 PR을 확인하지 못했습니다’라고 안내하고 링크를 만들지 않는다. 당시 견적·계약·평가 정의와 근거·승인은 당시 버전으로 열며 현재 유효성은 별도로 확인한다.
- 연관 기능 ID · 소관 후보 · OPS-03, BRF-02

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · OPS-03, BRF-02
- 기존 기능명세 v0.4에 있는 내용 · OPS-03은 벤핏 행과 ERP 원본 행 및 견적·승인 버전의 대응을 보존한다. BRF-02는 권한 안에서 최신 업무 단계로 연결한다.
- 추가·정정할 내용 · 세션·턴과 당시 업무 버전의 관계, 변경·삭제 전후 추적, 연결 미확인 표시를 FS-PRE 세션 초안대로 구체화한다.
- 추가로 정할 내용 · ERP 과거 버전 확인 범위와 화면에서 당시·현재 기준을 표현하는 방식.
- 기존 기능명세 위치 · OPS-03 · 업무 기록과 원본 추적 (101행)
  BRF-02 · PR 상세와 업무 진입 (50행)

### TMP-10-OPEN22-D-05 · 세션 검색 및 열람 권한

**PO 요구사항명세서**

- PO 요구사항 · 세션 검색·목록·직접 링크·첨부 열기에는 COM-03의 현재 고객사 권한을 적용한다. 허용된 세션과 관련 자료만 열 수 있다.
- 필수 수용 조건 · 작성자·이전 담당자·과거 승인자였다는 사실만으로 열람을 허용하지 않는다. DEC-139의 사용자 채택 작업 기준에서는 등록 전 본인 생성 대화도 현재 인증된 본인에게 고객사가 허용할 때만 제공하고, 타인의 대화·담당 변경·삭제 PR 이력은 해당 기록의 현재 권한이 확인될 때만 제공한다. 여러 업무가 섞이면 권한을 확인하고 안전하게 분리한 부분만 보여 준다. 나머지는 건수·발췌·색인·캐시·첨부의 존재로도 드러내지 않는다. 첨부 이름과 원본의 표시 결과는 TMP-10-OPEN22-D-03에서 확인한다. COM-03·COM-11에 따라 다른 고객사와 중앙 운영자는 고객사 업무 기록에 접근할 수 없다.
- 미정 사항·작업 전제 · OPEN-22. 미등록 대화·담당 변경·삭제 PR 및 부분 열람에 대해 고객사가 제공할 실제 권한 정보·지원 범위와 DEC-132·139의 팀 승인 여부를 확인한다.
- 기능명세 확정 전 확인 범위 · [제품] 이 특수 상황의 제품 범위 승인. 기존 작성·승인 사실만으로 접근을 허용하지 않는 처리는 명세화한다.
  [연동] 실제 제공 가능한 부분 열람 단위와 현재 확인의 긍정 사례. 권한 미확인은 비노출로 검수한다.
- 연관 기능 ID · 소관 후보 · SYS-02, OPS-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-02, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · SYS-02는 고객사·사번·대상별 현재 권한 및 재인증 때 재검사를 다룬다. OPS-03은 고객사 업무별 참조를 갖는다.
- 추가·정정할 내용 · FS-PRE 세션 초안에 따라 세션, 업무 부분, 파일 이름, 원본에 대한 독립 판정과 미확인 시 비노출을 목록·건수·링크·캐시 전부에 적용한다.
- 추가로 정할 내용 · 고객사 IdP·업무 권한 원천, 복수 업무를 분리할 최소 단위와 캐시 무효화 방식.
- 기존 기능명세 위치 · SYS-02 · 인증·권한·재개 (8행)
  OPS-03 · 업무 기록과 원본 추적 (101행)

### TMP-10-OPEN22-D-06 · 세션 및 업무 기록 보존

**PO 요구사항명세서**

- PO 요구사항 · 구매 결정을 재현하는 데 필요한 원본·근거·승인 및 실행 이력은 해당 구매 기록에 연결해 고객사에 적용되는 문서 유형별 기준으로 보존한다. 일반 대화와 미제출 초안은 이어쓰기·과거 조회에 필요한 기간, 장애·성능 로그는 운영에 필요한 기간 동안 보존한다. 보존기간이 끝나면 적용되는 보존 예외를 확인하고 파기한다.
- 필수 수용 조건 · PR·평가·추천 근거·RFQ·회신·견적 버전·협상·선정·승인·외부 실행 기록은 보존기간 중 업무 종료, PR 변경·삭제 또는 담당자 변경만으로 사라지지 않는다. 대화에서 구매 조건을 바꾸거나 승인했다면 당시 결정을 이해하는 데 필요한 대화와 맥락을 구매 기록에 연결한다. 일반 대화의 보존기간이 먼저 끝나도 보존 대상인 근거를 조회할 수 있다. PR-12의 변경 전후 추적과 일반 사용자의 임의 삭제 제한을 유지한다. 감사·보안 로그에는 해당 보존 정책을 적용한다.
- 설명용 예시 · 채팅에서 납기 변경을 승인했다면, 일반 대화의 보존기간이 지난 뒤에도 구매 증빙의 보존기간에는 어느 품목의 납기를 어떻게 바꾸고 누가 승인했는지 확인할 수 있다.
- 미정 사항·작업 전제 · 12월 14일 사용자가 채택한 검토본 기준이다. DEC-134의 종전 작업안을 기록 유형별 보존으로 바꿨으며 팀 전체의 채택 여부는 별도 확인한다. 실제 운영 전 고객사·법령에 맞는 유형별 기간과 기산점, 파기 예외를 확정한다. 원문 이용조건과 중앙 자료 폐기·참조는 OPEN-03·15를 따른다.
- 기능명세 확정 전 확인 범위 · [제품] 기록 유형별 보존 원칙과 OPEN-22 일반 사용자 삭제 기능 범위의 팀 확인.
  [운영] 고객사별 기록 유형·보존기간·기산점·파기 예외, 파기 권한 및 백업 복원 시 처리 기준.
- 연관 기능 ID · 소관 후보 · OPS-03, SYS-11

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · OPS-03, SYS-11
- 기존 기능명세 v0.4에 있는 내용 · OPS-03은 업무 행·승인 이력과 원본 참조를 보존한다. SYS-11은 업무 이력과 다른 관측 기록을 취급한다.
- 추가·정정할 내용 · OPEN-22의 현행 사용자 작업 기준과 고객사에서 확인한 보존·파기 조건, 감사·보안·관측 로그의 별도 처리 범위를 백업·복원에도 반영한다.
  구매 판단에 필요한 원본·근거·승인·실행과 대화 맥락은 해당 업무에 연결한다. 일반 대화·미제출 초안이 만료되어도 보존기간이 남은 구매 증빙은 재현할 수 있어야 한다. 유형별 기간과 예외에 맞춰 파기한다.
- 추가로 정할 내용 · 고객사별 파기 권한·절차, 보존 의무가 겹치는 기록 및 원문 폐기 뒤 남길 수 있는 참조.
  운영 전 고객사·적용 법령별 기록 분류, 기간·기산점·파기 예외와 권한, 백업 복원 뒤 처리 기준. 팀 승인 및 일반 사용자 임의 삭제 기능 범위는 별도 확인한다.
- 기존 기능명세 위치 · OPS-03 · 업무 기록과 원본 추적 (101행)
  SYS-11 · 세션·턴 추적과 관측 (25행)

### TMP-10-OPEN22-D-07 · 세션 조회와 업무 실행 분리 및 이어쓰기

**PO 요구사항명세서**

- PO 요구사항 · 과거 대화는 읽기 전용으로 열람한다. DEC-138의 사용자 채택 작업 기준에서는 진행 중인 업무의 기존 대화창에서 사용자가 명시적으로 대화를 이어갈 수 있다. 현재 인증·업무 권한·상태가 허용하는 단계에서만 진행한다.
- 필수 수용 조건 · 열람만으로 상태·승인이 바뀌거나 중단·종료 업무가 재개되거나 메일·ERP 쓰기가 시작되지 않는다. 종료 업무·삭제 PR은 읽기 전용이다. 새 요청은 COM-03·COM-09를 따르며 과거 승인·견적을 승계하지 않는다. 견적·협상 중 PR 변경·삭제 시 새 세션은 PR-12를, 적법하게 시작한 서비스 자동 업무는 COM-04를 따른다.
- 미정 사항·작업 전제 · OPEN-22. 진행 중인 기존 대화창 이어쓰기의 MVP 범위는 DEC-138에 대한 팀 승인 여부를 확인한다.
- 기능명세 확정 전 확인 범위 · [제품] 기존 대화창 이어쓰기의 제품 범위. 열람만으로 상태 변경 및 외부 쓰기 0건은 작성 가능하다.
- 연관 기능 ID · 소관 후보 · SYS-01, SYS-02, SYS-05

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-01, SYS-02, SYS-05
- 기존 기능명세 v0.4에 있는 내용 · SYS-01은 채팅과 시스템 사건을 나누고 SYS-02는 재개 시 권한·업무 상태를 확인한다. SYS-05는 최신 승인본과 이미 시작된 호출을 확인한다.
- 추가·정정할 내용 · FS-PRE 세션 초안의 읽기, 진행 업무 이어쓰기, 새 업무 요청을 각각 처리하고 PR 변경 전 승인을 재사용하지 않도록 한다.
- 추가로 정할 내용 · 진행·중단·종료·삭제 화면의 이어쓰기 가능 여부와 명시 요청의 표현.
- 기존 기능명세 위치 · SYS-01 · 입력 라우팅과 이벤트 연결 (6행)
  SYS-02 · 인증·권한·재개 (8행)
  SYS-05 · 승인 버전 대조 (14행)

### TMP-10-OPEN22-D-08 · 세션 조회 실패 및 재조회 처리

**PO 요구사항명세서**

- PO 요구사항 · 세션 조회가 일부 실패하면 TMP-10-OPEN22-D-05에서 허용한 범위 안에서 정상 결과를 보여 주고 실패한 조회를 다시 시도할 수 있게 한다.
- 필수 수용 조건 · 정상 무결과·미등록·미식별·행 연결 미확인·정보 미확인과 조회 장애를 구별한다. 실패 안내에는 권한 밖 대상의 존재를 드러내지 않는다. 만료 뒤 재인증은 COM-04, 실패분만 다시 조회하는 조건은 COM-07을 따른다. 복구할 수 없으면 이를 안내한다. 재조회 중에도 저장된 이력·업무 상태·승인은 그대로이고 신규 외부 쓰기가 발생하지 않는다. 운영자는 최소 정보로 실패와 복구 결과를 구별한다.
- 연관 기능 ID · 소관 후보 · SYS-04, SYS-02, SYS-11

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-04, SYS-02, SYS-11
- 기존 기능명세 v0.4에 있는 내용 · SYS-04는 성공 결과 보존·실패 범위 재시도를 구별하고 SYS-02는 재인증 후 현재 권한을 확인한다. SYS-11은 실패 상황을 관측한다.
- 추가·정정할 내용 · FS-PRE 세션 초안에 따라 읽기 실패와 업무 쓰기 재시도를 분리하고 무결과·연결 미확인·부분 실패·복구 불가를 구별한다.
- 추가로 정할 내용 · 재조회 가능 조건과 노출 가능한 일반 오류 문구, 실패·복구 결과의 최소 기록.
- 기존 기능명세 위치 · SYS-04 · 외부 실행 오류 복구 (12행)
  SYS-02 · 인증·권한·재개 (8행)
  SYS-11 · 세션·턴 추적과 관측 (25행)

### TMP-11D-UI-D-01 · 요청자 채팅과 초안 확인

**PO 요구사항명세서**

- PO 요구사항 · 요청자는 채팅에서 품목행별 고객사 품목명·규격·수량·단위·희망 입고일을 제출하고, 해석한 값과 확인이 필요한 조건을 원문과 대조할 수 있다. 저장한 초안은 다시 열어 보완·수정하거나 등록 전에 접수를 취소할 수 있다.
- 필수 수용 조건 · PR-01·PR-02·PR-03·PR-05에 따라 확인된 값은 남기고 입력이 더 필요한 품목행·항목과 대기 이유를 보여 준다. 날짜 없는 긴급 요청은 희망 입고일을, 품목 변경은 이전 규격의 재사용 여부를 묻는다. 품목 검색 무결과와 확인된 미등록을 구별하고, 환산 근거가 부족하면 요청한 수량을 그대로 보여 준다. 등록 도중 취소하면 PR-06의 실제 결과에 맞춰 접수 종료, 등록된 PR과 ERP 변경·삭제 안내, 등록 결과 확인 대기 중 해당 상태를 표시한다.
- 연관 기능 ID · INT-01, INT-04

**기능명세 이관**

- 연관 기능 ID · INT-01, INT-04
- 기존 기능명세 v0.4에 있는 내용 · INT-01은 품목행 분리·누락 질문·초안 복구, INT-04는 최신 초안의 수정·취소와 등록 중 기존 결과 조회를 다룬다.
- 추가·정정할 내용 · INT-01에서 등록 단계 공통 표준 용어 변환을 걷어내고 고객사 원문·ERP 코드와 보완 대상만 구별한다. INT-04에 외부 결과별 취소 안내를 나눈다.
- 추가로 정할 내용 · 본문과 해석값의 대비, 대기 지점과 기존 확인값을 보여 주는 방식.
- 기존 기능명세 위치 · INT-01 · 자연어 추출과 접수 초안 (36행)
  INT-04 · 등록 전 초안 수정·취소 (42행)
- 기존 추적표 행 · 108

### TMP-11D-UI-D-02 · 요청자 PR 확인

**PO 요구사항명세서**

- PO 요구사항 · 요청자는 품목행별 구매 조건을 최종 확인해 PR 등록을 요청하고, 등록이 확인되면 본인 PR 번호·확정 조건·접수 상태와 이후 업무 상태를 볼 수 있다.
- 필수 수용 조건 · PR-08의 결과에 따라 거절 시 사유·정정 경로를, 결과 불명 시 확인 대기를 표시한다. 재실행 조건이 확인되기 전에는 재등록을 제공하지 않는다. PR-10의 구매 부서 알림이 실패해도 등록된 번호와 등록 상태를 그대로 보여 준다. 모호한 요청에는 PR-11에 따라 열람 가능한 본인 PR만 제시하며 다른 요청자의 번호·상태·존재는 드러나지 않는다.
- 연관 기능 ID · INT-05, INT-06

**기능명세 이관**

- 연관 기능 ID · INT-05, INT-06
- 기존 기능명세 v0.4에 있는 내용 · INT-05는 ERP 거절·응답 유실·이벤트 실패·중복 접수를 구별하고 INT-06은 본인 소유 PR 후보와 상태를 조회한다.
- 추가·정정할 내용 · 결과 확인 대기에서 재등록을 숨기는 조건, 등록 후 알림 실패 때 유지할 등록 결과와 다음 행동을 화면에 연결한다.
- 추가로 정할 내용 · ERP별 미등록을 입증할 수 있는 조회 참조와 거절 사유 표시.
- 기존 기능명세 위치 · INT-05 · ERP 등록과 결과 확정 (44행)
  INT-06 · 내 구매요청 상태 (46행)
- 기존 추적표 행 · 109

### TMP-11D-UI-D-03 · 구매 업무 목록과 상세 조회

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 담당 PR·품목행별 단계와 업체별 회신·검토·승인 대기를 확인하고 다음 업무를 선택할 수 있다. 목록과 예전 메일 링크 모두 현재 권한과 최신 상태를 확인한다.
- 필수 수용 조건 · 일부 조회나 요약이 실패하면 BRF-03·BRF-05에 따라 현재 열람권이 확인되고 안전하게 분리되는 정상 목록과 가능한 행동을 보여 준다. 정상 무결과, 조회 실패, 마지막 정상 자료의 기준 시점을 구별한다. SUP-12의 품목행별 결과에 맞춰 적용 계약과 충족 범위·근거, 계약 적용 확인 대기, 진행 의사 확인 대기, 일반 추천·RFQ 또는 선정 승인 대기를 표시한다. 담당자가 계약을 선택해도 해당 행에 ERP 반영 완료를 표시하지 않으며 ERP-03의 별도 선정 승인으로 연결한다.
- 미정 사항·작업 전제 · 계약 관련 화면 전이는 SUP-12의 OPEN-21 사용자 작업 기준을 적용해 확인한다.
- 연관 기능 ID · SYS-07, BRF-01, BRF-02

**기능명세 이관**

- 연관 기능 ID · SYS-07, BRF-01, BRF-02
- 기존 기능명세 v0.4에 있는 내용 · SYS-07은 허용 행동과 모호한 대상을 구별한다. BRF-01은 요약·일부 조회 실패 후 목록 보존, BRF-02는 현재 업무 진입과 버전 확인을 다룬다.
- 추가·정정할 내용 · 계약 조회 결과별 표시와 선택 후 선정 승인 대기를 추가하고 오래된 알림 링크의 현재 권한·상태 재조회를 명시한다.
- 추가로 정할 내용 · 계약 근거와 확인 대기 사유를 품목행별로 표시하는 방식.
- 기존 기능명세 위치 · SYS-07 · 구매 담당자 채팅 의도 판단 (18행)
  BRF-01 · 새 PR 알림과 업무 목록 (48행)
  BRF-02 · PR 상세와 업무 진입 (50행)
- 기존 추적표 행 · 110

### TMP-11D-UI-D-08 · 권한·부분 실패 및 외부 실행의 공통 화면 조건

**PO 요구사항명세서**

- PO 요구사항 · 화면은 채팅·조회·승인·신규 쓰기에 현재 인증과 고객사 업무 권한을 적용한다. 만료 시 초안·버전·대기 지점을 보존하고 같은 고객사 재인증 후 유효한 단계만 재개한다.
- 필수 수용 조건 · COM-04·COM-09에 따른 세션 만료, 철회, 변경·권한 소실에 대해 초안과 대기 단계를 보여 주고 필요한 재인증·재승인을 안내한다. 만료만으로 과거 승인을 무효로 표시하지 않는다. 이미 시작한 호출의 결과 확인과 새로운 쓰기를 구분한다(COM-08). 오래 열린 화면이나 중복 요청을 다시 열면 현재 권한에서 가능한 동작과 기존 처리 상태를 표시한다. 부분 장애에서는 현재 권한이 별도로 확인되고 분리 가능한 정상분만 보여 주며, 권한 불명 대상의 존재·비밀·내부 로그는 숨긴다. NFR-D04의 대체 모델 결과임을 승인 전에 담당자에게 알리고 재확인을 받는다.
- 연관 기능 ID · 소관 후보 · SYS-02, SYS-05, SYS-10

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-02, SYS-05, SYS-10
- 기존 기능명세 v0.4에 있는 내용 · SYS-02는 세션 만료·재인증·현재 권한, SYS-05는 실행 직전 승인본과 진행 중 결과, SYS-10은 대체 모델 표시·사람 재확인을 다룬다.
- 추가·정정할 내용 · 공통 화면에서 미확인 권한의 비노출, 부분 정상 결과, 대기 쓰기와 이미 시작한 호출의 안내를 일관되게 적용한다.
- 추가로 정할 내용 · 현재 권한 원천과 서비스 실행 계약, 권한 정보가 바뀐 오래된 화면의 갱신.
- 기존 기능명세 위치 · SYS-02 · 인증·권한·재개 (8행)
  SYS-05 · 승인 버전 대조 (14행)
  SYS-10 · LLM 장애 3단계 전환 (23행)

### TMP-11D-UI-D-09 · 세션 목록·당시 기록 열람과 진행 업무 이어쓰기

**PO 요구사항명세서**

- PO 요구사항 · 사용자는 현재 열람 가능한 과거 세션을 찾아 당시 대화와 근거를 확인하고, 진행 중인 업무에서 허용된 이어쓰기 동작을 구별할 수 있다.
- 필수 수용 조건 · TMP-10-OPEN22-D-02의 검색 범위에 맞춰 기본 목록, 품목 미식별·PR 미등록 대화 및 RFQ 없는 계약 대화를 확인한다. 동명·규격 차이·식별 부족이면 허용 후보 선택 또는 조건 보완을 제공한다. 당시와 현재 값·확인 시점, 정상 무결과·미연결·조회 장애를 구별하고 대화 본문에 적힌 번호만으로 PR 링크를 제공하지 않는다. TMP-10-OPEN22-D-05·TMP-10-OPEN22-D-08에 따라 목록·발췌·건수·첨부 이름과 원본 열기 각각의 노출 범위를 확인한다. 안전한 정상 결과는 남고 권한 재확인 후 실패분만 재조회된다. TMP-10-OPEN22-D-07에 따라 열람만으로 업무가 실행되지 않으며 이어쓰기 가능 여부를 현재 업무 상태에 맞게 표시한다.
- 미정 사항·작업 전제 · OPEN-22의 화면 범위는 TMP-10-OPEN22-D-02·TMP-10-OPEN22-D-05·TMP-10-OPEN22-D-07의 사용자 작업 기준을 따른다. 팀 승인 및 고객사의 특수 이력 열람권 확인이 남아 있다.
- 기능명세 확정 전 확인 범위 · [제품] 검색 결과의 정확한 범위 및 담당 변경·미등록 대화·이어쓰기 MVP의 팀 확정
  [연동] 해당 고객사의 특수 이력·ERP/메일/첨부 원본을 실제 허용하는 판단
- 연관 기능 ID · 소관 후보 · INT-06, BRF-02, SYS-02

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · INT-06, BRF-02, SYS-02
- 기존 기능명세 v0.4에 있는 내용 · INT-06은 본인 PR 후보를, BRF-02는 최신 업무 상태와 권한을 확인한다. SYS-02는 재로그인·대상 권한 검사를 다룬다.
- 추가·정정할 내용 · 세션 검색 주관 요구사항 TMP-10-OPEN22-D-02에 따른 검색 조건, 당시·현재 구분, 직접 링크·첨부 두 단계 권한, 재조회와 명시적 이어쓰기의 화면 경계를 연결한다.
- 추가로 정할 내용 · 기간·정렬·페이지, 복수 업무의 안전한 부분 표시 및 권한 장애 시 공통 안내.
- 기존 기능명세 위치 · INT-06 · 내 구매요청 상태 (46행)
  BRF-02 · PR 상세와 업무 진입 (50행)
  SYS-02 · 인증·권한·재개 (8행)

### DB-01 · 접수 초안과 ERP PR 연결

**PO 요구사항명세서**

- PO 요구사항 · 요청자는 구매 의도와 품목행별 원본 품목·규격·수량·단위·희망 입고일, 보완 답변·누락 항목·대기 지점을 같은 고객사·요청자·대화의 초안에서 다시 확인할 수 있다. 등록된 PR과의 연결은 실제 제출 건과 ERP 원본 행의 대응을 확인한 뒤에만 남긴다.
- 필수 수용 조건 · PR-08에 따라 원 제출과 실제 등록의 대응을 확인한 경우 같은 고객사·원천 ERP의 PR 번호와 원본 품목행을 초안 행에서 다시 찾을 수 있다. 품목이나 수량만 같아 대응이 불분명하면 해당 행의 연결이 대기로 남고 초안과 기존 확인값은 보존된다. 같은 품목코드를 쓴 복수 행도 각각 추적한다.
- 설명용 예시 · 같은 나사 10개가 두 행에 있어도 어느 ERP 행이 이 제출에서 생겼는지 확인되지 않으면 임의로 하나를 고르지 않는다.
- 기능명세 확정 전 확인 범위 · [연동] 실제 PR과 초안 행의 연결을 확정하는 고객사별 참조 및 실증.
- 연관 기능 ID · INT-01, INT-05, OPS-03

**기능명세 이관**

- 연관 기능 ID · INT-01, INT-05, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · INT-01은 대화별 초안·품목행 보완값을, INT-05는 제출 키·PR 번호와 행을, OPS-03은 고객사 범위의 원본 행 참조를 보존한다.
- 추가·정정할 내용 · 제출 요청과 동일 원천 ERP 원본행의 대응이 입증된 경우만 연결하도록 구체화하고 미확인 시 초안·확인값·대기 사유를 남긴다.
- 추가로 정할 내용 · ERP별 제출 증거와 원본 행의 안정적인 참조 방식.
- 기존 기능명세 위치 · INT-01 · 자연어 추출과 접수 초안 (36행)
  INT-05 · ERP 등록과 결과 확정 (44행)
  OPS-03 · 업무 기록과 원본 추적 (101행)
- 기존 추적표 행 · 98

### DB-02 · 요청값과 ERP 환산값

**PO 요구사항명세서**

- PO 요구사항 · 현재 권한이 있는 사용자는 접수 초안과 PR 품목행에서 원래 요청한 수량·단위, ERP에 실제로 보낸 수량·주문 단위와 환산 근거를 각각 확인할 수 있다.
- 필수 수용 조건 · 어느 품목·모델·포장 정보로 환산했는지 같은 행에서 확인한다. PR-03에 따라 근거 부족이나 정밀도 문제로 환산·등록이 보류되면 해당 행의 원래 수량·단위와 보류 사유가 남고, 보류한 값을 ERP 전송값으로 표시하지 않는다.
- 설명용 예시 · 요청이 1박스이고 확인된 포장 단위가 10개라면 원래의 1박스, ERP의 10개, 그 제품의 포장 근거가 함께 남는다.
- 연관 기능 ID · INT-03

**기능명세 이관**

- 연관 기능 ID · INT-03
- 기존 기능명세 v0.4에 있는 내용 · INT-03은 ERP 주문 단위·허용 정밀도를 확인하고 환산 근거가 없으면 낱개 수량을 되물으며 표현 불가 시 반올림 등록을 막는다.
- 추가·정정할 내용 · 환산 근거가 적용된 품목 모델·포장과 요청값·전송값·증빙을 행별로 함께 조회하도록 한다.
- 추가로 정할 내용 · ERP별 정밀도와 포장 근거·확인 답변의 저장 형식.
- 기존 기능명세 위치 · INT-03 · 수량 환산·긴급 조건 확인 (40행)
- 기존 추적표 행 · 99

### DB-03 · 업체 증빙과 적용 범위

**PO 요구사항명세서**

- PO 요구사항 · 업체 정보는 어느 업체·사업장·제품 모델에, 어떤 시점과 조건으로 적용되는지 근거와 함께 보존한다. 고객사 ERP의 거래처는 해당 업체에 귀속됨을 확인한 경우만 연결한다.
- 필수 수용 조건 · 같은 사업자번호의 기존 업체 행과 ERP별 거래처 코드를 유지한다. 귀속 불명이면 해당 연결만 확인 대기로 두고 다른 이력은 유지한다. 관측값·메타데이터 항목·원문 위치·출처·기준/수집 시점·확인 상태와 이전 기록을 추적한다. 모델별 코드와 호칭경 등 속성은 해당 모델에 귀속한다. 수집 계기·적용 PR, 실제 유효기간·다음 재확인일, 근거 인정·업체 귀속·검증 상태를 구별한다.
- 설명용 예시 · 동일 사업자번호를 쓰는 두 사업장 중 하나의 인증서를 확보했다면 다른 사업장까지 인증됐다고 기록하지 않는다.
- 기능명세 확정 전 확인 범위 · [연동] 실제 ERP 코드에서 특정 사업장·모델까지 연결할 수 있는 경우의 대사. 귀속 불명 시 대기는 이미 정해졌다.
- 연관 기능 ID · SUP-02, SUP-05, OPS-03

**기능명세 이관**

- 연관 기능 ID · SUP-02, SUP-05, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · SUP-02는 조건별 근거에서 모델·사업장·출처·기준일을 확인한다. SUP-05는 관측의 고객사·유효기간·재확인 시각, OPS-03은 고객사별 원본 참조를 관리한다.
- 추가·정정할 내용 · 동일 사업자번호 행 보존, ERP별 식별 범위와 귀속 대기, 모델별 속성·증빙 및 수집/기준 시점 구별을 구체화한다.
- 추가로 정할 내용 · 외부 거래처의 안정적 식별자·사업장 코드, 원문 재조회와 이전 근거의 참조 방식.
  OPEN-14의 고객사 전용 거래 DB 상세는 업무 담당자와 협의한다. 구판 v4.4의 7개 테이블은 참고 설계다.
- 기존 기능명세 위치 · SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)
  SUP-05 · 업체별 갱신 선점과 관측 공개 (60행)
  OPS-03 · 업무 기록과 원본 추적 (101행)
- 기존 추적표 행 · 100

### DB-04 · PR 품목행의 평가 기록

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 PR 품목행과 업체별로 평가할 때의 근거·판정, 추천 당시 순위·사유, 재평가 전후의 기록과 실제 RFQ 대상 선택을 각각 조회할 수 있다. 계약 검토는 담당자의 의사와 후속 경로까지 남긴다.
- 필수 수용 조건 · DAT-06의 사업자 상태와 SUP-02의 고객사 ERP 거래 상태·조회 장애를 따로 남긴다. SUP-13의 기본 적격성·명시적 필수 조건과 기술·공급 역량·안정성·거래 적합성의 근거·확인 시각, 미확인·미충족과 이번 추천에서 제외한 사유를 조회할 수 있다. 추천 조회만으로 선정 기록이 생기지 않는다. SUP-12에서 판단한 계약 적용 범위와 근거, 담당자의 선택·거절·미응답, 계약 조회 실패·적용 불명·일부 충족·확인된 무계약과 그때의 경로 또는 대기 사유를 해당 품목행에서 다시 확인할 수 있다.
- 연관 기능 ID · SUP-01, SUP-02, SUP-04, SUP-06, OPS-03

**기능명세 이관**

- 연관 기능 ID · SUP-01, SUP-02, SUP-04, SUP-06, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · SUP-01·02는 업체 후보와 상태·근거, SUP-04·06은 추천 순위·실제 선택·재평가 이력, OPS-03은 고객사별 업무 행과 근거를 기록한다.
- 추가·정정할 내용 · 구판의 고객사 필수·참고 평가 정책 버전 가정을 걷어내고 현재 적격 조건과 확인 시점을 보존한다. 계약 조회·전량/일부·의사와 실제 경로, 거래 상태 조회 장애로 제외한 업체를 각각 기록한다.
- 추가로 정할 내용 · 계약 근거·사용자 의사·추천 조회·실제 선택을 연결하는 이력 구조.
- 기존 기능명세 위치 · SUP-01 · 후보 업체 추출 (52행)
  SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)
  SUP-04 · 재판정·추천과 RFQ 대상 저장 (58행)
  SUP-06 · 추가 조건 재추천과 근거 추가 요청 (62행)
  OPS-03 · 업무 기록과 원본 추적 (101행)
- 기존 추적표 행 · 101

### DB-06 · RFQ별 업체 상태

**PO 요구사항명세서**

- PO 요구사항 · RFQ-01에 따라 각 RFQ 기록에서 연결된 한 PR 품목행과 당시 구매 조건을 다시 확인할 수 있다. 구매 담당자는 해당 RFQ에서 업체별 발송·회신·견적·독촉 이력과 PR 변경 뒤 취한 조치를 추적할 수 있다.
- 필수 수용 조건 · RFQ 유형·업체·발송 상태와 참조·회신 기한·회신 여부, 원본·첨부·독촉 이력을 보존한다. 한 업체의 회신·견적·독촉 상태가 다른 업체를 갱신하지 않는다. PR 변경·삭제 뒤에도 발송 이력, 담당자의 통지·변경·취소 결정, 변경 발송을 위해 새로 받은 승인을 확인할 수 있다.
- 설명용 예시 · A사가 수신 확인만 보내면 A사의 회신은 확인되지만 견적은 대기다. B사의 회신 대기는 그대로다.
- 연관 기능 ID · RFQ-01, RFQ-03, RFQ-06, OPS-02, OPS-03

**기능명세 이관**

- 연관 기능 ID · RFQ-01, RFQ-03, RFQ-06, OPS-02, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · RFQ-01은 초안과 PR 행 연결, RFQ-03은 업체별 전송 상태, RFQ-06은 회신 기한과 지연, OPS-02·03은 메일 원문과 업무 행 추적을 다룬다.
- 추가·정정할 내용 · 복수 PR·품목행 묶음과 ERP 메일 시각 가정을 각각 한 품목행·독립 메일 수신 시각으로 고치고, 업체별 상태 및 변경 통지·승인 이력을 보존한다.
- 추가로 정할 내용 · 메일 시스템 발송·수신 참조와 업무 버전 간 대응.
- 기존 기능명세 위치 · RFQ-01 · 업체별 RFQ 초안 생성·수정 (64행)
  RFQ-03 · 업체별 발송 결과 확인 (68행)
  RFQ-06 · 회신 마감과 지연 견적 (74행)
  OPS-02 · 메일 송수신 연동 계약 (99행)
  OPS-03 · 업무 기록과 원본 추적 (101행)
- 기존 추적표 행 · 103

### DB-07 · 메일 원본과 회신 식별

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 독립 메일 시스템에서 받은 회신을 고객사·메일함·메시지별로 구별하고 원문 또는 재조회 참조와 처리 상태를 보존한다. 중단 뒤에도 같은 회신을 누락하거나 두 번 반영하지 않고 이어서 처리한다.
- 필수 수용 조건 · 저장된 회신과 다음 조회 지점이 일치해야 하며 늦게 끝난 이전 조회가 최신 지점을 덮어쓰지 않는다. RFQ-06·RFQ-07에 따라 귀속이 모호한 회신은 허용된 원문 또는 재조회 참조, 후보와 처리 상태가 남으며 열람 가능한 후보만 확인할 수 있다. 확인 전에는 견적 연결이 생기지 않고, 확인 뒤에는 RFQ-08에 따라 동일 회신을 다시 조회해도 해당 PR 품목행·업체와의 연결은 한 건으로 남는다.
- 기능명세 확정 전 확인 범위 · [연동] 장애 중단·재시작을 실제 메일에서 재현해 누락·중복을 대조하는 조건.
- 연관 기능 ID · RFQ-04, OPS-02, OPS-03

**기능명세 이관**

- 연관 기능 ID · RFQ-04, OPS-02, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · RFQ-04는 고객사·메일함·메시지 키로 중복을 거르고 모호한 회신을 확인 대기로 둔다. OPS-02는 수신 페이지·다음 위치 저장, OPS-03은 원문과 업무 행 참조를 다룬다.
- 추가·정정할 내용 · ERP 메일함 가정을 고치고 독립 메일함 단위 조회 복구, 오래된 조회의 위치 역행 방지와 권한 내 후보 확인 뒤 한 번만 반영을 연결한다.
  원본이 고객사에서 격리돼 제공되지 않으면 허용 범위에서 재조회 참조와 처리 상태로 회신을 추적한다. 발신자가 발송 사실을 확인했더라도 고객사가 차단한 첨부는 그 사실만으로 사용하지 않는다.
- 추가로 정할 내용 · 실제 메일함의 메시지 식별·페이지 및 조회 지점 재사용 계약.
  메일함별 실제 제공 상태, 권한, 차단·해제 시점과 대체본 조회를 확인한다.
- 기존 기능명세 위치 · RFQ-04 · ERP 회신 조회·매칭 (70행)
  OPS-02 · 메일 송수신 연동 계약 (99행)
  OPS-03 · 업무 기록과 원본 추적 (101행)
- 기존 추적표 행 · 104

### DB-08 · 견적 버전과 비교 결과 연결

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 품목행·업체별로 견적 원본과 버전, 당시 비교에 실제로 쓴 기준·값·근거·보류 사유를 추적해 결과를 재현할 수 있다. 이후 견적이나 비교 기준이 달라져도 과거 원본·비교·제외·협상 이력을 사내에 보존한다.
- 필수 수용 조건 · 최초·중간 수정·최종 유효 견적, 추출값·원문 위치·확인 상태를 구별한다. 귀속이 모호하면 원문과 후보를 남기고 확인된 행만 연결한다. 최신본이 불분명하면 QTE-03에 따른 해당 비교와 QTE-10에 따른 종전 승인본의 ERP 인계 보류 기록이 남는다. 납기는 원문, 산정 시의 가정 발주일·재현 가능한 영업일 달력·예상 입고일 또는 산정 불가 사유를 보존한다. 같은 요청 수량의 단가와 실제로 적용한 금액 기준, 할인 후 물품 금액·VAT·필수 부대비의 원문 및 포함·별도·무료·미확인 상태를 견적 버전에 연결한다. QTE-04·QTE-05에 따라 총액을 비교하는 경우 필수 비용 미확인으로 보류된 해당 총액과 근거를 재조회할 수 있고, 확인된 물품 금액·납기와 타 업체 유효 결과는 보존된다.
- 미정 사항·작업 전제 · OPEN-28. 구매 총액을 기본으로 삼고 PR별로 물품 금액과 전환하는 사용자 작업안은 QTE-04에서 팀 재검토한다. 혼합 VAT 견적의 물품 금액 표기 기준도 미확정이다.
- 기능명세 확정 전 확인 범위 · [제품] 팀 채택 후 기본 및 기준 전환·혼합 VAT의 이력·금액 기대값만 확정한다. 실제 적용 기준과 원문 보존은 가능하다.
- 연관 기능 ID · QTE-01, QTE-05, HOF-05, OPS-03

**기능명세 이관**

- 연관 기능 ID · QTE-01, QTE-05, HOF-05, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · QTE-01은 추출 근거·원문·버전을, QTE-05·HOF-05는 수정·늦은 견적과 이전 승인/비교를, OPS-03은 행·버전·원본 참조를 다룬다.
- 추가·정정할 내용 · 기존 QTE-04·05 이관의 계산 기능 QTE-02와 연결해 달력의 당시 기준, 금액 기준 전환·비용 원문·부분 보류·재산정 전후 결과를 버전별로 조회하도록 구체화한다.
- 추가로 정할 내용 · 영업일 달력 버전 또는 복원 가능한 참조, 비용별 원문 위치와 이력 조회 형식.
- 기존 기능명세 위치 · QTE-01 · 견적 원본 추출과 버전 확정 (76행)
  QTE-05 · 협상 발송과 수정 견적 반영 (85행)
  HOF-05 · 인계 이후 수정 견적 접수 (95행)
  OPS-03 · 업무 기록과 원본 추적 (101행)
- 기존 추적표 행 · 105

### DB-09 · 승인 당시 내용 보존

**PO 요구사항명세서**

- PO 요구사항 · 메일 발송과 ERP 반영의 승인자·시점·대상·내용·버전을 당시 상태로 보존한다. COM-09에 따라 변경본을 새로 승인하면 이전 승인과 구별해 조회할 수 있어야 한다.
- 필수 수용 조건 · 메일의 업체별 수신처·본문·첨부, ERP 견적의 PR 품목행·업체·견적 버전·승인 당시 전송 내용을 조회할 수 있다. ERP-03의 최초·최종 견적 유형별 승인 대상 묶음과 선정 결과의 명시적 승인 기록이 구별된다. 선정 승인 기록에서 품목행·선정 업체·근거·승인 버전과 경쟁 경로의 견적 버전 또는 계약 경로의 적용 계약을 다시 확인할 수 있다. 계약 진행 의사와 별도로 받은 선정 쓰기 승인의 시점·주체가 구별된다.
- 연관 기능 ID · SYS-05, HOF-02, OPS-03

**기능명세 이관**

- 연관 기능 ID · SYS-05, HOF-02, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · SYS-05는 실행 시 승인본과 실제 내용을 대조한다. HOF-02는 PR·업체·견적 버전별 묶음 승인·거절·철회를, OPS-03은 승인 당시 내용과 원본 참조를 다룬다.
- 추가·정정할 내용 · 최초·최종·선정의 명시적 유형, 계약 경로의 적용 계약, 경쟁 경로의 견적·선정 근거를 승인 시점의 변경 불가 이력에 연결한다.
- 추가로 정할 내용 · 승인 이력과 동일 견적의 외부 단일 등록을 대응시키는 방식.
- 기존 기능명세 위치 · SYS-05 · 승인 버전 대조 (14행)
  HOF-02 · 최신 견적 묶음 승인 (89행)
  OPS-03 · 업무 기록과 원본 추적 (101행)
- 기존 추적표 행 · 106

### DB-10 · 외부 실행 결과 연결

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 외부 실행의 원 요청·대상·버전과 실제 결과를 연결해 추적한다. ERP 견적·선정의 승인 이력과 ERP-05에서 확인한 실제 수신 이력을 품목행·업체·유형별로 구별해 조회할 수 있어야 한다.
- 필수 수용 조건 · 대상별 요청 식별자·외부 참조, 최초 실행·마지막 확인 시각, 성공·실패·확인 대기를 보존한다. ERP-05에서 대조한 최초·최종 견적 버전 또는 선정 결과·근거와 경쟁 견적 버전이나 적용 계약을 다시 조회할 수 있다. 접수번호나 건수만 확인되거나 내용이 다르면 해당 대상·묶음의 대기가 남는다. ERP-06에 따라 일부만 확인됐을 때는 확인된 대상의 수신 근거와 미확인분의 기존 조회 참조가 함께 남고, 마지막 대상까지 일치한 뒤의 묶음 완료 이력을 구별할 수 있다.
- 기능명세 확정 전 확인 범위 · [연동] 각 ERP의 실제 결과 물증·조회 기간·부분 수신 정상 사례. 참조번호만 있을 때 대기는 이미 명세화 가능하다.
- 연관 기능 ID · SYS-03, RFQ-03, HOF-04, OPS-03

**기능명세 이관**

- 연관 기능 ID · SYS-03, RFQ-03, HOF-04, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · SYS-03은 요청 키·기존 상태·외부 참조를, RFQ-03은 업체별 발송 상태를, HOF-04는 승인과 업체별 ERP 접수를, OPS-03은 승인·접수의 행별 추적을 다룬다.
- 추가·정정할 내용 · 접수번호만 확보한 경우의 미확인 판정과 유형·버전·선정 근거 대사, 확인분 보존 및 묶음 완료 조건을 구체화한다.
- 추가로 정할 내용 · 도담·VDF가 실제로 반환하는 건별 참조·원문 범위와 재조회 가능 기간.
- 기존 기능명세 위치 · SYS-03 · 실행 멱등성과 감사 (10행)
  RFQ-03 · 업체별 발송 결과 확인 (68행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)
  OPS-03 · 업무 기록과 원본 추적 (101행)
- 기존 추적표 행 · 107

### NFR-D01 · 응답 성능

**PO 요구사항명세서**

- PO 요구사항 · 채팅은 요청부터 첫 응답 표시 시작까지 3초, 추천이 필요한 PR은 등록부터 백그라운드 추천 완료까지 10분, 비교표는 계산 요청부터 계산 완료까지 1초를 목표로 한다. 업무별 지연·처리량을 측정해 목표를 조정할 수 있다.
- 필수 수용 조건 · 세 업무의 시작·종료를 따로 측정한다. 추천이 필요 없는 계약 PR은 추천 집계에서 제외한다. PR 등록 시각을 입증하지 못하면 그 건의 10분 목표 판정만 보류하고 후속 이벤트 수신 시각을 대신 쓰지 않는다. 목표 초과는 측정 결과로 기록하며 업무를 중단시키지 않는다.
- 미정 사항·작업 전제 · 운영 부하에서 달성 여부와 최종 합격선은 실측 후 검토한다.
- 기능명세 확정 전 확인 범위 · [운영] 운영 부하에서의 최종 합격·고객사 서비스 수준 판정
- 연관 기능 ID · SYS-08

**기능명세 이관**

- 연관 기능 ID · SYS-08
- 기존 기능명세 v0.4에 있는 내용 · SYS-08은 단계별 시작·종료·추적 시각, 목표 초과·측정값 누락을 기록하고 목표를 측정 후 조정한다.
- 추가·정정할 내용 · 추천 미실행 건을 집계에서 제외하고 등록 시각을 입증할 수 없는 건은 판정 보류로 구별한다. 지연·처리량과 제외·보류 건을 같은 측정 범위로 집계한다.
- 추가로 정할 내용 · 부하·표본·시계 기준과 ERP 등록 시각을 입증할 근거.
- 기존 기능명세 위치 · SYS-08 · 응답 시간 측정 (20행)
- 기존 추적표 행 · 77

### NFR-D04 · LLM 장애 전환과 업무 복구

**PO 요구사항명세서**

- PO 요구사항 · 모델 장애 때 벤핏은 중복 업무 없이 허용된 복구 단계로 전환한다. 검증된 대체 모델의 결과에는 이를 표시하고 승인 전에 담당자가 다시 확인한다. 모든 단계가 실패해도 확인된 비교 결과와 저장된 업무는 보존한다.
- 필수 수용 조건 · 일시 오류일 때만 같은 요청 키·같은 모델로 간격을 늘려 최대 두 번 재시도한다. 재시도 실패나 서울 리전 장애·용량 부족 시 고객사가 허용한 경우에만 같은 Bedrock 모델을 다른 아시아·태평양 리전에서 사용한다. 교차 리전이 허용되지 않으면 그 단계를 건너뛴다. 교차 리전 불허·전환 실패나 모델 장애·지원 종료 시에는 같은 평가 세트로 사전 검증한 대체 모델만 사용한다. 모두 실패하면 검증된 코드 비교 결과·대기 지점을 남기고, 근거 있는 추천을 제공할 수 없는 단계만 보류해 사유를 표시한다. 장애 중 RFQ 전 노출은 SUP-07, 최종 업체 범위는 ERP-01, 마지막 정상 미러와 최신화 표시는 DAT-04를 따른다. 전환 이력을 확인하고 복구 후 유효한 단계만 재개한다.
- 미정 사항·작업 전제 · 고객사별 허용 리전과 사전 평가를 통과한 대체 모델, 실제 장애 전환·복원 결과를 확인해야 한다. 연속 실패 시 앞 단계를 건너뛸 임계·시간은 설정·시험 대상이다.
- 기능명세 확정 전 확인 범위 · [운영] 특정 고객사에서 허용된 리전·대체 모델로 복구했다는 운영 판정
- 연관 기능 ID · SYS-10, OPS-07

**기능명세 이관**

- 연관 기능 ID · SYS-10, OPS-07
- 기존 기능명세 v0.4에 있는 내용 · SYS-10은 동일 키 재시도·연속 실패 시 앞 단계 임시 생략·고객사별 리전·대체 모델 표시와 하네스 전환 기록을, OPS-07은 EKS 2개 AZ·서비스별 파드 2개 이상·SQS DLQ·RDS 자동 백업 및 특정 시점 복구를 정의한다.
- 추가·정정할 내용 · 구판의 전체 후보 목록 공개를 고쳐 RFQ 전후 적격·유효 대상과 추천 보류를 나눈다. 중앙 RDS 단일 AZ와 시험 전용 보조 NAT·대기 RDS를 운영 구성과 구별한다.
- 추가로 정할 내용 · 고객사의 실제 리전 허용, 구간별 실패 기준·우회 시간·전환 기록, 대체 모델 검증과 복원 시험.
- 기존 기능명세 위치 · SYS-10 · LLM 장애 3단계 전환 (23행)
  OPS-07 · 코드형 인프라 설치 (109행)
- 기존 추적표 행 · 80

### NFR-D05 · 관측성과 감사 정보 보호

**PO 요구사항명세서**

- PO 요구사항 · 운영자는 세션·턴별 모델 호출·도구 실행·비용, 서비스 간 요청, 인프라 지표와 경보를 추적할 수 있어야 한다. 업무 감사와 장애·성능 관측은 목적과 접근 권한을 분리한다.
- 필수 수용 조건 · 도구 실패는 실패로 기록한다. 원인에 관계없이 사람 확인 필요 상태가 되면 권한 있는 담당자가 보호된 알림에서 작업과 사유를 식별할 수 있어야 한다. 업무 정보는 필요한 최소 범위만 남기고 원문이 필요하면 보호 저장소를 참조한다. 인증 비밀·권한 밖 원문은 기록·알림에 노출하지 않고 고객사 전용 로그를 중앙에 보내지 않는다. 요청자·승인자·실행 서비스·에이전트·도구·대상 버전·결과의 감사 추적은 COM-11을 따른다. 장애·성능 로그에는 TMP-10-OPEN22-D-06의 운영 목적별 보존 기준을 적용한다.
- 연관 기능 ID · SYS-11

**기능명세 이관**

- 연관 기능 ID · SYS-11
- 기존 기능명세 v0.4에 있는 내용 · SYS-11은 세션·턴 ID와 OpenTelemetry, Phoenix의 LLM·도구·비용, Jaeger의 요청 흐름, CloudWatch의 지표와 사람 확인 필요 등 경보를 정의한다.
- 추가·정정할 내용 · 감사와 관측의 권한·저장 경계, 보호 원문 참조, 실패 사건과 알림 발송 조건·권한 있는 수신자를 연결한다.
  장애·성능 기록에는 운영 목적에 따른 보존기간을 적용하고 감사·보안 기록에는 해당 정책을 적용한다.
- 추가로 정할 내용 · 마스킹, 보존·삭제·위변조 통제와 실제 알림 내용 및 수신 경로.
  운영·보안 담당과 기록 유형별 만료 기준을 정한다.
- 기존 기능명세 위치 · SYS-11 · 세션·턴 추적과 관측 (25행)
- 기존 추적표 행 · 81

### NFR-D06 · 데이터 처리 리전과 보호

**PO 요구사항명세서**

- PO 요구사항 · 고객사의 거래·견적·요청 문장, 전용 추가 정의·수집 결과와 로그는 고객사 범위에서 보호한다. 원문과 결과는 사내에 저장하고 고객사 Bedrock에는 해석·추출·설명에 필요한 최소 항목만 전달한다.
- 필수 수용 조건 · 필터·환산·금액 계산은 코드가 수행하며 수치의 입력·출력은 QTE-04·05와 OPS-11을 따른다. 평상시 LLM 처리 장소는 서울 리전이다. NFR-D04 장애 전환에서 고객사가 허용한 경우에만 다른 아시아·태평양 리전을 사용한다. 중앙 배치는 LLM을 사용하지 않으며 중앙·타 고객사·허용되지 않은 외부 서비스로 고객사 업무 자료를 보내지 않는다. ERP·API 키는 보호된 비밀 저장소에서 관리하고 로그에 남기지 않는다.
- 연관 기능 ID · SYS-12

**기능명세 이관**

- 연관 기능 ID · SYS-12
- 기존 기능명세 v0.4에 있는 내용 · SYS-12는 입력 허용 항목, 사내 RDS·S3 저장, 서울 리전과 예외 전환, Secrets Manager 키 관리, 허용 밖 항목·목적지 차단을 정의한다.
- 추가·정정할 내용 · 중앙 배치 LLM 미사용과 전용 추가 정의·수집 결과·로그에도 같은 경계를 적용한다. 승인된 장애 단계와 평상시 리전 행위를 분리한다.
- 추가로 정할 내용 · 실제 고객사 계정·리전 허용과 출처 계약, 토큰·비밀·첨부·백업 접근 검증.
- 기존 기능명세 위치 · SYS-12 · LLM 전달 항목 제한과 처리 리전 (26행)
- 기존 추적표 행 · 82

### NFR-D07 · 코드형 인프라

**PO 요구사항명세서**

- PO 요구사항 · 운영자는 고객사 사내와 중앙 인프라를 코드로 재현하고 각각 독립적으로 변경·배포할 수 있다. 새 고객사는 고객사별 변수만 바꿔 같은 구성을 설치한다.
- 필수 수용 조건 · 변경 전 비용 영향을 확인하고 배포 단계별 적용 버전과 실제 구성을 확인한다. 시험·평가 기준에 미달하면 배포를 중단하며 검증된 상태로 복구할 수 있어야 한다. 코드에 목표 구성이 적혀 있어도 실제 설치와 정상 운영 여부는 배포 후 확인한다.
- 연관 기능 ID · OPS-07

**기능명세 이관**

- 연관 기능 ID · OPS-07
- 기존 기능명세 v0.4에 있는 내용 · OPS-07은 Terraform 고객사·중앙 루트와 변수, plan/apply 결과·적용 버전, 가용성 구성과 평가 점수 하락 시 배포 차단을 정의한다.
- 추가·정정할 내용 · 사내·중앙 state를 분리하고 공통 모듈을 재사용하는 구조, 실제 배포 구성 대조와 검증 상태 복구 절차를 명시한다.
- 추가로 정할 내용 · 운영 배포 도구와 단계별 점검·복구 시험, 실제 사용 계정·환경의 설치 증거.
- 기존 기능명세 위치 · OPS-07 · 코드형 인프라 설치 (109행)
- 기존 추적표 행 · 83

### NFR-D09 · 시스템 자원 접근 통제

**PO 요구사항명세서**

- PO 요구사항 · 각 시스템 구성 요소에는 업무 수행에 필요한 최소한의 접근 및 실행 권한만 부여한다. 구성 요소별 접근 권한을 분리해 특정 구성 요소가 침해돼도 다른 시스템 자원의 무단 접근과 실행을 제한한다.
- 필수 수용 조건 · 구성 요소별 허용 자원·역할로 접근과 실행을 확인한다. 한 구성 요소가 전달한 신원·권한 주장만으로 다른 구성 요소의 허용 밖 조회·쓰기가 이루어지지 않아야 한다. 하네스·업무 백엔드·ERP 각자의 검사 범위는 COM-03·COM-10을 따른다.
- 연관 기능 ID · 소관 후보 · SYS-06, SYS-02, OPS-01

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-06, SYS-02, OPS-01
- 기존 기능명세 v0.4에 있는 내용 · SYS-06은 에이전트별 도구·호출 상한·출력 형식을 검사하고 SYS-02는 현재 권한을 확인한다. OPS-01은 ERP별 검증 주체와 권한 부족·미지원 결과를 구분한다.
- 추가·정정할 내용 · 하네스 허용을 백엔드나 ERP 권한으로 간주하지 않도록 각 계층의 별도 인증·검증과 조회 전용 주체의 무단 쓰기 거절을 연결한다.
- 추가로 정할 내용 · 역할·구성 요소별 권한표, 고객사 실제 인증 원천과 독립적인 접근 거부 시험.
- 기존 기능명세 위치 · SYS-06 · 하네스 실행 상한·출력 검증 (16행)
  SYS-02 · 인증·권한·재개 (8행)
  OPS-01 · ERP 어댑터 등록·계약 변환 (97행)

### NFR-D10 · 누적 세션 검색·열람의 성능 측정

**PO 요구사항명세서**

- PO 요구사항 · 운영자는 기록량과 동시 조회량에 따른 기본 목록·상세 및 지원하는 세션 검색의 지연·처리량을 측정할 수 있어야 한다. 시험에도 실제 열람권과 부분 제공 조건을 적용한다.
- 필수 수용 조건 · TMP-10-OPEN22-D-02의 기본 목록·검색과 TMP-10-OPEN22-D-05·TMP-10-OPEN22-D-08의 권한 혼합 사례에서 지연·완료·오류·처리량·자원 사용을 구분해 기록한다. 권한 검사를 생략하거나 차단할 정보가 노출된 결과는 유효 표본에서 제외한다. 조회 부하 시험만으로 이어쓰기나 외부 쓰기가 발생하지 않는지 확인한다.
- 미정 사항·작업 전제 · 기록량·동시 부하·응답 목표·허용 저하는 운영·제품 담당 결정 및 실험 대상이다. 측정할 검색 기능 범위는 TMP-10-OPEN22-D-02의 사용자 작업 기준을 따른다.
- 기능명세 확정 전 확인 범위 · [운영] 특정 부하에서 세션 목록·상세·검색의 최종 합격 여부
- 연관 기능 ID · 소관 후보 · SYS-08, SYS-11

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-08, SYS-11
- 기존 기능명세 v0.4에 있는 내용 · SYS-08은 기존 세 업무의 단계별 시각과 측정 불가를 구별하고 SYS-11은 요청 흐름과 인프라 지표를 수집한다.
- 추가·정정할 내용 · 권한 검사를 켠 실제 목록·상세·TMP-10-OPEN22-D-02에서 적용한 검색 조건을 별도 측정 대상으로 추가하고 정상·부분 실패·오류와 자료량별 지연·처리량을 대조한다.
- 추가로 정할 내용 · 부하 표본·페이지 조건·동시 사용자 분포와 실제 성능에 근거한 목표값.
- 기존 기능명세 위치 · SYS-08 · 응답 시간 측정 (20행)
  SYS-11 · 세션·턴 추적과 관측 (25행)

### NFR-D11 · 복원 후 업무 이력과 재개

**PO 요구사항명세서**

- PO 요구사항 · 복원 뒤 운영 담당자는 사내 서비스·업무 저장소·중앙 미러별로 사용 가능한 업무와 유실 범위를 확인할 수 있어야 한다. 보존 대상, 당시 승인과 외부 실행 결과를 대조하고 현재 권한·승인·상태·외부 결과가 확인된 범위만 재개한다.
- 필수 수용 조건 · 복구에 걸린 시간과 어느 시점까지 자료를 되살렸는지를 기록한다. 이전에 확인된 결과와 이력은 보존하고 승인 또는 외부 처리 여부가 불명확한 대상의 신규 쓰기는 보류한다. 한 대상의 대기 상태와 정상 복원된 다른 업무를 구별한다. 원문과 백업 복사본에도 고객사 분리·현재 권한·법령 및 고객사 보존 예외를 적용한다.
- 미정 사항·작업 전제 · RTO(복구시간 목표)·RPO(허용 데이터 유실 범위)·가용률의 목표값과 운영 담당 수용은 미결이다.
- 기능명세 확정 전 확인 범위 · [운영] 실제 복구 소요·유실과 가용률이 운영 합격선에 드는지, 예외 자료 복원/파기를 허용하는지
- 연관 기능 ID · 소관 후보 · OPS-07, SYS-04, DAT-02

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · OPS-07, SYS-04, DAT-02
- 기존 기능명세 v0.4에 있는 내용 · OPS-07은 자동 백업·특정 시점 복구, SYS-04는 외부 결과 불명 시 기존 참조 대사와 확인분 보존을 다룬다. DAT-02는 중앙 장애 시 마지막 정상 미러 사용을 정의한다.
- 추가·정정할 내용 · 저장 상태 복원과 실제 승인·외부 결과 대사를 결합하고 사내 업무·업무 저장소·중앙 미러마다 가능한 조회와 보류할 쓰기를 명시한다.
- 추가로 정할 내용 · 복원 시험의 사례·측정 지점, 고객사별 백업·원문 보존 예외와 운영 인수 기준.
- 기존 기능명세 위치 · OPS-07 · 코드형 인프라 설치 (109행)
  SYS-04 · 외부 실행 오류 복구 (12행)
  DAT-02 · 공통 데이터 사내 미러링 (30행)

### OPS-02 · 업무 데이터 식별과 추적

**PO 요구사항명세서**

- PO 요구사항 · 권한 있는 담당자는 고객사 PR의 한 품목행에서 해당 업체의 견적 원본, 당시 승인과 ERP 수신 결과까지 같은 업무의 이력으로 추적할 수 있다.
- 필수 수용 조건 · 품목행에 업체와 근거의 적용 모델·사업장, RFQ, 메일 원본, 견적·승인 버전과 실행 요청을 연결한다. 각 업체의 대기·성공·실패가 구별되어야 한다. 연결이 모호하면 원본과 다른 확인분을 보존하고 해당 건의 비교·승인·인계를 보류한다.
- 설명용 예시 · 같은 PR에 같은 품목이 두 번 있어도 어떤 품목행에 온 견적인지 구별할 수 있다.
- 연관 기능 ID · OPS-03

**기능명세 이관**

- 연관 기능 ID · OPS-03
- 기존 기능명세 v0.4에 있는 내용 · OPS-03은 고객사·PR·벤핏/ERP 품목행·업체, 메일 참조, 견적 버전, 승인·접수를 연결하고 행이 모호하면 해당 인계를 보류한다.
- 추가·정정할 내용 · 고객사·메일함·메시지 조합과 모델/사업장 근거, 승인 버전·실행 요청 키, 업체별 결과를 따라가는 대조를 추가한다.
- 추가로 정할 내용 · ERP 원본 행과 메일 원본의 참조 형식은 대상별로 확인한다.
- 기존 기능명세 위치 · OPS-03 · 업무 기록과 원본 추적 (101행)
- 기존 추적표 행 · 86

### OPS-05 · ERP 품목 조회 계약

**PO 요구사항명세서**

- PO 요구사항 · 요청자는 고객사 ERP에서 요청 품목을 찾아 정확한 품목코드와 주문 단위를 확인할 수 있다.
- 필수 수용 조건 · 품목명·규격 또는 ERP 코드로 조회하면 후보의 코드·표준명·규격·주문 단위와 제공 가능한 포장 규격을 확인할 수 있다. 다중 후보, 검색 무결과, 확인된 품목 미등록, 권한 거절·장애를 각각 구별한다. 포장 정보가 제공되지 않으면 미확인으로 반환해 PR-02·PR-03의 품목·수량 확인에 연결한다.
- 기능명세 확정 전 확인 범위 · [연동] 해당 ERP의 실품목에 대해 어떤 환산 수량을 등록할 수 있는지
- 연관 기능 ID · INT-02, OPS-01

**기능명세 이관**

- 연관 기능 ID · INT-02, OPS-01
- 기존 기능명세 v0.4에 있는 내용 · INT-02는 코드·표준명·규격·주문 단위와 가능한 포장 정보를 반환하며 다중 후보·무결과·조회 실패를 구분한다. OPS-01은 ERP별 권한 거절 및 상세 확인 불가를 구분한다.
- 추가·정정할 내용 · ERP별 포장값과 주문 단위를 구분하고 미등록 시 고객사 마스터 절차, 포장 근거가 없을 때의 낱개 수량 확인을 PR-02·03과 대조한다.
- 추가로 정할 내용 · 고객사별 포장 정보 제공 범위와 등록 허용 정밀도를 확인한다.
- 기존 기능명세 위치 · INT-02 · ERP 표준 품목 조회 (38행)
  OPS-01 · ERP 어댑터 등록·계약 변환 (97행)
- 기존 추적표 행 · 89

### OPS-06 · ERP PR 등록·조회 계약

**PO 요구사항명세서**

- PO 요구사항 · 요청자는 ERP 등록을 요청한 PR의 번호와 품목행을 확인하거나 등록이 거절된 이유를 확인할 수 있다.
- 필수 수용 조건 · ERP에 보낼 고객사·품목코드·검증 수량·단위·희망 입고일을 확인한다. 원 제출에 대응하는 PR 번호·품목행과 ERP의 명시적 거절 사유를 구별해 반환한다. 응답 유실은 안전한 참조로 해당 제출을 다시 조회해 원 요청과 대조한다. 연결이 불명확하면 PR-08에 따라 그 제출만 확인 대기로 두며 유사 PR 자동 연결·추가 등록·등록 완료 통지가 없어야 한다.
- 미정 사항·작업 전제 · 고객사별 등록 키·대체 가능한 외부 참조, 원 요청과 PR 품목행을 유일하게 확인할 조회 권한·결과는 실제 계약과 실증이 필요하다.
- 기능명세 확정 전 확인 범위 · [연동] 응답 유실·처리 중 취소 후 해당 PR 실등록/미등록 또는 안전한 재등록 허용 판정
- 연관 기능 ID · INT-05, OPS-01

**기능명세 이관**

- 연관 기능 ID · INT-05, OPS-01
- 기존 기능명세 v0.4에 있는 내용 · INT-05는 제출 키의 기존 실행 확인, ERP 번호·품목행 보존, 거절 사유와 초안 유지, 응답 유실 시 ERP 키나 참조로 조회하는 처리를 둔다. OPS-01은 쓰기 성공·거절·확인 대기를 구분한다.
- 추가·정정할 내용 · 고객사별 등록 요청 키와 결과 재조회용 외부 참조를 구분하고, 동일 제출과 품목행을 특정하기 전 완료 사건을 발행하지 않도록 연결한다.
- 추가로 정할 내용 · 도담·VDF 및 도입 ERP의 안전한 조회 참조와 미처리 확인 방법을 실증한다.
- 기존 기능명세 위치 · INT-05 · ERP 등록과 결과 확정 (44행)
  OPS-01 · ERP 어댑터 등록·계약 변환 (97행)
- 기존 추적표 행 · 90

### OPS-07 · 업무 상태 조회 계약

**PO 요구사항명세서**

- PO 요구사항 · 요청자는 본인 PR의 최신 진행 상태와 관련 시각을, 구매 담당자는 담당 범위의 PR과 업체별 발송·회신·승인 대기 상태 및 관련 시각을 확인할 수 있다.
- 필수 수용 조건 · PR-11·BRF-03에 따라 요청자에게는 본인 PR의 상태·관련 시각, 구매 담당자에게는 담당 범위의 품목행·업체별 상태·관련 시각을 반환한다. BRF-05에 따른 부분 조회에서는 현재 권한이 확인되고 안전하게 구분되는 결과와 실패 범위, 마지막 정상 자료의 기준 시점·최신화 실패를 확인한다. 권한 밖이거나 권한을 알 수 없는 대상은 존재와 건수도 반환하지 않는다.
- 연관 기능 ID · INT-06, BRF-01, OPS-01

**기능명세 이관**

- 연관 기능 ID · INT-06, BRF-01, OPS-01
- 기존 기능명세 v0.4에 있는 내용 · INT-06은 본인 PR 소유관계와 모호한 후보, BRF-01은 담당자 범위의 대기 목록·부분 실패, OPS-01은 ERP 거절·상세 확인 불가를 구분한다.
- 추가·정정할 내용 · 역할별 상태·관련 시각, 정상분과 이전 자료의 기준 시점 및 최신화 실패를 반환 결과에 연결한다.
- 기존 기능명세 위치 · INT-06 · 내 구매요청 상태 (46행)
  BRF-01 · 새 PR 알림과 업무 목록 (48행)
  OPS-01 · ERP 어댑터 등록·계약 변환 (97행)
- 기존 추적표 행 · 91

### OD-N02 · 자동 업무 기동과 재개 권한

**PO 요구사항명세서**

- PO 요구사항 · 직접 요청, 자동 업무 및 중단 후 재개는 각각 실행할 주체와 대상이 현재 허용된 범위에서만 진행한다.
- 필수 수용 조건 · 사용자 직접 요청과 서비스 주체의 사건·일정 실행에서 실제 주체와 허용 범위를 COM-02·COM-03에 대조한다. 중첩·누락·지연 시 기존 상태와 유효한 미처리분을 구분하고, 반복·통제 위반 시 확인된 결과를 보존한다(COM-06·COM-10). 세션 만료나 권한 철회 뒤에는 COM-04·COM-09에 따라 직접 접수한 수집, 대기 중 쓰기, 이미 시작한 호출을 각각 확인한다. 만료만 된 경우에는 권한·상태·잔여 한도가 확인되는 수집과 허용된 기존 결과 대조를 계속할 수 있다. 대기 쓰기도 승인자 현재 권한·유효 승인·대상 버전·상태·서비스의 외부 실행 조건을 모두 확인하면 진행하고, 하나라도 불명이면 그 쓰기만 대기한다. 재인증 뒤에는 현재 조건으로 다시 판정한다.
- 미정 사항·작업 전제 · 서비스 주체의 재개·대사 권한은 COM-04·COM-09에 따라 해당 고객사의 실제 연동에서 확인해야 한다.
- 기능명세 확정 전 확인 범위 · [연동] 세션 만료 후 새 외부 쓰기나 서비스 계정의 원 결과 대사가 허용되는 고객사 분기
- 연관 기능 ID · 소관 후보 · SYS-01, SYS-02, SYS-05, SYS-06

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-01, SYS-02, SYS-05, SYS-06
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SYS-01은 출처 검증과 중복 사건, SYS-02는 재인증 후 현재 범위·승인·상태, SYS-05는 호출 직전 승인과 실행 결과 조회, SYS-06은 허용 도구와 한도를 확인한다.
- 추가·정정할 내용 · 자동 실행의 근거 사건·일정과 실행 주체를 연결한다. 직접 요청한 수집과 승인 후 지연 쓰기의 재개 조건을 나누고 하네스·벤핏 백엔드·ERP의 독립 검증을 설계한다.
- 추가로 정할 내용 · 서비스 계정의 고객사별 실행·결과 조회 권한 및 승인자 현재 권한 확인 계약을 확인한다.
- 기존 기능명세 위치 · SYS-01 · 입력 라우팅과 이벤트 연결 (6행)
  SYS-02 · 인증·권한·재개 (8행)
  SYS-05 · 승인 버전 대조 (14행)
  SYS-06 · 하네스 실행 상한·출력 검증 (16행)

### OD-N03 · 외부 효과 대조 및 중단 작업 복구

**PO 요구사항명세서**

- PO 요구사항 · 장애나 복원 뒤 운영 담당자는 이미 확인된 업무 기록과 외부 실행 결과를 보존하고 유효한 미완료 범위부터 재개할 수 있다.
- 필수 수용 조건 · 복원된 업무 기록과 당시 사용 원문의 참조·버전을 대조해 정상 범위와 미복구 범위를 표시한다(NFR-D11). ERP 및 메일 각각의 실제 결과에 COM-08을 적용해 이미 확인된 성공·명시 실패·미확인을 구별한다. COM-07에 따라 미확인 쓰기를 대기한 상태에서도 정상 업무는 유지되고, 현재 권한·승인·업무 상태·잔여 한도와 외부 미처리가 확인된 범위만 재개되는지 본다. 시스템 실패·업무 부적합·정상 무결과·정보 미확인과 각 담당자의 조치를 구별한다.
- 미정 사항·작업 전제 · NFR-D11의 실제 복원 결과와 OPS-09·OPS-10의 고객사별 외부 결과 증거가 필요하다.
- 기능명세 확정 전 확인 범위 · [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
  [연동] 해당 고객사에서 발송·미발송/결과 불명 또는 회신 원본을 입증하는 분기
- 연관 기능 ID · 소관 후보 · SYS-04, OPS-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-04, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SYS-04는 참조로 결과부터 확인하고 성공을 보존하며 미처리·권한·승인이 확인된 대상만 재개한다. OPS-03은 원문·품목행·접수 참조를 연결한다.
- 추가·정정할 내용 · 백업 복원 후 환경별로 원문과 업무 버전, ERP와 메일의 실제 외부 효과를 각각 대조한다. 실패와 업무상 무결과를 구분하고 미복구분과 조치 주체를 남긴다.
- 추가로 정할 내용 · 환경별 백업·복원·외부 재조회 시험 자료와 RTO/RPO 산정 근거를 확인한다.
- 기존 기능명세 위치 · SYS-04 · 외부 실행 오류 복구 (12행)
  OPS-03 · 업무 기록과 원본 추적 (101행)

### OD-N04 · 모델 장애·수집 한도 및 부분 결과

**PO 요구사항명세서**

- PO 요구사항 · 모델 장애와 자료 탐색 한도가 겹쳐도 운영 담당자는 허용된 범위에서만 업무를 계속하고 확인된 부분 결과와 중단 사유를 볼 수 있다.
- 필수 수용 조건 · NFR-D04의 허용 전환 과정에서 사용 모델·리전과 대체 결과의 사람 확인 여부, 전부 실패했을 때 남은 코드 계산 결과와 중단 지점을 확인한다. 같은 PR에서 자동·직접 요청이 병렬·재시도·재개돼도 COM-10·SUP-05의 누적 예산·시간·업체·업체×항목·탐색 사용량은 이어지고 현재 동시 점유만 작업 종료 때 풀린다. 개별 한도에서는 해당 탐색만, PR 전체 소진 시에는 추가 집행을 중단한다. 확보한 근거·부분 결과와 미확인 사유를 보존하며 자동 한도 확대는 없어야 한다.
- 미정 사항·작업 전제 · 계획한 수치로 중단을 실증하려면 COM-10의 OPEN-34 한도값을 확정해야 한다. 장애 전환은 NFR-D04의 환경별 확인 범위를 따른다.
- 기능명세 확정 전 확인 범위 · [운영] 배정된 실제 숫자에서 허용/중단이 발생하는 인수 기준
  [운영] 특정 고객사에서 허용된 리전·대체 모델로 복구했다는 운영 판정
- 연관 기능 ID · 소관 후보 · SYS-10, SYS-06, SUP-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-10, SYS-06, SUP-03
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SYS-10은 오류별 재시도·허용된 리전 전환·대체 모델 확인과 부분 결과 보존을 제공한다. SYS-06·SUP-03은 호출·비용·탐색 상한과 미확인 사유를 기록한다.
- 추가·정정할 내용 · 같은 PR에서 누적 예산과 현재 점유를 따로 검사하고 중첩·병렬·재시도로 한도가 늘지 않도록 검증한다. 개별 한도와 전체 한도의 중단 범위를 따로 남긴다.
- 추가로 정할 내용 · 고객사별 리전 허용 조건과 대체 모델 검증 결과를 확보하고 OPEN-34 측정으로 상한값을 정한다.
- 기존 기능명세 위치 · SYS-10 · LLM 장애 3단계 전환 (23행)
  SYS-06 · 하네스 실행 상한·출력 검증 (16행)
  SUP-03 · 메타데이터 수집 (56행)

### OD-N05 · 감사·모니터링·고객사 격리

**PO 요구사항명세서**

- PO 요구사항 · 고객사 운영 담당자는 자기 환경에서 업무 승인과 실제 실행을 추적하고 서비스·배치·도구·비용 또는 관측 자체의 장애 범위를 확인할 수 있다.
- 필수 수용 조건 · COM-11의 업무 감사와 NFR-D05의 장애·비용 관측을 각 열람 주체로 확인한다. 기록이 빠지거나 관측 자체가 중단되면 고객사 현지 운영자가 마지막 성공과 영향 범위·확인할 작업을 식별할 수 있다. 토큰·권한 밖 원문이 알림에 노출되지 않고, 장애·비용 조사 중에도 중앙에서 고객사 업무·로그를 볼 수 없는지 확인한다.
- 연관 기능 ID · 소관 후보 · SYS-11, SYS-12, OPS-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-11, SYS-12, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SYS-11은 세션·턴별 LLM·도구·비용·서비스 추적과 경보를, SYS-12는 고객사 정보의 중앙 전송 차단을, OPS-03은 원본·승인·접수 연결을 다룬다.
- 추가·정정할 내용 · 관측 수집 장애와 업무 실패를 구별해 마지막 성공 및 누락을 기록한다. 업무 원문은 보호된 참조로 연결하고 현지 담당자에게만 사건을 알린다.
- 추가로 정할 내용 · 감사·보안·성능 관측 종류별 열람자·보존 주기·누락 감지 절차를 환경별로 정한다.
- 기존 기능명세 위치 · SYS-11 · 세션·턴 추적과 관측 (25행)
  SYS-12 · LLM 전달 항목 제한과 처리 리전 (26행)
  OPS-03 · 업무 기록과 원본 추적 (101행)

### OD-N06 · 구매 이력 보존과 현재 권한에 따른 열람

**PO 요구사항명세서**

- PO 요구사항 · 운영 담당자는 업무 종료·PR 변경·담당 변경 뒤에도 구매 이력의 보존 상태와 현재 사용자가 실제로 열람할 수 있는 범위를 구분해 확인할 수 있다.
- 필수 수용 조건 · 일반 대화·미제출 초안이 만료된 사례에서 파기 예외가 없는 자료는 조회되지 않고, 보존기간이 남은 구매 증빙과 결정 당시의 대화 맥락은 현재 권한 안에서 확인되는지 대조한다(TMP-10-OPEN22-D-06). 운영 로그의 보존 범위는 NFR-D05와 구별한다. 담당자가 바뀐 사례에서 검색·건수·요약·직접 링크로 현재 허용된 부분만 보이는지, 안전하게 분리할 수 없는 자료가 차단되는지 확인한다(TMP-10-OPEN22-D-05). TMP-10-OPEN22-D-07에 따라 열람 뒤 상태·승인·외부 실행이 바뀌지 않고 허용된 진행 업무에만 이어쓰기 경로가 보이는지 검수한다.
- 미정 사항·작업 전제 · 담당 변경·종료 후의 열람과 보존은 TMP-10-OPEN22-D-05·TMP-10-OPEN22-D-06의 사용자 작업 기준에 따라 검수한다. 해당 고객사의 보존·파기 및 백업 예외 확인이 필요하다.
- 기능명세 확정 전 확인 범위 · [운영] 지정 고객사의 유형별 기간·기산점·파기 예외와 백업 복원 시 처리.
  [제품] 보존 원칙의 팀 확인은 TMP-10-OPEN22-D-06을 따르며, 담당자가 바뀐 뒤 과거 기록을 공개할 범위는 별도로 확인한다.
- 연관 기능 ID · 소관 후보 · SYS-02, OPS-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-02, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. 관련 SYS-02는 재로그인 후 현재 범위를 확인하고 권한 밖 기록을 제한한다. OPS-03은 승인 당시 내용·원본·업체별 상태를 조회한다.
- 추가·정정할 내용 · 구매 기록과 운영 로그의 보존을 분리하고, 권한 조건을 목록·건수·요약·첨부·원문에 동일하게 적용한다. 종료 이력 조회와 진행 중 이어쓰기를 별도 검수한다.
  일반 대화·미제출 초안의 만료 후 적법한 예외가 없는 자료는 일반 조회에 남지 않고, 보존 대상 결정의 증빙은 현재 권한 안에서 재현되는지 검수한다.
- 추가로 정할 내용 · 법령/고객사별 허용 예외와 백업에 반영되는 보존·파기 절차를 확인한다.
  증빙 보존기간도 만료된 경우, 예외가 적용된 경우, 백업 복원 및 담당 변경 사례는 고객사별 조건으로 대조한다.
- 기존 기능명세 위치 · SYS-02 · 인증·권한·재개 (8행)
  OPS-03 · 업무 기록과 원본 추적 (101행)

### 검토-01 · 신원 및 ERP 권한

**PO 요구사항명세서**

- PO 요구사항 · 고객사에 로그인한 사용자가 벤핏과 ERP 양쪽에서 허용받은 대상만 조회·실행할 수 있는지 검수한다.
- 필수 수용 조건 · 고객사 IdP와 직접 OIDC SSO를 거쳐 신원을 확인한다. 사용자 기반 ERP 연동은 허용된 ERP용 토큰과 ERP 자체 인가를 거친다. COM-03·NFR-D09에 따라 벤핏 로그인만 성공하고 ERP가 특정 사업장을 거절한 경우와 ERP만 허용한 경우를 각각 확인한다. 어느 경우에도 권한 밖 사업장의 자료·존재·건수나 실행 결과가 제공되지 않아야 한다. 사번·모델의 신원 주장만 있는 요청과 양쪽 현재 권한이 확인된 요청의 결과를 구별한다.
- 설명용 예시 · 벤핏 로그인이 성공했어도 ERP가 사업장 조회를 거절하면 해당 사업장의 존재·건수를 표시하지 않는다.
- 미정 사항·작업 전제 · 가상 고객사의 Keycloak 선택과 별개로, 해당 고객사에서 IdP 연동과 ERP 인가·거절 결과를 실증해야 한다(COM-03).
- 기능명세 확정 전 확인 범위 · [연동] 해당 고객사에서 신원과 양쪽의 허용·거절 결과가 일치하는지 검수
- 연관 기능 ID · 소관 후보 · SYS-02, OPS-01

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-02, OPS-01
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SYS-02는 Cognito 토큰의 사번을 통해 고객사를 정하고 기존 업무 권한을 확인한다. OPS-01은 권한 거절·상세 확인 불가 응답을 구별한다.
- 추가·정정할 내용 · 가상 환경의 Keycloak 직접 OIDC와 사용자 기반 Token Exchange, ERP용 토큰 발급·인가를 연결하고 벤핏/ERP 각각의 거절·확인 불가 시 정보 비노출을 검수한다.
- 추가로 정할 내용 · 고객사 IdP·벤핏·ERP의 실제 인증·현재 권한 계약을 확인한다.
- 기존 기능명세 위치 · SYS-02 · 인증·권한·재개 (8행)
  OPS-01 · ERP 어댑터 등록·계약 변환 (97행)

### 검토-02 · 품목·수량 확인

**PO 요구사항명세서**

- PO 요구사항 · 요청자의 원수량과 의도가 보존된 채 고객사 ERP의 정확한 품목·단위·수량으로 등록 가능한지 검수한다.
- 필수 수용 조건 · PR-02·OPS-05의 두 품목 후보, 단순 검색 무결과, 확인된 미등록, 조회 거절·장애를 각각 입력해 안내와 대기 사유가 구별되는지 확인한다. 포장 수나 정밀도가 불명인 행에는 PR-03·DB-02에 따라 요청 원수량·단위가 보존되고 그 값을 쓰는 등록이 보류된다. 확인된 행은 근거와 함께 ERP 품목코드·단위·수량으로 대조할 수 있고 공통 표준 개념으로 바뀌지 않는다.
- 기능명세 확정 전 확인 범위 · [연동] 해당 ERP의 실품목에 대해 어떤 환산 수량을 등록할 수 있는지
- 연관 기능 ID · 소관 후보 · INT-02, INT-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · INT-02, INT-03
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. INT-02는 검색 후보의 코드·표준명·규격·주문 단위와 가능한 포장 정보, INT-03은 원수량과 ERP 단위·환산 근거, 반올림 금지를 다룬다.
- 추가·정정할 내용 · 조회 거절과 품목 미등록을 별도 결과로 매핑한다. 포장 미제공, 낱개 확인과 ERP 허용 정밀도를 같은 사례로 대조한다.
- 추가로 정할 내용 · ERP별 허용 단위와 정밀도를 확인한다.
- 기존 기능명세 위치 · INT-02 · ERP 표준 품목 조회 (38행)
  INT-03 · 수량 환산·긴급 조건 확인 (40행)

### 검토-03 · PR 등록·불명 결과

**PO 요구사항명세서**

- PO 요구사항 · 요청자가 최종 확인한 제출 한 건이 정확한 ERP PR과 품목행에 연결되는지, 취소·거절·응답 유실 시 상태가 올바른지 검수한다.
- 필수 수용 조건 · PR-06·PR-07·PR-08에 따라 처리 중 취소한 제출의 미등록, 기존 PR과 품목행이 확인된 등록, 명시 거절, 응답 유실을 비교한다. 각각 접수 종료, 실제 번호와 변경·삭제 안내, 거절 사유·초안 보존, 또는 확인 대기가 남아야 한다. OPS-06으로 원 제출을 특정할 수 없는 유사 PR만 있으면 자동 연결·재등록·완료 안내는 0건이다. 같은 제출의 반복과 의도한 별개 제출은 COM-06 기준으로 구별한다.
- 미정 사항·작업 전제 · 원 제출의 고유 참조·등록 결과 조회 가능성은 PR-08·OPS-06의 고객사별 연동 확인 대상이다.
- 기능명세 확정 전 확인 범위 · [연동] 응답 유실·처리 중 취소 후 해당 PR 실등록/미등록 또는 안전한 재등록 허용 판정
- 연관 기능 ID · 소관 후보 · INT-04, INT-05

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · INT-04, INT-05
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. INT-04는 등록 중 취소 때 기존 결과를 확인하고 INT-05는 같은 제출 재사용·확정 참조 조회·거절 사유를 기록한다.
- 추가·정정할 내용 · 도담·VDF의 호출자 키로 요청과 PR 품목행을 특정하는 경우와 안전한 참조가 없는 경우를 구분하고, 취소 요청 상태별 안내 및 완료 사건 발행 여부를 검수한다.
- 추가로 정할 내용 · ERP별 참조와 결과 조회 실증은 OPS-06에서 확인한다.
- 기존 기능명세 위치 · INT-04 · 등록 전 초안 수정·취소 (42행)
  INT-05 · ERP 등록과 결과 확정 (44행)

### 검토-04 · 등록 사건·후속 전달

**PO 요구사항명세서**

- PO 요구사항 · ERP에 등록된 PR이 담당 구매자에게 전달되고 해당 품목행의 거래·계약 확인을 거쳐 필요한 경우에만 추천으로 이어지는지 검수한다.
- 필수 수용 조건 · PR-10의 등록이 확인되어 담당자 화면·메일 알림까지 성공한 뒤 같은 사건의 계약 조회만 실패하는 사례를 검수한다. BRF-01·COM-02·COM-06에 따라 기존 PR과 성공한 알림이 유지되고 재처리해도 알림이 중복되지 않는다. SUP-12에 따라 해당 품목행의 계약 확인만 재개되고 그 전에 추천을 시작하지 않는다.
- 연관 기능 ID · 소관 후보 · INT-05, SYS-01, BRF-01, SUP-01

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · INT-05, SYS-01, BRF-01, SUP-01
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. INT-05는 등록 성공·사건 발행 대기를 함께 기록하고 SYS-01은 중복 사건을 재사용한다. BRF-01은 화면·메일 알림, SUP-01은 등록 사건으로 즉시 추천을 시작한다고 쓴다.
- 추가·정정할 내용 · 사건 전달의 구현과 관계없이 알림과 거래·계약 확인의 소비 결과를 따로 남기고 SUP-01의 추천 진입을 RFQ 필요 품목행으로 한정한다.
- 기존 기능명세 위치 · INT-05 · ERP 등록과 결과 확정 (44행)
  SYS-01 · 입력 라우팅과 이벤트 연결 (6행)
  BRF-01 · 새 PR 알림과 업무 목록 (48행)
  SUP-01 · 후보 업체 추출 (52행)

### 검토-07 · 업무 상태·본인 PR 조회

**PO 요구사항명세서**

- PO 요구사항 · 요청자와 구매 담당자가 자신의 현재 업무 범위에 맞는 PR 상태만 볼 수 있는지 검수한다.
- 필수 수용 조건 · 동일 PR을 요청자와 담당자로 조회해 PR-11·BRF-03·OPS-07에 따른 각자의 상태·시각과 업체별 정보 노출을 대조한다. 모호한 요청에는 허용 후보만, 타 고객사 번호에는 존재·건수·발췌·첨부가 보이지 않는다. 일부 조회 장애 시 BRF-05에 따른 안전한 정상 결과와 기준 시점·최신화 실패를 정상 무결과와 구별한다.
- 연관 기능 ID · 소관 후보 · INT-06, BRF-01, BRF-02

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · INT-06, BRF-01, BRF-02
- 기존 기능명세 위치 · INT-06 · 내 구매요청 상태 (46행)
  BRF-01 · 새 PR 알림과 업무 목록 (48행)
  BRF-02 · PR 상세와 업무 진입 (50행)

### 검토-14 · 서비스 계정·대기 중 쓰기

**PO 요구사항명세서**

- PO 요구사항 · 사용자 세션 만료 전후의 대기 쓰기·이미 시작된 호출·수집 업무가 각 주체의 현재 권한에서만 진행되는지 검수한다.
- 필수 수용 조건 · COM-04·COM-09에 따라 세션 만료 뒤 승인자 권한을 확인할 수 없는 대기 쓰기, 이미 시작한 호출, 직접 접수한 수집을 구분한다. 첫 건은 보류되고 이전 승인·초안은 보존된다. 두 번째는 허용된 서비스 주체만 원 결과를 대조하며, 열람권을 잃은 사용자에 대한 결과 제공·대사로 인한 신규 쓰기는 0건이다(COM-08). 직접 수집은 요청자 권한·상태·잔여 한도가 확인될 때만 이어지며 권한 철회 후 다음 외부 수집은 0건이다. 재인증 후 현재 권한·대상·상태를 다시 검수한다.
- 미정 사항·작업 전제 · 승인자의 현재 권한과 서비스 주체의 결과 조회·실행 가능 범위는 고객사별 외부 계약에서 확인한다.
- 기능명세 확정 전 확인 범위 · [연동] 세션 만료 후 새 외부 쓰기나 서비스 계정의 원 결과 대사가 허용되는 고객사 분기
- 연관 기능 ID · 소관 후보 · SYS-02, SYS-05, SYS-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-02, SYS-05, SYS-04
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SYS-02는 세션 만료 후 초안 보존·재인증 확인, SYS-05는 미실행 승인과 기시작 호출 구분, SYS-04는 결과 대조 및 재시도 조건을 다룬다.
- 추가·정정할 내용 · 사용자 만료·권한 철회 시 대기/기시작 호출 및 직접 요청 수집을 별도 사례로 검수하고 서비스의 대사 권한과 사용자 결과 열람을 각각 확인한다.
- 추가로 정할 내용 · 고객사 서비스 계정의 허용 업무·결과 조회 범위와 승인자 현재 권한 조회 계약을 확인한다.
- 기존 기능명세 위치 · SYS-02 · 인증·권한·재개 (8행)
  SYS-05 · 승인 버전 대조 (14행)
  SYS-04 · 외부 실행 오류 복구 (12행)

### 검토-16 · 고객사 데이터·감사

**PO 요구사항명세서**

- PO 요구사항 · 업무와 장애를 추적하면서 고객사 구매 자료·대화·로그가 타 고객사 또는 중앙 운영자에게 노출되지 않는지 검수한다.
- 필수 수용 조건 · 고객사 환경에서 승인된 작업과 같은 작업의 장애·비용 기록을 COM-11·NFR-D05 기준으로 조회해 허용된 감사 담당자와 운영자가 각자 볼 수 있는 범위를 확인한다. 원문은 보호된 참조로 남고 토큰은 노출되지 않는다. 배포나 장애 조사 중에 고객사 업무·대화·로그·자체 관측이 중앙이나 다른 고객사로 전달되지 않는지 NFR-D06과 대조한다.
- 연관 기능 ID · 소관 후보 · SYS-11, SYS-12, OPS-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-11, SYS-12, OPS-03
- 기존 기능명세 위치 · SYS-11 · 세션·턴 추적과 관측 (25행)
  SYS-12 · LLM 전달 항목 제한과 처리 리전 (26행)
  OPS-03 · 업무 기록과 원본 추적 (101행)

### 검토-18 · 이력의 외부 접근 경계

**PO 요구사항명세서**

- PO 요구사항 · 사용자가 과거 세션·구매 이력을 읽을 때 현재 권한이 있는 원본만 볼 수 있고, 열람 자체로 이전 승인이 적용되거나 구매가 재개되지 않는지 검수한다.
- 필수 수용 조건 · 담당자가 변경된 세션과 삭제 PR 이력에서 검색·직접 링크·첨부 열기·이어쓰기를 각각 시도한다. TMP-10-OPEN22-D-03의 외부 연동 범위와 TMP-10-OPEN22-D-05·TMP-10-OPEN22-D-08의 현재 권한·부분 제공 기준을 함께 적용해 허용된 ERP·메일·첨부 원본만 보이고 안전하게 분리하지 못한 원본·건수·발췌는 드러나지 않는다. TMP-10-OPEN22-D-07에 따라 열람만으로 과거 승인 적용·업무 재개·새 외부 쓰기가 0건인지, 진행 중 업무를 명시적으로 이어쓰는 경우와 대조한다.
- 미정 사항·작업 전제 · 특수 이력의 열람·보존·이어쓰기 및 AI 활용 범위는 OPEN-22의 세션 주관 행에 기록한 사용자 작업 기준을 따른다. 실제 ERP·메일 원본 열람은 고객사별 현재 권한과 제공 범위의 확인이 필요하다.
- 기능명세 확정 전 확인 범위 · [연동] 해당 고객사의 특수 이력·ERP/메일/첨부 원본을 실제 허용하는 판단
- 연관 기능 ID · 소관 후보 · SYS-02, OPS-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-02, OPS-03
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SYS-02는 재개 시 현재 권한·승인을 확인하고 OPS-03은 업무 기록과 원본을 연결한다. 이 본문만으로 과거 검색·권한별 원본 열람을 모두 확인할 수 없다.
- 추가·정정할 내용 · 과거 원본 접근 권한을 현 시점에 확인하고, 이력 검색·직접 링크에서 간접 노출을 막는다. 별도로 이어쓰기 요청이 있어야 유효한 진행 상태를 재개하도록 대조한다.
- 추가로 정할 내용 · 고객사별 삭제 PR의 권한 조회 원천, 권한 장애 및 혼합 이력 분리의 실제 지원 범위를 확인한다.
- 기존 기능명세 위치 · SYS-02 · 인증·권한·재개 (8행)
  OPS-03 · 업무 기록과 원본 추적 (101행)

### 검토-20 · 대상 특정·멱등·부분 복구

**PO 요구사항명세서**

- PO 요구사항 · 대상이 모호하거나 같은 요청이 반복·중단될 때 확인된 범위만 실행되고 중복 외부 효과가 없는지 검수한다.
- 필수 수용 조건 · 같은 승인 묶음을 두 번 제출한 경우와 품목·수량만 같은 별개 요청을 비교해 COM-06의 처리 건수와 기존 상태 반환을 확인한다. 수정 견적의 서로 다른 버전은 RFQ-08에 따라 남는다. 대상 모호 또는 선행 저장 실패에는 해당 후속 호출 0건이어야 한다(COM-05). 부분 실패와 외부 결과 유실을 구분해 COM-07·COM-08에 따른 성공분 보존, 미확인분 대기와 안전한 재개 범위를 대조한다.
- 연관 기능 ID · 소관 후보 · SYS-03, SYS-04, INT-05

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SYS-03, SYS-04, INT-05
- 기존 기능명세 위치 · SYS-03 · 실행 멱등성과 감사 (10행)
  SYS-04 · 외부 실행 오류 복구 (12행)
  INT-05 · ERP 등록과 결과 확정 (44행)
