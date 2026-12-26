# C 담당 작성지시서 · 견적 비교·협상·ERP 반영

**제출할 결과물**은 본인 담당 기능의 명세 초안 한 부다. 기존 기능 ID 18개를 기준으로 아래 PO 47행의 수용 조건을 추적한다. 구매 담당자는 어떤 견적·계약으로 업체를 선정했는지, 무엇을 승인했고 ERP가 어디까지 수신했는지 구분할 수 있다.

**이미 초안을 작성한 경우** · 이전 지시서로 완성한 초안은 그대로 제출한다. 작성 중이면 같은 파일에서 남은 담당 기능만 마무리한다. 이전 배포본이나 초안 끝에 적힌 팀원 간 검토 배정은 이번 절차에서 제외한다.

**시작점** · 기존 초안은 아래 사례를 설명하는 절과 검수 사례부터 찾는다. 빈 분기만 보완한다. 처음 쓰는 경우에는 다음 순서로 작성한다. QTE-01로 시작한다. B에서 사용 가능하다고 확인한 업체의 첨부 한 건을 따라간다. 추출한 값의 원문 위치와 검증 상태, 최초 유효 견적의 버전을 연결하고, 같은 업체가 정정본을 보냈을 때 두 버전을 구분해 조회하는 사례로 검수한다.

[공유 PO 요구사항명세서](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401) · [기능명세 이관표](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431) · [기존 기능명세 v0.4](../../../sources/벤핏_기능_명세서_v0.4_공유용.xlsx)

## 담당 기능과 작성 범위

한 기능에는 본문 한 곳을 둔다. 화면·데이터·운영 조건은 그 동작을 소유한 기능에 연결한다. 아래 기능명은 구판의 위치를 찾기 위한 표기이며, 현재 동작은 PO 본문·수용 조건과 이관표의 추가·정정 열을 따른다.

| 단독 작성할 기능 ID | v0.4 기능명 | 기능명세 행 | 관련 PO 행 수(참조 포함) |
|---|---|---:|---:|
| SYS-04 | 외부 실행 오류 복구 | 12 | 7 |
| SYS-05 | 승인 버전 대조 | 14 | 7 |
| SYS-06 | 하네스 실행 상한·출력 검증 | 16 | 6 |
| SYS-09 | 모델 등급 배정과 비용 절감 | 21 | 2 |
| QTE-01 | 견적 원본 추출과 버전 확정 | 76 | 7 |
| QTE-02 | 동일 조건 견적 비교 | 78 | 4 |
| QTE-03 | 재문의·협상 초안 작성 | 81 | 3 |
| QTE-04 | 법률 검토(하도급법) | 83 | 4 |
| QTE-05 | 협상 발송과 수정 견적 반영 | 85 | 5 |
| HOF-01 | 최종 추천·견적 묶음 생성 | 87 | 7 |
| HOF-02 | 최신 견적 묶음 승인 | 89 | 8 |
| HOF-03 | ERP별 견적 전송 | 91 | 7 |
| HOF-04 | 업체별 접수 대조와 완료 | 93 | 14 |
| HOF-05 | 인계 이후 수정 견적 접수 | 95 | 5 |
| OPS-01 | ERP 어댑터 등록·계약 변환 | 97 | 10 |
| OPS-04 | 시연·인수 검증 실행 | 103 | 3 |
| OPS-05 | 평가 세트 측정과 모델 비용 비교 | 105 | 3 |
| OPS-06 | 배포 전 비용 계산(InfraFit) | 107 | 2 |

## 다른 담당자의 산출물을 기다리지 않고 시작하는 방법

아래 입력·출력은 기능 초안 작성에 사용하는 업무 조건이다. 예시값으로 정상·보류·실패 사례를 작성한다. 상대의 API 필드명·상태 코드가 정해져야 하는 부분은 논리적 의미와 확인할 항목을 적어 두고 통합 시 대조한다.

| 접점 | 접점 설명 주작성자 | 작성에 사용할 입력·출력·보류 조건 | PO 근거 |
|---|:---:|---|---|
| 계약 진행·부분 충족 | B | 전량 충족 계약을 선택하면 B가 품목행·선택한 계약·근거를 넘긴다. C는 견적 없이 선정 자료를 구성하고 ERP 쓰기는 별도 승인 뒤 진행한다. 일부 수량만 충족한 행은 대기한다. | SUP-12, ERP-03, ERP-10 |
| 회신과 견적 추출 | B | B가 고객사·RFQ·업체·품목행의 귀속, 회신 원본 참조, 첨부 사용 가능 여부를 구분해 전달한다. C는 허용된 자료만 추출·검증한다. 차단된 한 업체 때문에 다른 업체 견적 처리를 멈추지 않는다. | RFQ-06, RFQ-07, QTE-01, QTE-02 |
| 재문의·협상 메일 | C | C가 업체·품목행·초안 버전·발송 승인 대상을 정한다. B는 이를 입력으로 공통 메일 발송과 발송 결과 확인을 기술한다. 회신이 오면 B가 연결하고 C가 수정 견적의 버전을 판정한다. | QTE-06, QTE-09, QTE-10, OPS-09 |
| 등록 후 변경·삭제 | A | A가 변경된 PR과 영향 행·버전을 특정한다. B는 해당 행의 미발송 초안과 발송 이력을 구분한다. C는 변경 전 승인본에 따른 신규 쓰기를 보류하고 이미 시작한 호출은 결과를 확인한다. | PR-12, RFQ-02, RFQ-12, COM-09 |
| 권한, 승인과 외부 처리 결과 | C | 인증 주체·현재 권한의 기준은 A의 SYS-02를 참조한다. 실행 전 승인 내용·버전 대조와 응답 유실 시 조회·재시도 판단은 C가 SYS-05·SYS-04에 작성한다. A의 PR 등록과 B의 메일은 각 외부 요청을 식별하는 값과 사용자에게 보이는 상태를 작성한다. | COM-03, COM-08, COM-09, PR-08, RFQ-05, ERP-06 |
| ERP 조회와 등록 | C | C가 OPS-01에 고객사별 ERP 연결·결과 계약을 작성한다. A는 품목 조회·PR 등록에 필요한 입력·업무 결과를, B는 거래·계약 조회에 필요한 입력·업무 결과를 각 담당 기능에 작성한다. 실제 제공 여부가 불명인 응답은 검증 전제로 남긴다. | OPS-01, OPS-05, OPS-06, OPS-08, OPS-10 |
| 기록 보존과 조회 | A | A가 구매 결정에 필요한 업무 기록·대화 맥락, 일반 대화·초안, 운영 로그의 보존 기준을 작성한다. B는 회신 원본·귀속, C는 견적 버전·승인·ERP 결과를 업무 기록과 연결하는 조건을 각자의 기능에 쓴다. | COM-11, DB-07, DB-08, DB-09, TMP-10-OPEN22-D-06 |
| 탐색 한도와 최종 추천 | C | C가 공통 실행 한도의 적용과 외부 실행 중단, 최종 견적 순위 기준을 각각 담당한다. B는 품목행별 RFQ 전 추천과 수집 상태를 담당한다. RFQ 전 추천 상한을 최종 선정 후보 전체에 적용하지 않는다. | COM-10, SUP-05, SUP-07, ERP-01, OPS-13 |

## 제출본에 쓸 항목

기능별로 목적과 상위 PO ID, 시작 주체·사건, 선행 조건과 입력, 처리와 검증, 출력·상태, 권한·승인, 실패·재개, 관련 인터페이스, 확인 사례를 기록한다. 공통 규칙은 담당 기능 ID를 인용하고 이 기능에 적용할 값과 결과를 적는다.

**결정 대기 사항** · OPEN-28의 비교 금액 기본값·전환, OPEN-31의 최종 순위 산식·동률 처리, OPEN-34의 수치 한도는 각각 구별해 기록한다. QTE-06의 재문의 초안 생성 시점, 고객사 ERP별 실제 수신·조회 가능 범위도 별도 확인 대상이다. 미정인 분기는 두 선택이 실제 결과를 어떻게 바꾸는지 표시하고, 그 앞뒤의 확정 동작은 작성한다.

**완료 확인**

- 아래 주담당 행마다 그 수용 조건을 다룬 본인 기능과 검수 사례를 찾을 수 있다. 운영 설계 및 PO의 검토 항목은 관련 기능의 검수 사례로 연결한다.
- 소관 후보 행을 검토해 기존 기능 확장 위치를 적는다. 기존 기능에 맞지 않으면 필요한 추가 기능과 근거를 제안으로 표시한다.
- 다음 사례를 본인의 명세만으로 설명할 수 있다.

1. 견적 값이 유효하고 최초 견적 반영만 승인했다 → 해당 견적의 반영은 가능하고 선정 결과 쓰기는 시작하지 않는다.
2. 전량 충족 계약을 선택했고 경쟁 견적은 없다 → 계약 근거로 선정 결과를 작성한다. ERP 반영에는 별도 선정 승인이 필요하다.
3. 두 업체분을 승인했지만 ERP는 한 업체만 수신 확인했다 → 성공분은 보존한다. 다른 업체분의 결과를 조회하고 처리 불명인 동안 재전송을 보류한다.

## 담당자가 다음 단계로 넘길 설계 근거

**논리 ERD** · B가 확인한 회신 원본부터 품목행·업체별 견적 버전, 비교 근거, 승인 묶음과 대상별 ERP 수신 기록까지 연결한다. 견적 없이 적용 계약으로 구성되는 선정과 별도 선정 쓰기 승인도 표현한다.

**API·비기능** · 허용 원본 추출, 유효 견적 확정, 승인 요청, 외부 쓰기, 결과 재조회를 나눈다. 최초·최종 견적과 선정 쓰기의 대상·버전·키를 구분하고 일부 수신·미확인 결과를 적용할 행, 모델·실행 한도를 검수할 지점을 적는다.

**WBS 인계** · B의 귀속·첨부 확인, A의 현재 권한·행 버전 확인, ERP별 수신 증거 확보에 의존하는 작업을 표시한다. 계약 1건과 경쟁 1건으로 옛 승인 차단·부분 수신 보존·실패분 재개를 확인할 산출물을 적는다.

[DB v4.4 목표 명세](../../../sources/벤핏_DB_통합_명세_v4.4.md) · [공통 작성 지시문](../../../prompts/기능명세_작성.md)

**예외 처리 검수** · 두 업체의 승인 묶음 중 한 업체만 ERP 실제 수신이 확인된 경우를 다룬다. 확인된 업체·버전과 미확인 업체의 조회 참조, 화면 상태, 대사 주체를 명시한다. 중복 전송 없이 묶음 완료에 이르는 검수 사례를 연결한다. 기존 초안에서 이 조건을 다룬 경우 해당 절과 검수 사례를 인용한다.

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
| [COM-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B9) | 일부 업무 실패와 재개 | SYS-04 | SUP-05(B) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D9:G9) |
| [COM-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B10) | 외부 처리 결과 확인 | SYS-04, HOF-04 | RFQ-03(B) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D10:G10) |
| [COM-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B11) | 승인 내용과 실제 실행의 일치 | SYS-05, HOF-02 | RFQ-02(B) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D11:G11) |
| [COM-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B12) | 에이전트의 권한·근거·사용량 제한 | SYS-06, SYS-09, OPS-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D12:G12) |
| [QTE-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B61) | 견적 정보 추출 및 검증 | QTE-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D61:G61) |
| [QTE-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B62) | 불완전한 견적의 확인과 보완 | QTE-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D62:G62) |
| [QTE-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B63) | 최신 견적 확인 | QTE-01 | DAT-03(B) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D63:G63) |
| [QTE-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B64) | 같은 수량·기준으로 견적 비교 | QTE-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D64:G64) |
| [QTE-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B65) | 견적의 일부만 비교할 수 있는 경우 | QTE-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D65:G65) |
| [QTE-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B66) | 견적 조건 재문의 초안 | QTE-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D66:G66) |
| [QTE-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B67) | 협상 목표 승인과 초안 작성 | QTE-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D67:G67) |
| [QTE-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B68) | 협상 조건의 법률 근거 검토 | QTE-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D68:G68) |
| [QTE-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B69) | 재문의·협상 메일 승인 및 발송 | QTE-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D69:G69) |
| [QTE-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B70) | 수정 견적 반영과 협상 종료 | QTE-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D70:G70) |
| [ERP-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B71) | 최종 업체 추천 | HOF-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D71:G71) |
| [ERP-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B72) | 미회신·미확인 상태 확인 | HOF-01 | RFQ-06(B) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D72:G72) |
| [ERP-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B73) | ERP 반영 승인 및 승인 기록 | HOF-02, HOF-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D73:G73) |
| [ERP-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B74) | 승인 변경·철회·중복 처리 | HOF-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D74:G74) |
| [ERP-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B75) | ERP 수신 완료 확인 | HOF-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D75:G75) |
| [ERP-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B76) | 일부 수신 및 응답 유실 처리 | HOF-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D76:G76) |
| [ERP-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B77) | ERP 명시적 거절 처리 | HOF-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D77:G77) |
| [ERP-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B78) | 인계 완료 후 늦은 수정 견적 처리 | HOF-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D78:G78) |
| [ERP-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B79) | 최초 및 최종 견적 ERP 저장 | HOF-02, HOF-03, HOF-04 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D79:G79) |
| [ERP-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B80) | 최종 업체 선정 및 결과 저장 | HOF-01, HOF-02, HOF-04 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D80:G80) |
| [ERP-11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B81) | 업체 선정 결과 보고 자료 생성 | HOF-01 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D81:G81) |
| [TMP-11D-UI-D-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B95) | 비교·협상 근거와 예외 표시 | QTE-01, QTE-02, QTE-03, QTE-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D95:G95) |
| [TMP-11D-UI-D-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B96) | 최종 선정·ERP 반영 승인과 업체별 접수 결과 | HOF-01, HOF-02, HOF-03, HOF-04, HOF-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D96:G96) |
| [DB-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B106) | 견적 버전과 비교 결과 연결 | QTE-01, QTE-05, HOF-05 | OPS-03(A) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D106:G106) |
| [DB-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B107) | 승인 당시 내용 보존 | SYS-05, HOF-02 | OPS-03(A) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D107:G107) |
| [DB-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B108) | 외부 실행 결과 연결 | HOF-04 | SYS-03(A), RFQ-03(B), OPS-03(A) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D108:G108) |
| [NFR-D02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B110) | AI 비용 최적화 | SYS-09 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D110:G110) |
| [NFR-D03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B111) | 비용·자원 분석 | OPS-06 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D111:G111) |
| [OPS-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B120) | 운영 ERP·메일 연동 계약 | OPS-01 | OPS-02(B) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D120:G120) |
| [OPS-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B122) | 운영 검증 | OPS-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D122:G122) |
| [OPS-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B123) | 로컬 시연 | OPS-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D123:G123) |
| [OPS-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B129) | ERP 견적 인계 계약 | HOF-03, HOF-04, OPS-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D129:G129) |
| [OPS-11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B130) | 견적 계산과 근거 추적 계약 | QTE-01, QTE-02, QTE-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D130:G130) |
| [OPS-13](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B132) | 정량 평가와 모델 비용 비교 | OPS-05, OPS-06 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D132:G132) |
| [OD-N03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B135) | 외부 효과 대조 및 중단 작업 복구 | SYS-04 | OPS-03(A) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D135:G135) |
| [OD-N04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B136) | 모델 장애·수집 한도 및 부분 결과 | SYS-06 | SYS-10(A), SUP-03(B) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D136:G136) |
| [검토-11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B149) | 최초·최종 견적 반영 | HOF-02, HOF-03, HOF-04 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D149:G149) |
| [검토-12](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B150) | 선정 기록과 보고 | HOF-01, HOF-04 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D150:G150) |
| [검토-13](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B151) | 외부 결과 대조·정정 | HOF-04, HOF-05 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D151:G151) |
| [검토-14](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B152) | 서비스 계정·대기 중 쓰기 | SYS-05, SYS-04 | SYS-02(A) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D152:G152) |
| [검토-19](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B157) | ERP별 기능·결과 경계 | OPS-01, HOF-03, HOF-04 | OPS-02(B) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D157:G157) |
| [검토-20](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B158) | 대상 특정·멱등·부분 복구 | SYS-04 | SYS-03(A), INT-05(A) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D158:G158) |
| [검토-22](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B160) | 원본 보존과 시연·인수 기대 | OPS-04, HOF-04 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D160:G160) |

## 타 담당 요구사항에서 받아 쓰는 조건

아래 행의 원 규칙은 주담당자가 관리한다. 링크에서 수용 조건을 읽고 오른쪽에 적힌 본인 기능의 입력 또는 결과에 반영한다.

| 참조 PO ID | 요구사항명 | 원 규칙 담당 | 본인 기능 |
|---|---|:---:|---|
| [COM-11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B13) | 업무 이력과 고객사 데이터 보호 | A | SYS-06, OPS-05 |
| [SUP-12](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B47) | 기존 거래 및 계약 확인과 구매 절차 분기 | B | HOF-03 |
| [RFQ-11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B59) | 회신 마감 및 기한 후 회신 처리 | B | HOF-05 |
| [TMP-10-OPEN22-D-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B84) | 과거 세션 상세 및 관련 업무 기록 조회 | A | OPS-01 |
| [TMP-10-OPEN22-D-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B88) | 세션 조회와 업무 실행 분리 및 이어쓰기 | A | SYS-05 |
| [TMP-10-OPEN22-D-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B89) | 세션 조회 실패 및 재조회 처리 | A | SYS-04 |
| [TMP-11D-UI-D-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B94) | 업체별 메일 검토와 승인 | B | QTE-05 |
| [TMP-11D-UI-D-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B97) | 권한·부분 실패 및 외부 실행의 공통 화면 조건 | A | SYS-05 |
| [NFR-D08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B116) | 데이터·법률 근거 이용조건 | B | QTE-04 |
| [NFR-D09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B117) | 시스템 자원 접근 통제 | A | SYS-06, OPS-01 |
| [NFR-D11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B119) | 복원 후 업무 이력과 재개 | A | SYS-04 |
| [OPS-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B124) | ERP 품목 조회 계약 | A | OPS-01 |
| [OPS-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B125) | ERP PR 등록·조회 계약 | A | OPS-01 |
| [OPS-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B126) | 업무 상태 조회 계약 | A | OPS-01 |
| [OPS-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B127) | ERP 거래 실적 조회 계약 | B | OPS-01 |
| [OD-N02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B134) | 자동 업무 기동과 재개 권한 | A | SYS-05, SYS-06 |
| [검토-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B139) | 신원 및 ERP 권한 | A | OPS-01 |
| [검토-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B143) | 계약 분기·거래 실적 | B | HOF-01 |
| [검토-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B144) | 등록 후 변경·삭제 | B | SYS-05 |
| [검토-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B146) | 승인된 메일 발송 | B | QTE-05 |
| [검토-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B147) | 메일 원본·귀속·중복 | B | QTE-01 |
| [검토-17](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B155) | 공개 정보·근거 및 탐색 한도 | B | SYS-06 |

## 담당 범위 원문 사본

2026-12-15 조회한 공유 두 탭의 같은 ID를 짝지었다. 주담당과 타 담당 참조 행을 모두 수록했다. 셀 메모의 결정 원문과 이후 변경은 해당 공유 시트에서 확인한다.

### COM-07 · 일부 업무 실패와 재개

**PO 요구사항명세서**

- PO 요구사항 · 작업 일부가 실패하면 완료된 결과는 계속 이용할 수 있게 하고, 실패한 대상·단계와 원인을 기록한다. 현재 권한과 재시도 조건을 충족하면 실패한 부분만 다시 수행한다.
- 필수 수용 조건 · 성공한 업체나 확인된 조회 결과를 다시 실행하지 않는다. 실패한 값이 필요한 후속 작업은 기다린다. 외부 처리 여부가 불분명한 건은 COM-08에 따라 결과부터 확인한다.
- 연관 기능 ID · SYS-04, SUP-05

**기능명세 이관**

- 연관 기능 ID · SYS-04, SUP-05
- 기존 기능명세 v0.4에 있는 내용 · SYS-04는 성공분 보존과 실패 조회 재개를, 기능 SUP-05는 업체 정보 갱신 실패를 다룬다.
- 추가·정정할 내용 · 중간 결과 복구와 진단 로그를 구분하고 영향을 받은 대상·단계에 연결한다.
- 추가로 정할 내용 · 보존 위치, 재시도 횟수·간격을 업무별로 정한다.
- 기존 기능명세 위치 · SYS-04 · 외부 실행 오류 복구 (12행)
  SUP-05 · 업체별 갱신 선점과 관측 공개 (60행)
- 기존 추적표 행 · 11

### COM-08 · 외부 처리 결과 확인

**PO 요구사항명세서**

- PO 요구사항 · ERP에 등록·반영하거나 고객사 메일을 발송한 뒤 응답을 받지 못하면, 원래 요청이 외부에서 처리됐는지 먼저 확인한다. 결과가 불명확한 동안에는 같은 작업을 다시 보내지 않는다.
- 필수 수용 조건 · 원 요청과 대상·버전이 일치하는 결과만 인정한다. 벤핏의 요청 식별자 또는 외부 서비스가 발급한 접수번호·발송 식별자로 이를 대조한다. 확인된 결과를 보존한다. 미처리임이 확인되고 현재 권한·승인·재실행 조건이 유효한 범위만 재시도한다. 처리 여부를 확인할 수 없는 대상만 확인 대기로 둔다.
- 기능명세 확정 전 확인 범위 · [연동] 공급자별 조회 가능한 식별자·증빙 범위와 안전한 재시도 정상 사례. 근거 부족 시 대기는 확정 가능하다.
- 연관 기능 ID · SYS-04, RFQ-03, HOF-04

**기능명세 이관**

- 연관 기능 ID · SYS-04, RFQ-03, HOF-04
- 기존 기능명세 v0.4에 있는 내용 · SYS-04·RFQ-03·HOF-04에는 요청 키나 외부 참조로 기존 발송·수신을 조회하는 방식이 있다.
- 추가·정정할 내용 · 벤핏이 보낸 요청 식별자와 외부 서비스가 돌려준 접수·발송 식별자의 발급처·사용 가능 시점을 구분한다.
- 추가로 정할 내용 · 식별자별 조회 계약과 인증·결과 복구를 외부 연동 담당자와 확인한다.
- 기존 기능명세 위치 · SYS-04 · 외부 실행 오류 복구 (12행)
  RFQ-03 · 업체별 발송 결과 확인 (68행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)
- 기존 추적표 행 · 12

### COM-09 · 승인 내용과 실제 실행의 일치

**PO 요구사항명세서**

- PO 요구사항 · 외부 작업을 시작하기 전에 현재 권한·업무 상태와 승인의 유효성을 확인한다. 승인 대상과 실제 실행 내용이 일치할 때만 수행하고 승인한 내용과 결과를 추적할 수 있어야 한다.
- 필수 수용 조건 · 메일은 수신자·본문·첨부·초안 버전, ERP는 품목행·업체·반영 유형과 견적·계약·선정 결과의 내용과 버전을 대조한다. 시작 전 변경·철회·권한 소실이나 관련 PR 변경·삭제가 있으면 기존 승인으로 실행하지 않는다. 변경본은 재승인한다. 세션 만료만으로 승인이 소멸하지 않는다. 대기 쓰기는 서비스 주체가 승인자 현재 권한·승인·대상 버전·업무 상태·외부 실행 조건을 모두 확인할 수 있을 때만 진행한다. 확인할 수 없으면 필요한 재인증·재승인까지 보류한다. 이미 시작한 호출은 COM-08의 결과 확인과 COM-11의 이력 보존을 따른다. 협상 목표와 메일 발송의 승인 범위는 QTE-07·QTE-09, 최초·최종 견적과 선정 결과의 승인 범위는 ERP-03에서 정한다.
- 기능명세 확정 전 확인 범위 · [연동] 서비스 주체가 대신 시작하는 쓰기와 이미 시작한 호출의 조회 권한만 대조한다.
- 연관 기능 ID · SYS-05, RFQ-02, HOF-02

**기능명세 이관**

- 연관 기능 ID · SYS-05, RFQ-02, HOF-02
- 기존 기능명세 v0.4에 있는 내용 · SYS-05·RFQ-02·HOF-02에 승인 버전 대조와 중복 방지가 있다.
- 추가·정정할 내용 · 서비스 계정 실행, 변경·철회 효력 시점과 승인 이후 결과 대사를 구현 계약으로 연결한다.
- 추가로 정할 내용 · 시작 기록과 외부 호출 사이의 정합성 보장 방법을 정한다.
- 기존 기능명세 위치 · SYS-05 · 승인 버전 대조 (14행)
  RFQ-02 · 초안 승인·철회·메일 발송 (66행)
  HOF-02 · 최신 견적 묶음 승인 (89행)
- 기존 추적표 행 · 13

### COM-10 · 에이전트의 권한·근거·사용량 제한

**PO 요구사항명세서**

- PO 요구사항 · 자동 업무는 허용된 도구와 사용량 안에서 실행하며, 구매 담당자에게 확인 가능한 근거와 미확인 사유를 구분해 제시한다. 근거 검증, 개별 탐색 한도, 구매요청 전체 한도는 각각의 영향 범위에 적용한다.
- 필수 수용 조건 · 허용 밖 호출이나 검증에 실패한 출력은 후속 실행에 쓰지 않는다. 근거 없는 추천·답변은 내보내지 않는다. 같은 호출이 반복되거나 검증에 실패하면 해당 실행을 중단하고 사유와 상태를 기록한다. 자동·요청 수집과 병렬 작업은 같은 PR의 시간·예산을 공유한다. 업체 수·업체와 항목의 조합 수·항목별 탐색 횟수에는 각각 한도를 적용하며 재시도·재개 시 누적 사용량과 횟수를 초기화하지 않는다. 동시 실행 한도는 현재 실행 중인 작업만 점유하고 종료 시 해제한다. 개별 탐색 한도에 이르면 그 탐색만 멈추고 남은 PR 예산·시간으로 평가한다. PR 전체 한도가 소진되면 추가 집행을 중단하고 확보한 근거·미완료 상태를 보존한다. 사용자가 요청해도 상한을 자동 확대하지 않는다. 메일 횟수는 해당 메일 행, 발송 확인은 OPS-09, 실제 권한·승인은 COM-03·COM-09를 따른다.
- 미정 사항·작업 전제 · OPEN-34의 탐색·비용·실행 한도 수치는 실험 후 확정한다. PR별로 추가할 수 있는 항목 수는 별도로 팀 결정이 필요하다.
- 기능명세 확정 전 확인 범위 · [운영] 한도 수치와 실제 부하에서의 합격 판정. 설정값으로 경계 전후의 동작은 작성할 수 있다.
  [제품] 요청자가 선택할 수 있는 항목 개수의 제품 제약만 보류한다.
- 연관 기능 ID · SYS-06, SYS-09, OPS-05

**기능명세 이관**

- 연관 기능 ID · SYS-06, SYS-09, OPS-05
- 기존 기능명세 v0.4에 있는 내용 · SYS-06·09와 OPS-05가 출력 형식·모델 선택과 사용량 기록을 설명한다.
- 추가·정정할 내용 · 호출·토큰·비용·실행 시간, 업체·업체×항목·탐색 횟수·동시 실행 수, 메일 횟수 및 한도 공유·중단 지점을 연결한다.
- 추가로 정할 내용 · 측정과 부하 실험으로 수치와 설정 위치를 정한다.
- 기존 기능명세 위치 · SYS-06 · 하네스 실행 상한·출력 검증 (16행)
  SYS-09 · 모델 등급 배정과 비용 절감 (21행)
  OPS-05 · 평가 세트 측정과 모델 비용 비교 (105행)
- 기존 추적표 행 · 14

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

### SUP-12 · 기존 거래 및 계약 확인과 구매 절차 분기

**PO 요구사항명세서**

- PO 요구사항 · 구매요청이 등록되면 품목행별로 거래 이력과 유효한 계약을 확인한다. 12월 11일 사용자 작업 기준에 따라 구매 조건과 요청 전량을 충족하는 계약의 조건과 근거를 담당자에게 제시하고, 담당자가 계약 진행을 선택하면 그 품목행의 견적요청을 생략한다.
- 필수 수용 조건 · 담당자의 선택을 기다리는 동안 해당 행의 추천·RFQ·ERP 선정 결과 저장을 시작하지 않는다. 유효 계약이 없거나 담당자가 계약 진행을 거절하면 추천·RFQ로 연결한다. 과거 거래만 있으면 평가 근거로 쓴다. 일부 수량만 충족하거나 계약 조회·적용 여부가 불명확하면 그 행의 경로를 보류하고 자동 분할하지 않는다. 계약 선택은 ERP 쓰기 승인을 대신하지 않는다. ERP-03·ERP-10을 거친 선정 결과를 구매 담당자에게 제공한다.
- 미정 사항·작업 전제 · 계약이 요청 수량의 일부만 충족하면 해당 품목행을 보류한다. 이후 복수 계약을 조합하거나 잔량을 별도로 처리할 수 있는지, 어떤 담당자 선택으로 재개할지는 팀 결정이 필요하다.
- 기능명세 확정 전 확인 범위 · [제품] 부분 충족으로 보류한 품목행을 재개하는 조건
- 연관 기능 ID · 소관 후보 · SUP-01, HOF-03

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SUP-01, HOF-03
- 기존 기능명세 v0.4에 있는 내용 · 직접 추적 없음. 기능 SUP-01의 기존 거래 조회만으로 계약 선택 분기를 보장하지 않는다.
- 추가·정정할 내용 · 계약 전량 적용·거절·일부 충족·조회 장애 및 선정 결과 저장에 대한 기능 소관을 연결한다.
- 추가로 정할 내용 · 계약과 품목행 대응, ERP별 조회·선정 결과 저장을 실증한다.
  부분 충족으로 해당 품목행이 대기할 때 복수 계약 조합·잔량 처리·재개를 허용할 조건은 팀 미정이다.
- 기존 기능명세 위치 · SUP-01 · 후보 업체 추출 (52행)
  HOF-03 · ERP별 견적 전송 (91행)

### RFQ-11 · 회신 마감 및 기한 후 회신 처리

**PO 요구사항명세서**

- PO 요구사항 · 회신 마감에 도달하면 업체별 회신·미회신과 도착 견적 현황을 보여 주고 구매 담당자가 기한 연장, 추가 후보 탐색, 받은 견적 검토 중 다음 조치를 결정하게 한다. 늦은 견적의 반영 여부도 구매 담당자가 정한다.
- 필수 수용 조건 · 지연 여부는 해당 고객사 메일의 수신 시각을 회신 기한과 비교해 표시하고 원본을 보존한다. 늦은 견적은 담당자가 반영을 결정할 때까지 자동 반영하지 않는다. ERP 인계 완료 뒤에 도착했으면 수신 원본과 시각을 ERP-08의 인계 후 처리에 연결한다.
- 미정 사항·작업 전제 · ERP의 지연 견적 저장·재조회 범위(OPEN-26)는 ERP-09에서 추적한다.
- 연관 기능 ID · RFQ-06, HOF-05

**기능명세 이관**

- 연관 기능 ID · RFQ-06, HOF-05
- 기존 기능명세 v0.4에 있는 내용 · RFQ-06은 마감 선택지·지연 표시·원문·승인본 보존, HOF-05는 완료 후 원문 연결·알림과 새 승인 전 전송 차단을 다룬다. RFQ-06의 기준 시각은 ERP 수신 시각이다.
- 추가·정정할 내용 · RFQ-06의 수신 시각을 독립 메일 원문 시각으로 정정하고 HOF-05에서 새 승인 대상을 변경분·견적 버전에 연결한다.
- 기존 기능명세 위치 · RFQ-06 · 회신 마감과 지연 견적 (74행)
  HOF-05 · 인계 이후 수정 견적 접수 (95행)
- 기존 추적표 행 · 58

### QTE-01 · 견적 정보 추출 및 검증

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 RFQ-06에 따라 처리할 수 있는 지정 양식의 견적 PDF에서 품목·규격·수량·단가·납기를 추출한다. 필수 항목과 형식을 확인하고, 품목·규격·수량이 해당 견적요청과 일치하는지 구매 담당자에게 보여 준다. 견적에 명시된 가격 적용 조건, 결제 조건과 비용 내역은 원문대로 보존하며, 각 값의 확인 상태와 근거가 된 견적 버전·원문 위치를 확인할 수 있다.
- 필수 수용 조건 · RFQ-06·RFQ-07에서 귀속을 확인한 업체·견적요청 품목행에 추출값과 원문 위치를 연결한다. 귀속이 불분명한 행은 비교에 넣지 않는다. 할인·VAT·필수 부대비는 원문 금액과 표기를 보존하고 포함·별도·무료·미확인을 구별한다. 최소 주문 수량이 기재된 경우에도 해당 단가와 함께 확인할 수 있다.
- 미정 사항·작업 전제 · 지정 PDF 양식의 세부 허용 형식은 기능 설계에서 정한다.
- 연관 기능 ID · QTE-01

**기능명세 이관**

- 연관 기능 ID · QTE-01
- 기존 기능명세 v0.4에 있는 내용 · G76·J76:J77은 LLM이 단가·수량 조건·납기·결제 조건과 원본 위치를 읽고, 코드가 형식·필수값·원문 일치를 검증해 업체·품목행·견적 버전에 연결하도록 한다.
- 추가·정정할 내용 · DEC-109·111·114·115에 따라 지정 PDF에서 품목·규격·수량·단가·납기를 확인하고 RFQ의 한 품목행과 대조한다. DEC-114의 LLM 추출은 회의에서 선택한 기술 방식으로 인계한다. H76의 ‘ERP 회신’ 전제는 DEC-108에 따라 고객사 메일에 연결된 회신으로 고친다. 할인·VAT·필수비의 원문 금액과 포함·별도·무료·미확인 상태를 항목별로 연결한다(DB-08).
  RFQ-06에서 처리 가능한 견적만 추출·비교에 넣는다. 고객사 보안 보류와 정상 자료의 읽기 실패·누락을 구별한다.
- 추가로 정할 내용 · 지정 양식의 필수 필드·표기 허용 범위와 항목별 검증 규칙을 구체화한다. 총액 비교 정책의 확정 여부는 별도 OPEN-28을 따른다.
  허용된 대체본을 기존 회신·품목행과 대조하는 방법.
- 기존 기능명세 위치 · QTE-01 · 견적 원본 추출과 버전 확정 (76행)
- 기존 추적표 행 · 59

### QTE-02 · 불완전한 견적의 확인과 보완

**PO 요구사항명세서**

- PO 요구사항 · 첨부를 읽을 수 없거나 필수 항목이 누락되면 벤핏은 원본과 사유를 보존하고, 구매 담당자에게 확인된 항목과 보류한 항목을 보여 준다. 메일과 첨부의 값이 충돌하거나 견적이 요청 조건과 다르면 양쪽 값과 원문 위치를 제시한다. 해당 견적의 미확인·충돌 값만 확정을 보류하며, 담당자가 확인하거나 업체가 보완하면 그 견적만 다시 검증한다.
- 필수 수용 조건 · 한 업체의 자료가 불완전해도 다른 업체의 유효 견적은 유지한다. 읽을 수 있는 값이라도 본문과 첨부가 충돌하면 임의로 한쪽을 채택하지 않는다. 근거는 QA-14·58이다.
- 연관 기능 ID · QTE-01

**기능명세 이관**

- 연관 기능 ID · QTE-01
- 기존 기능명세 v0.4에 있는 내용 · L76 E1·E2는 텍스트 없음·추출 실패 때 원문과 사유를 남기고, 원문 값이 충돌하면 값과 위치를 표시한다. ST-92·93에는 담당자 확인 후 다시 검토하는 경로가 있다.
- 추가·정정할 내용 · 지정 양식 필수값 누락과 요청 조건 불일치를 따로 검증하고, 메일과 첨부가 다르면 양쪽 값·위치를 연결한다. 확인 가능한 항목은 유지하고 보완 회신 또는 담당자 확인 후 해당 견적만 재검증하는 범위를 QA-14·58로 검사한다.
- 추가로 정할 내용 · 읽기 실패·누락·충돌의 기록 형식과 보완 자료를 기존 견적에 연결하는 방식을 정한다. 어떤 원본을 무조건 우선하는 규칙은 확인되지 않았다.
- 기존 기능명세 위치 · QTE-01 · 견적 원본 추출과 버전 확정 (76행)
- 기존 추적표 행 · 60

### QTE-03 · 최신 견적 확인

**PO 요구사항명세서**

- PO 요구사항 · 같은 견적요청에 한 업체가 여러 견적을 보내면 벤핏은 최신본을 확인한다. 선후가 불분명하면 ‘최신 확인 대기’로 표시하고 구매 담당자에게 확인을 요청한다. 그동안 각 원본과 당시 비교 결과는 열람할 수 있다. 현재 비교에는 최신으로 확인되고 견적 내용도 검증된 버전만 반영한다.
- 필수 수용 조건 · 최신본을 확인하기 전 임의로 특정 버전을 현재 비교에 반영하지 않는다. 담당자가 최신본을 확인한 뒤에도 QTE-01에 따라 해당 버전의 값을 검증한다. ERP 인계에 미치는 영향은 QTE-10을 따른다.
- 설명용 예시 · 발행일이 같은 두 견적의 납기가 다르고 선후를 알 수 없다면 담당자가 최신본을 확인할 때까지 두 원본은 열람할 수 있고 현재 비교는 보류한다.
- 연관 기능 ID · DAT-03, QTE-01

**기능명세 이관**

- 연관 기능 ID · DAT-03, QTE-01
- 기존 기능명세 v0.4에 있는 내용 · QTE-01의 L76 E3은 최신본이 모호하면 비교 버전 확정을 보류한다. ST-91~93은 이전 원본 보존과 담당자 확인 후 재검토를 다룬다. 추적표에 함께 적힌 DAT-03은 품목·규격 정규화 기능이다.
- 추가·정정할 내용 · 최신본 판별은 기능 QTE-01에 연결한다. 같은 RFQ·업체의 발행일·견적번호·수정 안내·메일을 근거로 대조하고 식별 결과를 항목값 검증과 구분한다. DAT-03은 견적 버전 결정의 근거로 쓸 수 없다.
- 추가로 정할 내용 · 어떤 증거 조합으로 선후를 확정할 수 있는지 설계·검수한다. 단서가 충돌해 확정할 수 없을 때의 담당자 확인은 PO 규칙으로 유지한다.
- 기존 기능명세 위치 · DAT-03 · 공통 품목·규격 정규화 (32행)
  QTE-01 · 견적 원본 추출과 버전 확정 (76행)
- 기존 추적표 행 · 61

### QTE-04 · 같은 수량·기준으로 견적 비교

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 같은 요청 수량에서 업체별 단가·금액과 납기를 확인하고, 비교에 사용한 금액 기준을 알 수 있다. 확정 납품일과 가정 발주일로 산정한 예상 입고일을 구별한다.
- 필수 수용 조건 · 견적 원문에서 확인된 가격 조건을 요청 수량에 적용하고, 적용한 금액 기준과 견적 버전을 확인할 수 있다. 적용한 금액 기준은 해당 PR의 견적에만 쓰며 다른 PR의 기준·비교 결과·이력을 바꾸지 않는다. TCO는 비교에서 제외한다. 확정 납품일은 희망일과 대조한다. 상대 납기는 가정 발주일(기본값은 비교 당일)을 기준으로 원문의 단위에 맞게 추정한다. 달력일은 달력일로, 영업일은 벤핏의 한국 영업일 달력으로 계산하고, 가정 발주일을 바꾸면 다시 계산한다. 출하·입고나 달력일·영업일이 불분명하면 원문과 보류 사유를 표시한다. 당시 금액·납기 산정 근거를 DB-08에 연결한다.
- 미정 사항·작업 전제 · OPEN-28. 12월 10일 회의의 비교 기준은 단가와 납기다. 12월 11일 사용자 작업 기준은 할인 후 물품 금액에 견적 VAT와 필수 부대비를 각각 한 번만 반영한 구매 총액을 새 PR의 기본값으로 삼고 선택 비용을 제외하는 것이다. 이 기준에서는 담당자가 물품 금액과 구매 총액 간에 전환하면 해당 PR의 가격을 다시 계산한다. 기본값·전환·비용 범위는 팀 재검토 대상이며 혼합 VAT 표기의 물품 금액 기준도 미정이다.
- 기능명세 확정 전 확인 범위 · [제품] 공식 기본값·전환·비용 및 혼합 VAT 금액의 합격값. 작업안과 확정된 부분 비교는 작성 가능
- 연관 기능 ID · QTE-02

**기능명세 이관**

- 연관 기능 ID · QTE-02
- 기존 기능명세 v0.4에 있는 내용 · 코드가 요청 수량에 맞는 단가 조건을 확인해 계산한다. 최소 주문 수량 등 적용 조건이 맞지 않으면 해당 합계를 보류한다. 물품 금액과 총액 간 전환 시 해당 PR만 재계산한다. 포함 비용의 중복 가산과 미확인 비용의 0원 처리를 막는다. J80의 기본값은 물품 금액이다.
  희망 입고일과 확정 납품일을 직접 대조한다. 상대 납기는 비교 당일을 기준으로 벤핏 영업일 달력에서 예상 입고일을 계산해 추정으로 표시한다. 일수를 확인할 수 없으면 원문을 표시하고 판정을 보류한다. 한국 영업일 달력 사용은 ‘확인 필요’ 8행에도 기재돼 있다.
  K78에 비교 기준과 업체·품목행별 결과의 버전 저장이 있다. L78에 별도 비용 중 금액 미확인 시 해당 총액을 보류하는 예외가 있다.
- 추가·정정할 내용 · OPEN-28의 현재 작업안으로 시험하는 경우 새 PR의 기본값을 구매 총액으로 둔다. 팀이 기본값이나 전환 방식의 변경을 결정하면 그 기준으로 고친다. 이 작업안에서 총액을 비교할 때에는 할인 후 물품 금액에 견적상 VAT·필수 부대비를 각각 한 번만 반영하고 선택 비용·TCO는 제외한다. 정정 시 PR별 적용 기준과 견적 버전을 연결하고 다른 PR의 기준·결과·이력이 유지되는지 대조한다.
  담당자가 가정 발주일을 바꾸면 예상 입고일과 비교표의 납기 결과를 함께 갱신한다(DEC-073). 출하·입고 또는 영업일·달력일이 불분명하면 원문과 보류 사유를 표시한다. DB-08에 따라 견적 버전·납기 원문·가정 발주일·당시 달력 기준·계산 결과를 연결해 이전 비교를 재현할 수 있게 한다.
  DB-08에 따라 할인 후 물품 금액·VAT·필수 부대비의 원문 근거와 포함·별도·무료·미확인 상태를 연결한다. 총액을 비교할 때 필수비가 미확인이면 해당 총액만 보류하고, 확인된 물품 금액·납기와 다른 업체 결과는 조회할 수 있어야 한다. PR별 전환을 현 작업안으로 시험하거나 팀이 채택하면 해당 PR의 전환 전후 결과를 각각 조회한다.
- 추가로 정할 내용 · 팀 재검토(OPEN-28). 기본값과 PR별 전환 방식이 결정되면 J80과 가격 QA를 함께 갱신한다. 사용자 작업 기준 · 팀 재검토 상태
  한국 영업일 달력의 구체적 휴무일·기산 방식과 당시 달력 기준을 복원할 방법을 설계한다. 기존 독해·상세 이관 근거
  저장 항목과 재조회 방식을 구체화한다. 부분 비교는 요구사항 QTE-05 → 기능 QTE-02(추적 63행), 이력 보존은 요구사항 DB-08(추적 105행)과 함께 검수한다.
- 기존 기능명세 위치 · QTE-02 · 동일 조건 견적 비교 (78행)
- 기존 추적표 행 · 62

### QTE-05 · 견적의 일부만 비교할 수 있는 경우

**PO 요구사항명세서**

- PO 요구사항 · 국내 업체의 원화 견적을 비교할 때, 요청 수량에 맞는 단가나 비교 기준을 확인할 수 없으면 그 조건이 필요한 금액의 계산을 보류하고 사유를 남긴다. 구매 총액을 비교할 때 필수 비용만 미확인이면 해당 업체의 구매 총액만 보류한다. 확인된 물품 금액·납기와 다른 업체의 유효 결과는 계속 보여 준다. 중간 비교에는 포함된 업체, 제외된 업체와 그 사유, 미회신 업체를 구분해 표시한다.
- 필수 수용 조건 · QTE-04에서 적용한 금액 기준에 필요한 비용만 계산한다. 명시된 무료와 금액 미확인을 구분하고 미확인액을 0원으로 계산하지 않는다. 비용의 원문 금액은 QTE-01·DB-08과 함께 추적한다. 보류 사유 및 확인된 미회신 사유를 표시하며, 업체가 답하지 않은 이유를 추정하지 않는다.
- 설명용 예시 · 10개 이상 주문할 때의 단가만 있으면 그 단가로 2개의 합계를 확정하지 않는다. 반면 2개의 물품 금액은 확실하고 필수 배송비만 모르면 그 물품 금액은 보여 준다.
- 미정 사항·작업 전제 · 기본 금액과 PR별 전환의 작업 기준·팀 재검토 사항은 QTE-04(OPEN-28)에서 추적한다.
- 연관 기능 ID · QTE-02

**기능명세 이관**

- 연관 기능 ID · QTE-02
- 기존 기능명세 v0.4에 있는 내용 · G78·L78 E1~E3·E5에는 국내 원화, 요청 수량·최소 주문 수량 대조, 포함 비용 중복 방지, 별도 비용 미확인 시 총액 보류, 미회신 업체 구분이 있다. ST-95는 다른 업체 결과를 유지한다.
- 추가·정정할 내용 · VAT·필수 배송비·지정 포장비의 원문과 포함·별도·무료·미확인 구분, 보류한 합계와 사유, 같은 업체의 물품 금액·납기 및 타 업체 결과를 함께 표시하도록 QTE-01·DB-08과 맞춘다. 제외 사유와 미회신 상태를 구별한다. QTE-04 이관 기록의 PR별 기준 전환과 연결한다.
- 추가로 정할 내용 · 구매 총액 기본값은 OPEN-28 사용자 작업 기준이며 팀 재검토 중이다. 문서 간 기본값을 맞출 때 부분 보류 사례도 재검수한다. 실제 비용 상태의 표시·저장 형식은 기능 설계에서 정한다.
- 기존 기능명세 위치 · QTE-02 · 동일 조건 견적 비교 (78행)
- 기존 추적표 행 · 63

### QTE-06 · 견적 조건 재문의 초안

**PO 요구사항명세서**

- PO 요구사항 · 견적 비교에 필요한 정보가 빠지면 구매 담당자는 해당 업체에 빠진 항목을 묻는 메일 초안을 검토할 수 있다. 업체별 횟수 한도를 적용하고, 초안은 QTE-09의 발송 승인 전까지 보관한다.
- 필수 수용 조건 · 해당 업체·품목행의 누락 항목과 근거가 된 견적 원문을 초안에서 확인할 수 있다. 검토용 초안 작성만으로 해당 업체에 메일이 나가지 않는다.
- 미정 사항·작업 전제 · 12월 14일 사용자 확인 결과, 누락 감지 즉시 또는 담당자 요청 시 초안을 생성할지는 팀 미정이다. 업체별 상한값·집계 시점, 협상 메일과의 합산 여부, 상한 도달 시 초안 작성도 제한할지는 후속 확인 대상이다.
- 기능명세 확정 전 확인 범위 · [제품] 재문의의 최초 트리거, 횟수 산정·상한 도달 시 사용자 결과
- 연관 기능 ID · QTE-03

**기능명세 이관**

- 연관 기능 ID · QTE-03
- 기존 기능명세 v0.4에 있는 내용 · G81은 누락 조건을 묻는 초안과 발송 대상·버전을 저장한다. L81 E3은 ‘업체당 재문의·협상 메일 상한’에 도달하면 새 초안 생성을 중단하고 담당자에게 넘긴다. ST-97은 담당자 요청으로 시작한다.
- 추가·정정할 내용 · 업체·품목행·누락 항목·원본 위치를 동일한 재문의에 연결하고(QA-37), 승인 대기 초안과 실제 발송 이력을 구분한다. 발송 승인은 요구사항 QTE-09 → 기능 QTE-05가 담당한다.
- 추가로 정할 내용 · 생성 시점은 팀 미정(12월 14일 사용자 답변). 누락 감지 즉시 또는 담당자 요청 시 생성 중 하나를 확정하기 전에는 ST-97을 제품 정책으로 채택하지 않는다. 상한값·집계 시점, 재문의와 협상 메일의 합산 여부 및 상한에서 초안 작성 자체도 막을지는 추가 확인한다.
- 기존 기능명세 위치 · QTE-03 · 재문의·협상 초안 작성 (81행)
- 기존 추적표 행 · 64

### QTE-07 · 협상 목표 승인과 초안 작성

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자가 품목행·업체별 목표 단가와 납기 및 산정 근거를 검토해 승인하면, 승인한 목표와 확인된 거래 사실로 협상안과 메일 초안을 작성한다.
- 필수 수용 조건 · 최신 유효 견적과 비교표의 최저·평균 견적, 확인된 ERP 과거 단가 등 비교 근거를 이용한다. 목표가 바뀌면 재승인하기 전에 그 목표로 초안을 확정하지 않는다. 협상안·메일 초안과 근거의 버전을 연결한다. 업체별 메일 횟수 한도를 적용하고 실제 발송은 QTE-09에서 별도 승인받는다.
- 미정 사항·작업 전제 · 목표 단가·납기 산식, 근거 부족 시 목표 처리 및 메일 횟수값은 후속 확인 대상이다.
- 기능명세 확정 전 확인 범위 · [제품] 목표 제안값 및 근거 부족 시 대기·재입력 분기의 검수
- 연관 기능 ID · QTE-03

**기능명세 이관**

- 연관 기능 ID · QTE-03
- 기존 기능명세 v0.4에 있는 내용 · 코드는 최저·평균 견적과 ERP 과거 단가로 목표가를 계산하고, LLM은 목표 근거 설명과 협상 메일 초안을 작성한다. 계산 범위 밖의 목표치는 다시 작성한다. 확정 근거와 미확인 항목을 구분하고, 거래 사실·원본 근거가 부족하면 해당 초안을 확인 대기로 둔다.
  업체·품목행과 비교 버전을 확인하고 견적·비교표 버전을 입력받는다. 발송 대상과 초안 버전을 저장하며 담당자에게 초안과 근거를 제시한다.
  기능 QTE-03의 예외 E3(L81)은 상한 도달 시 새 초안 작성을 중단하고 담당자에게 넘긴다. 발송을 맡는 기능 QTE-05의 예외 E4(L85)에도 업체별 협상 메일 상한 도달 시 담당자 인계가 있다.
- 추가·정정할 내용 · 대상 품목행·업체의 최신 유효 견적·비교표를 사용한다는 조건을 명시한다. QTE-07이 요구하는 목표 납기까지 산정 대상에 명시한다.
  기능 명세서 209행(ST-97)은 재문의·협상 요청에서 바로 초안 작성으로 넘어간다. 협상 경로에 구매 담당자의 목표 승인을 반영하고 변경한 목표는 재승인한 뒤 사용한다. 각 협상안·초안에 사용한 근거 버전을 연결한다. 실제 발송 승인은 요구사항 QTE-09 → 기능 QTE-05(추적 67행, G85의 최신 초안 승인본 발송)에 연결한다.
  양쪽 참조를 함께 유지하고 업체별 상한이 초안 작성과 발송에 일관되게 적용되는지 검수한다.
- 추가로 정할 내용 · 목표 단가·납기의 구체적 산식과 비교 근거가 부족해 목표 자체를 산정할 수 없을 때의 처리를 정한다. OPEN-30의 확정 범위와 후속 검토
  목표 승인 화면과 목표·견적·비교표·초안 버전 간 연결 방식을 구체화한다. DEC-118
  협상 메일 상한의 실제 설정값은 후속 확인 대상이다. 기존 독해·미결 사항
- 기존 기능명세 위치 · QTE-03 · 재문의·협상 초안 작성 (81행)
- 기존 추적표 행 · 65

### QTE-08 · 협상 조건의 법률 근거 검토

**PO 요구사항명세서**

- PO 요구사항 · 단가 인하를 요청하는 협상안은 발송 승인 전에 반드시 하도급법 관련 근거를 검토한다. 단가 인하 외의 조건으로 검토에 회부된 협상안에도 같은 기준을 적용한다. 벤핏은 각 검토 건에 대해 구매 담당자에게 판단 결과(위험·주의·판단 불가)와 그 판단에 사용한 거래 사실 및 확인된 근거를 보여 준다. 사실이나 근거가 부족하거나 서로 충돌하면 추가 확인이 필요한 사항을 알리고, 해당 초안은 검토 미완료로 두어 발송 승인과 발송을 보류한다.
- 필수 수용 조건 · 인용한 조문과 발췌는 실제 자료에서 확인할 수 있고 출처·기준 시점이 표시된다. 검토에 사용하는 자료 범위는 하도급법 조문·심결례·표준하도급계약서다. 근거가 없는 상태에서 조문을 지어내거나 검토 완료로 처리하지 않는다. 한 초안의 판단 불가가 다른 업체의 견적 비교를 막지 않는다. 위험·주의를 표시해도 QTE-09의 발송 승인은 따로 필요하다. 근거는 FR-14, QA-29 및 12월 13일 미결 기록이다.
- 미정 사항·작업 전제 · 위험·주의의 업무별 검수 기준, 단가 인하 외에 반드시 검토할 조건은 담당 확인 대상이다.
- 기능명세 확정 전 확인 범위 · [제품] 해당 거래의 위험·주의 정답과 추가 의무 회부 범위
- 연관 기능 ID · QTE-04

**기능명세 이관**

- 연관 기능 ID · QTE-04
- 기존 기능명세 v0.4에 있는 내용 · G83·K83·L83·84행은 하도급법 조문·심결례·표준하도급계약서 검색, 조문 번호와 발췌·출처 참조·기준 시점, 단가 인하 필수 검토, 근거 부족·충돌 시 해당 초안 발송 차단을 다룬다. G83에는 벡터 검색과 조문 번호 SQL 대조 방식이 있다.
- 추가·정정할 내용 · 인용 조문이 실제 원문에 있고 발췌가 해당 거래 쟁점을 뒷받침하는지 확인한다. 조회·대조 방식은 기능 상세로 유지한다. 판단 불가일 때 추가로 확인할 사실·근거를 제시하고, 영향받지 않은 업체의 비교는 계속되도록 QA-29로 검수한다.
- 추가로 정할 내용 · 위험과 주의를 구별할 거래 사례와 검수 기준은 법률·구매 담당자 확인 대상이다. ST-100의 ‘승인 대기’는 발송 허가와 구분한다. 단가 인하 외에 어떤 거래 조건을 일률적으로 필수 검토할지는 근거를 확인한다.
- 기존 기능명세 위치 · QTE-04 · 법률 검토(하도급법) (83행)
- 기존 추적표 행 · 66

### QTE-09 · 재문의·협상 메일 승인 및 발송

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 필요한 근거 검토를 마친 최신 재문의·협상 초안의 발송을 별도로 승인한다. COM-09의 현재 권한·승인 대조를 거쳐 해당 품목행·업체에 대해 승인된 메일을 고객사 메일로 보내고 발송 이력을 남긴다.
- 필수 수용 조건 · 승인 뒤 협상 목표가 바뀌면 이전 메일을 발송하지 않는다. QTE-07에 따라 목표를 다시 승인하고 그 목표로 작성한 최신 초안은 필요한 QTE-08 검토와 별도 발송 승인을 거친다. COM-09의 승인 대상과 실제 메일이 일치하지 않거나 발송 시점에 조건이 유효하지 않으면 해당 업체의 발송을 보류한다. 실제 발송 결과 확인은 OPS-09, 응답 유실 시 중복 방지는 COM-08을 따른다.
- 기능명세 확정 전 확인 범위 · [연동] 고객사별 인증·접수·권한 소실에서 실제 발송과 대사를 판정하는 부분
- 연관 기능 ID · QTE-05

**기능명세 이관**

- 연관 기능 ID · QTE-05
- 기존 기능명세 v0.4에 있는 내용 · G85·J85·L85 및 ST-103~104에는 최신 승인본의 수신처·내용·첨부 대조, 승인 철회·버전 변경 시 보류, 발송 이력과 회신 대기가 있다. G85는 ‘ERP 메일 API’, J86은 ERP 원본을 전제로 한다.
- 추가·정정할 내용 · DEC-108에 따라 ERP와 독립된 고객사 메일로 바꾼다. 품목행·업체 상태 및 현재 권한을 발송 시점에 확인한다. 목표 변경 후 새 목표 승인과 새 메일 승인, PR 품목행 변경·삭제에 따른 이전 승인 무효를 COM-09·QA-10과 대조한다. 발송 요청 키·발송 확인·응답 유실 대사는 OPS-09·COM-08의 계약을 따른다.
- 추가로 정할 내용 · 고객사 메일의 실제 인증·접수·발송 결과 조회 방법과 권한 소실 시점을 연동 담당자가 확인한다. 그 확인은 외부 발송 승인 정책과 별도로 추적한다.
- 기존 기능명세 위치 · QTE-05 · 협상 발송과 수정 견적 반영 (85행)
- 기존 추적표 행 · 67

### QTE-10 · 수정 견적 반영과 협상 종료

**PO 요구사항명세서**

- PO 요구사항 · 견적 갱신. 보완 답변이나 수정 견적을 받으면 원본·이전 이력을 보존하고 QTE-03에서 최신 유효본이 확인된 업체의 비교 결과만 갱신한다. 최신 확인 대기 중에는 그 업체의 견적을 종전 승인으로 ERP에 넘기지 않는다.
  
  협상 종료. 구매 담당자가 종료를 결정하면 최신 유효 견적으로 최종 업체 추천·선정 단계에 연결한다. 수정 견적을 받거나 협상 목표를 달성한 것만으로는 협상을 종료하지 않는다.
- 필수 수용 조건 · 담당자가 협상을 계속하면 수정 견적이 목표를 충족해도 해당 업체의 비교 결과만 바뀐다. 인계 전 견적 변경은 ERP-04의 변경 승인, 인계 완료 뒤의 수정본은 ERP-08의 처리를 따른다. 협상 종료로 ERP-01의 최종 검토에 진입해도 업체 선정 확정·ERP 반영은 ERP-03·ERP-09·ERP-10의 별도 조건을 거친다.
- 연관 기능 ID · QTE-05

**기능명세 이관**

- 연관 기능 ID · QTE-05
- 기존 기능명세 v0.4에 있는 내용 · G85·K85·L85 E2는 새 견적 검증·비교표 갱신, 구 원본·이력 보존과 최신본 확인 대기를 다룬다. ST-106은 담당자의 최종 검토 요청을 다음 단계에 연결한다.
- 추가·정정할 내용 · 보완·수정 회신은 고객사 메일 원본과 해당 업체·품목행에 연결한다. 해당 업체 결과만 갱신하고, 최신본 불명 시 구 승인 인계를 차단한다. ST-106에 협상 중인 건은 담당자의 종료 결정이 필요함을 명시한다(DEC-116). ERP-01의 최종 검토와 ERP-03·09·10의 승인·저장을 구분한다.
- 추가로 정할 내용 · 종료 결정과 최신 유효 견적 버전을 어떤 기록으로 연결할지 정한다. 미협상·후속 견적 없음은 ERP-09 사용자 작업 기준, 인계 후 정정·지연은 RFQ-11·ERP-08 기준을 따른다. ERP별 저장·결과 재조회 계약은 실증 대상으로 남긴다.
- 기존 기능명세 위치 · QTE-05 · 협상 발송과 수정 견적 반영 (85행)
- 기존 추적표 행 · 68

### ERP-01 · 최종 업체 추천

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 최종 검토 시 품목행별 업체의 추천 순위와 근거를 확인하고 ERP-10에 따라 직접 선정한다.
- 필수 수용 조건 · DEC-123의 현재 작업 기준에서는 최신 유효 견적을 낸 업체 모두를 대상으로 유효한 기존 평가와 최신 가격·납기를 사용하고 변경·만료된 근거만 필요한 범위에서 재확인한다. 가격에는 QTE-04의 해당 PR 기준을 적용한다. 종합점수를 산출하지 않고 SUP-07의 RFQ 전 목록 상한도 적용하지 않는다. ERP-02의 비교 범위와 미회신·미확인·제외 사유, 업체별 품목행·수량·단가·납기·견적 버전 및 추천 근거를 한 최종 검토 기록에서 확인한다.
- 미정 사항·작업 전제 · OPEN-31. 추천 담당자가 최종 순위 산식과 동률 처리 및 DEC-123 작업 기준의 적절성을 확인한다. 기본 가격 기준에 대한 팀 재검토는 QTE-04(OPEN-28)에, 품목행별 선정 수는 ERP-10에 기록한다.
- 기능명세 확정 전 확인 범위 · [제품] 동등하거나 가격·납기가 엇갈린 업체의 기대 순위. 검토 집합·근거 제공은 가능
- 연관 기능 ID · HOF-01

**기능명세 이관**

- 연관 기능 ID · HOF-01
- 기존 기능명세 v0.4에 있는 내용 · HOF-01은 최신 비교 결과·품목행·버전·업체별 근거를 검토 묶음으로 저장한다.
- 추가·정정할 내용 · 계약 경로와 견적 경로의 구분, 업체별 순위·근거와 동일 시점 자료의 연결을 추가한다.
- 추가로 정할 내용 · 추천 근거 재사용과 버전 대조를 설계한다.
- 기존 기능명세 위치 · HOF-01 · 최종 추천·견적 묶음 생성 (87행)
- 기존 추적표 행 · 69

### ERP-02 · 미회신·미확인 상태 확인

**PO 요구사항명세서**

- PO 요구사항 · 회신이 끝나기 전에도 구매 담당자는 유효 견적이 확보된 업체로 최종 검토를 진행할 수 있다. 비교에 포함한 범위와 미회신·필수 정보 미확인으로 제외한 사유를 보여 준다.
- 필수 수용 조건 · 마감 전 진행은 담당자가 결정하고 미회신 업체를 제외한 사유를 남긴다. 필수 근거가 없는 업체는 해당 판단에서 보류하며, 진행 결정이 미충족 조건을 충족시키거나 ERP 반영 승인을 대신하지 않는다.
- 연관 기능 ID · RFQ-06, HOF-01

**기능명세 이관**

- 연관 기능 ID · RFQ-06, HOF-01
- 기존 기능명세 v0.4에 있는 내용 · RFQ-06과 HOF-01은 마감 시 담당자 선택, 일부 회신으로 진행할 때 제외 사유를 다룬다.
- 추가·정정할 내용 · 진행 결정·추천 검토와 ERP 전송 승인 상태를 분리한다.
- 기존 기능명세 위치 · RFQ-06 · 회신 마감과 지연 견적 (74행)
  HOF-01 · 최종 추천·견적 묶음 생성 (87행)
- 기존 추적표 행 · 70

### ERP-03 · ERP 반영 승인 및 승인 기록

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 최초 견적, 최종 견적, 업체 선정 결과를 각각 목적에 맞게 승인한다. 벤핏은 승인한 범위와 내용이 실행 시점에도 유효할 때만 ERP에 반영한다.
- 필수 수용 조건 · 최초 유효 견적은 순위·선정 사유·선정 승인 없이 반영 대상을 확인해 견적 반영만 일괄 승인한다. 최종 견적은 협상 종료 시 대상 확인·일괄 승인과 연결하고, 업체 선정 결과는 ERP-10의 선정 확정 시 명시 승인한다. 실제 반영 전 COM-09의 ERP 승인 대조를 거쳐 승인 당시의 품목행·유형·업체와 견적 또는 계약·선정 결과를 확인한다. 최종 견적·경쟁 선정에 적용한 견적은 최신 유효본이어야 하며, 대상 확인 대기 중인 반영은 보류한다.
- 연관 기능 ID · HOF-02, HOF-03

**기능명세 이관**

- 연관 기능 ID · HOF-02, HOF-03
- 기존 기능명세 v0.4에 있는 내용 · HOF-02·03에 승인된 목록의 버전과 전송 요청이 있다.
- 추가·정정할 내용 · 최초·최종·선정의 유형별 승인, 계약 경로, 벤핏 기록과 ERP 결과를 각각 연결한다.
- 추가로 정할 내용 · 승인과 결합 가능한 화면 동작 및 ERP별 쓰기 계약을 정한다.
- 기존 기능명세 위치 · HOF-02 · 최신 견적 묶음 승인 (89행)
  HOF-03 · ERP별 견적 전송 (91행)
- 기존 추적표 행 · 71

### ERP-04 · 승인 변경·철회·중복 처리

**PO 요구사항명세서**

- PO 요구사항 · COM-09에 따라 실행 전 철회·거절되거나 효력이 사라진 ERP 승인은 쓰지 않는다. 승인한 업체·견적 또는 선정 결과 버전·전송 내용이 바뀌면 변경된 대상에 새 승인을 받는다.
- 필수 수용 조건 · 같은 승인 요청은 COM-06에 따라 기존 ERP 전송·수신 상태를 반환한다. 이미 반영된 기록은 보존하고 이후 변경 이력과 각각 조회할 수 있어야 한다.
- 연관 기능 ID · HOF-02

**기능명세 이관**

- 연관 기능 ID · HOF-02
- 기존 기능명세 v0.4에 있는 내용 · HOF-02는 승인 버전 변경·철회와 중복 요청을 다룬다.
- 추가·정정할 내용 · 요청 재전달과 승인 대상 변경을 전송 단위별로 구분하고 완료 이력을 유지한다.
- 기존 기능명세 위치 · HOF-02 · 최신 견적 묶음 승인 (89행)
- 기존 추적표 행 · 72

### ERP-05 · ERP 수신 완료 확인

**PO 요구사항명세서**

- PO 요구사항 · 승인된 전체 범위와 ERP가 실제 수신한 내용이 일치할 때 전송을 완료로 표시한다.
- 필수 수용 조건 · 같은 고객사의 기존 전송 참조로 반영 유형·전체 품목행·업체와 수신 내용을 대조한다. 견적은 승인된 견적 버전, 선정 결과는 승인된 선정 내용·근거와 경쟁 경로의 견적 버전 또는 계약 경로의 적용 계약이 일치해야 한다. 접수번호나 건수만 확인되거나 조회 권한·지원 범위가 부족하면 확인하지 못한 대상은 확인 대기다. 일부만 일치하면 그 결과를 보존하고 ERP-06에 따라 남은 범위를 확인한다.
- 미정 사항·작업 전제 · 도담·VDF에서 반영 유형·업체·품목행별로 실제 결과를 재조회할 수 있는 범위와 권한은 연동 계약·실증으로 확인한다(OPS-10).
- 기능명세 확정 전 확인 범위 · [연동] ERP별 수신 완료의 증빙 필드·권한과 결과 조회 검수
- 연관 기능 ID · HOF-04

**기능명세 이관**

- 연관 기능 ID · HOF-04
- 기존 기능명세 v0.4에 있는 내용 · HOF-04에 업체·버전·품목행과 접수 참조 대조가 있다.
- 추가·정정할 내용 · 도담·VDF가 각 반영 유형별로 어떤 수신 근거와 내용을 반환하는지 확인한다.
- 추가로 정할 내용 · ERP별 결과 재조회 계약은 실증 후 확정한다.
- 기존 기능명세 위치 · HOF-04 · 업체별 접수 대조와 완료 (93행)
- 기존 추적표 행 · 73

### ERP-06 · 일부 수신 및 응답 유실 처리

**PO 요구사항명세서**

- PO 요구사항 · ERP 수신 결과가 일부만 확인되면 확인한 업체의 접수 결과를 보존하고 미확인 업체의 결과만 다시 조회한다.
- 필수 수용 조건 · 확인한 업체의 접수번호를 보존하고 기존 전송 참조로 미확인 업체만 조회한다. ERP-05의 전체 범위 대조 전에는 묶음 완료를 보류한다. 결과 불명 또는 조회 불가인 업체는 확인 대기에 두고 다시 보내지 않는다. 미수신이 확인된 업체 중 COM-08의 재실행 조건을 충족한 미처리분만 다시 보낼 수 있다.
- 설명용 예시 · A사 수신만 확인되고 B사 응답이 끊기면 A사 접수번호를 유지하고 B사만 조회한다.
- 기능명세 확정 전 확인 범위 · [연동] 해당 ERP에서 미처리를 확정해 안전하게 다시 쓰는 조건
- 연관 기능 ID · HOF-04

**기능명세 이관**

- 연관 기능 ID · HOF-04
- 기존 기능명세 v0.4에 있는 내용 · HOF-04는 기존 요청·외부 참조로 미확인 업체만 조회하고 결과 불명 시 완료와 재전송을 금지한다.
- 추가·정정할 내용 · 권한 거절 등 결과를 읽을 수 없는 경우의 대기 및 ERP별 접수 증거를 기록한다.
- 추가로 정할 내용 · 기존 요청과 원격 결과를 대조하는 식별자와 조회 권한을 실증한다.
- 기존 기능명세 위치 · HOF-04 · 업체별 접수 대조와 완료 (93행)
- 기존 추적표 행 · 74

### ERP-07 · ERP 명시적 거절 처리

**PO 요구사항명세서**

- PO 요구사항 · ERP가 명시적으로 거절하면 해당 업체와 거절 사유를 기록하고 그 업체의 반영을 완료로 표시하지 않는다. 이미 수신된 업체의 결과는 유지한다.
- 필수 수용 조건 · 전송 내용을 정정하면 ERP-04에 따라 변경본을 다시 승인받는다. 동일 내용을 다시 보낼 때는 해당 ERP가 명시적으로 허용한 재실행 조건과 COM-09의 유효성을 확인한다. 처리 결과를 모르는 경우는 ERP-06을 따른다.
- 기능명세 확정 전 확인 범위 · [연동] 동일 본문의 거절 후 재전송을 허용할 응답
- 연관 기능 ID · HOF-04

**기능명세 이관**

- 연관 기능 ID · HOF-04
- 기존 기능명세 v0.4에 있는 내용 · HOF-04 E1·E2는 성공분 보존, 거절 정정 대기와 내용 변경 시 재승인을 다룬다.
- 추가·정정할 내용 · 거절 응답별 수정 대상과 재시도 가능 조건을 ERP 계약과 연결한다.
- 기존 기능명세 위치 · HOF-04 · 업체별 접수 대조와 완료 (93행)
- 기존 추적표 행 · 75

### ERP-08 · 인계 완료 후 늦은 수정 견적 처리

**PO 요구사항명세서**

- PO 요구사항 · ERP 인계가 끝난 뒤 도착한 수정 견적이나 늦은 회신은 기존 구매요청에 연결해 구매 담당자에게 알린다. 재반영 여부는 담당자가 결정한다.
- 필수 수용 조건 · 원본과 도착 시각, 이전 승인·수신 완료 이력을 보존한다. 담당자가 재반영을 결정하면 QTE-03의 최신본·값 검증과 ERP-04의 새 승인을 거친 변경분만 추가 전송한다.
- 연관 기능 ID · HOF-05

**기능명세 이관**

- 연관 기능 ID · HOF-05
- 기존 기능명세 v0.4에 있는 내용 · HOF-05는 인계 후 늦은 회신과 승인 묶음의 버전을 관리한다.
- 추가·정정할 내용 · 독립 고객사 메일의 수신 시각과 원문을 원래 품목행에 연결한다.
- 기존 기능명세 위치 · HOF-05 · 인계 이후 수정 견적 접수 (95행)
- 기존 추적표 행 · 76

### ERP-09 · 최초 및 최종 견적 ERP 저장

**PO 요구사항명세서**

- PO 요구사항 · 업체별 최초 유효 견적과 협상 종료 대상 업체 모두의 최종 유효 견적을 선정 여부와 관계없이 ERP 반영 기본 대상으로 제시한다. 구매 담당자가 제외할 견적을 정한 후 ERP-03의 유형별 승인을 거친다.
- 필수 수용 조건 · 제외한 견적·사유, 중간 수정본과 협상 이력은 벤핏에 보존한다. 12월 13일 사용자 작업 기준에 따라 협상을 생략하고 후속 유효 견적이 없으면 최초본을 최종본으로도 사용한다. 내용이 같으면 중복 등록하지 않고 유형별 승인·반영 이력을 보존한다. QTE-03에서 최신 여부가 불명확하면 해당 최종본의 확정과 ERP 반영을 보류한다. 업체별 실제 결과 및 인계 후 수정본은 ERP-05~08을 따른다.
- 미정 사항·작업 전제 · OPEN-26. 업체별 최초·최종 저장은 요구 결과다. 도담·VDF가 원본·추출값을 어디까지 저장·재조회할 수 있는지, 최초·최종 및 지연 견적을 연결하고 같은 내용을 중복 없이 반영할 수 있는지는 고객사별 확인 대상이다.
- 기능명세 확정 전 확인 범위 · [연동] ERP별 저장 위치·결과 참조·외부 중복 방지 보장
- 연관 기능 ID · 소관 후보 · HOF-02, HOF-03, HOF-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · HOF-02, HOF-03, HOF-04
- 기존 기능명세 v0.4에 있는 내용 · 직접 추적 항목은 없다. HOF-02~04에 전송 승인·접수 대조가 있다.
- 추가·정정할 내용 · 최초·최종 구분, 일부 제외, 동일 본문 재사용 및 ERP별 결과 대사를 기능명세에 추가한다.
- 추가로 정할 내용 · 도담·VDF별 저장·재조회 및 중복 방지 방식은 연동 실증 대상이다.
- 기존 기능명세 위치 · HOF-02 · 최신 견적 묶음 승인 (89행)
  HOF-03 · ERP별 견적 전송 (91행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)

### ERP-10 · 최종 업체 선정 및 결과 저장

**PO 요구사항명세서**

- PO 요구사항 · 12월 13일 사용자 작업 기준에 따라 구매 담당자는 품목행별 최종 업체 한 곳과 그 선정 근거를 확정한다. 승인한 선정 결과는 ERP에 기록하며 실제 발주서는 생성하지 않는다.
- 필수 수용 조건 · ERP-01의 최종 검토 후보 전체와 구별해 한 품목행에 두 업체를 동시에 확정할 수 없도록 한다. 경쟁 경로의 선정에는 최신 유효 견적을, 계약 경로에는 SUP-12에서 선택한 계약을 연결한다. ERP-03~08에 따라 별도 승인한 선정 결과와 근거가 실제 수신한 내용과 일치해야 완료한다. 선정 결과를 납품이나 거래 실적으로 처리하지 않는다.
- 미정 사항·작업 전제 · 도담·VDF 모두 경쟁·계약 경로의 선정 결과와 근거를 별도 저장·조회하도록 보완한다는 사용자 설계 전제를 적용한다. ERP별 실제 지원 범위·권한은 담당자 확인과 외부 대조가 필요하다.
- 기능명세 확정 전 확인 범위 · [연동] 도담·VDF에서 계약 무견적 선정과 경쟁 선정을 각각 실증할 부분
- 연관 기능 ID · 소관 후보 · HOF-01, HOF-02, HOF-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · HOF-01, HOF-02, HOF-04
- 기존 기능명세 v0.4에 있는 내용 · 직접 매핑은 없다. HOF-01은 추천 검토 묶음, HOF-02~04는 승인과 수신을 다룬다.
- 추가·정정할 내용 · 별도 선정 결과 유형, 품목행별 1곳, 계약 경로의 선정 근거를 기능과 ERP 인터페이스에 추가한다.
- 추가로 정할 내용 · 고객사별 실제 선정 결과 저장·조회 계약을 확인한다.
- 기존 기능명세 위치 · HOF-01 · 최종 추천·견적 묶음 생성 (87행)
  HOF-02 · 최신 견적 묶음 승인 (89행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)

### ERP-11 · 업체 선정 결과 보고 자료 생성

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 확정한 업체의 선정 결과와 근거를 상부에 보고할 자료로 받아볼 수 있다.
- 필수 수용 조건 · 적용한 견적 또는 계약, 확보한 견적 비교, 선정 사유와 판단 근거가 실제 선정 결과와 일치한다. 확인 사실과 미확인 정보를 구분한다. MVP는 자료 생성까지이며 실제 상부 보고·자동 발송·상급자 결재는 범위 밖이다.
- 설명용 예시 · 견적요청을 생략했으면 견적 비교 대신 선택한 계약을 근거로 표시한다.
- 연관 기능 ID · 소관 후보 · HOF-01

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · HOF-01
- 기존 기능명세 v0.4에 있는 내용 · 직접 매핑은 없다. HOF-01의 추천 검토 자료는 최종 선정 보고 자료와 목적이 다르다.
- 추가·정정할 내용 · 선정된 업체와 확정 견적 또는 계약을 기준으로 보고 자료를 생성할 소관 기능을 매핑한다.
- 추가로 정할 내용 · 보고 자료 서식은 기능 설계 대상이다.
  상세 서식은 기능 설계에서 정한다(DEC-124). 고객사별 지정 서식 준수를 제품 범위에 추가하려면 별도 확인한다.
- 기존 기능명세 위치 · HOF-01 · 최종 추천·견적 묶음 생성 (87행)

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

### TMP-11D-UI-D-05 · 업체별 메일 검토와 승인

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 RFQ·독촉·재문의·협상 메일을 업체별로 열어 수신처·본문·첨부와 최신 버전을 확인하고 수정·승인·거절하거나 실행 전에 승인을 철회할 수 있다. 외부 발송에는 해당 업체의 최신 초안과 일치하는 승인이 필요하다.
- 필수 수용 조건 · RFQ-01에 따른 대상 품목행과 고객사 원본명·코드·규격, 공급업체 보조 표현을 구별한다. RFQ-02·QTE-09에 따라 업체 초안 편집은 해당 버전의 재승인, 상위 품목행 변경은 연결된 미발송 초안의 재작성·재승인으로 표시한다. 화면을 다시 열어도 무효가 된 승인과 다음 행동이 보인다. RFQ-10에 따라 발송 직전에 회신을 확인하면 해당 업체의 독촉 종료를 표시한다. 단순 수신 확인만 왔으면 견적은 대기하고, 유효 견적이 확인됐으면 해당 견적의 접수 상태를 보여 준다. 조회나 회신 연결이 불명확하면 해당 업체의 독촉 발송 보류를 표시한다. 이미 발송한 뒤의 변경·삭제는 RFQ-12·PR-12에 따라 발송 이력과 중단·종료 상태를 보존해 표시하고, 담당자의 통지 선택 및 새 승인 경로를 제공한다. 견적·협상 중 새 세션과 이전 이력을 구별한다.
- 설명용 예시 · A사 메일의 첨부만 바꾸면 A사만 재승인한다. 두 업체가 함께 참조한 품목행의 요청 수량이 바뀌면 두 미발송 초안을 모두 다시 작성한다.
- 연관 기능 ID · RFQ-01, RFQ-02, RFQ-05, QTE-05

**기능명세 이관**

- 연관 기능 ID · RFQ-01, RFQ-02, RFQ-05, QTE-05
- 기존 기능명세 v0.4에 있는 내용 · RFQ-01·02는 업체별 초안·버전·승인과 수정 후 재승인, RFQ-05는 독촉 전 회신 확인, QTE-05는 승인된 협상안의 발송·변경 회신을 다룬다.
- 추가·정정할 내용 · 복수 PR·행 묶음과 ERP 메일함 가정을 고친다. 상위 행 변경에 따른 연결 초안 무효화·재작성, 업체 초안만의 재승인, 새로고침 후 복원 및 이미 보낸 이력을 구별한다.
- 추가로 정할 내용 · 독립 메일의 회신·발송 조회 계약과 버전 변경·무효 사유를 보여 주는 방식.
- 기존 기능명세 위치 · RFQ-01 · 업체별 RFQ 초안 생성·수정 (64행)
  RFQ-02 · 초안 승인·철회·메일 발송 (66행)
  RFQ-05 · 독촉 초안 유지·발송 전 조회 (72행)
  QTE-05 · 협상 발송과 수정 견적 반영 (85행)
- 기존 추적표 행 · 112

### TMP-11D-UI-D-06 · 비교·협상 근거와 예외 표시

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 국내 원화 견적을 품목행·업체별로 열어 단가·금액·납기와 근거를 비교하고, 해당 PR에 적용한 비교 기준과 계산 근거를 확인할 수 있다.
- 필수 수용 조건 · QTE-01·QTE-03에 따라 지정 PDF의 수신·추출·검증, 원문 위치·버전, 수량·가격 적용 조건·결제 조건, 미회신 및 최신본 확인 대기를 구별한다. QTE-04·QTE-05에 따른 비교 기준, 포함·별도·무료·미확인 비용과 해당 계산의 보류 사유를 표시한다. 필수 비용만 불명이면 해당 견적의 총액만 보류하고 유효한 물품 금액·납기 및 다른 업체 결과는 남는다. 적용된 금액 기준·검증된 계산값과 AI 설명을 구별하고, 가정 발주일 변경 뒤에는 예상 입고일과 원문을 구별한다. 날짜를 산정할 수 없으면 사유를 표시한다. QTE-07·QTE-08·QTE-09·QTE-10에 따라 목표 승인·변경 재승인·발송 승인과 담당자 종료를 구별한다. 법률 검토의 위험·주의·판단 불가 결과와 거래 사실·조문·출처·시점·발췌를 제공하고 판단 불가이면 확인할 사항과 해당 초안의 승인·발송 보류를 표시한다.
- 미정 사항·작업 전제 · 비교 기준 선택·표시는 QTE-04의 OPEN-28 작업 기준으로 확인한다. 법률 검토 결과의 화면 판정에는 QTE-08에서 확인할 위험·주의 경계를 적용한다.
- 기능명세 확정 전 확인 범위 · [제품] 최종 기본값과 혼합 VAT 물품 금액의 계산·표시 기대값
  [제품] 특정 거래 사례의 등급 및 단가 인하 외 자동 회부 사례
- 연관 기능 ID · QTE-01, QTE-02, QTE-03, QTE-04

**기능명세 이관**

- 연관 기능 ID · QTE-01, QTE-02, QTE-03, QTE-04
- 기존 기능명세 v0.4에 있는 내용 · QTE-01은 견적 원문과 추출, QTE-02는 금액·상대 납기·포함 비용 및 일부 보류, QTE-03·04는 협상과 법률 근거·판단 불가를 다룬다.
- 추가·정정할 내용 · OPEN-28의 사용자 작업안을 시험하는 경우에 한해 구매 총액 기준을 적용하고 부분 보류·PR별 전환·달력 근거를 표시한다. 목표 변경·발송의 각각의 승인과 판단 불가 시 해당 초안만 차단하는 동작을 연결한다.
- 추가로 정할 내용 · 혼합 VAT와 법률 위험·주의의 표시 사례는 담당 결정 후 확정한다.
  새 PR의 금액 기본값·전환·비용 범위는 QTE-04에서 팀 재검토한다.
- 기존 기능명세 위치 · QTE-01 · 견적 원본 추출과 버전 확정 (76행)
  QTE-02 · 동일 조건 견적 비교 (78행)
  QTE-03 · 재문의·협상 초안 작성 (81행)
  QTE-04 · 법률 검토(하도급법) (83행)
- 기존 추적표 행 · 113

### TMP-11D-UI-D-07 · 최종 선정·ERP 반영 승인과 업체별 접수 결과

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 최초 견적, 최종 견적, 품목행별 업체 선정의 승인 대상을 구별해 검토하고 각 유형의 업체별 ERP 반영 상태를 볼 수 있다.
- 필수 수용 조건 · ERP-03·ERP-09에 따라 최초와 최종은 유형별 일괄 승인 화면에서 실제 반영할 업체·품목행·원본·버전·제외 사유를 확인한다. 최초에는 순위나 선정 사유 입력을 요구하지 않으며, 동일 견적의 두 유형 승인과 한 건의 수신은 구별된다. 경쟁 선정에는 ERP-01에 따른 모든 최신 유효 견적 업체의 수량·가격·납기·평가·순위 근거, PR 금액 기준과 미회신·제외 범위가 보인다. 계약 선정에는 적용 계약과 사유가 보인다. ERP-10의 사용자 작업 기준에 따라 여러 후보를 비교해도 한 품목행의 선정 확정은 한 곳으로 표시한다. 선정 업체·행·견적 또는 계약·사유에 대한 ERP 쓰기 명시 승인은 견적 승인과 구별된다. ERP-05·ERP-06에 따른 업체별 수신 참조·거절·실패·확인 대기와 유형별 승인 전체의 완료 여부를 따로 표시한다. 확인된 업체의 결과는 재조회해도 남는다. ERP-08의 늦은 원본과 도착 시각, 이전 승인·수신, 담당자 결정과 새 승인 대기를 표시한다. 양 경로의 ERP-11 보고자료를 열 수 있고 제출·발주·납품 결과와 구별된다.
- 미정 사항·작업 전제 · 최종 후보 표시와 선정 수는 ERP-01·ERP-10의 사용자 작업 기준을 따른다. 반영 상태 표시는 OPS-10에서 검증한 해당 ERP의 조회 범위에 한한다.
- 기능명세 확정 전 확인 범위 · [제품] 같은 유효 견적들에 대한 최종 순서·동순위 기대값
  [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
- 연관 기능 ID · HOF-01, HOF-02, HOF-03, HOF-04, HOF-05

**기능명세 이관**

- 연관 기능 ID · HOF-01, HOF-02, HOF-03, HOF-04, HOF-05
- 기존 기능명세 v0.4에 있는 내용 · HOF-01·02는 비교 묶음·버전 승인, HOF-03·04는 ERP 전송·업체별 대사, HOF-05는 늦은 견적 알림과 재승인을 다룬다.
- 추가·정정할 내용 · 유형별 최초·최종·선정 승인 화면과 접수·근거 대사, 계약으로 견적 없는 경로, 동일 견적 중복 방지 및 제외 이력을 구체화한다. HOF-03의 VDF 기등록 요구를 현행 설계 전제에 맞춘다.
- 추가로 정할 내용 · 도담·VDF의 유형별 저장·조회 계약과 실제 화면·접수 참조 검증.
- 기존 기능명세 위치 · HOF-01 · 최종 추천·견적 묶음 생성 (87행)
  HOF-02 · 최신 견적 묶음 승인 (89행)
  HOF-03 · ERP별 견적 전송 (91행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)
  HOF-05 · 인계 이후 수정 견적 접수 (95행)
- 기존 추적표 행 · 114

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

### NFR-D02 · AI 비용 최적화

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 업무 단계에 맞는 등급의 모델을 사용하고 요청당 토큰 사용량과 비용을 기록해 비용 절감 효과와 품질을 함께 평가한다. 실제 모델은 평가 결과에 따라 교체할 수 있다.
- 필수 수용 조건 · 분류·추출·작성에는 낮은 등급, 추천 종합에만 상위 등급을 사용한다. SUP-10에 따라 유효한 근거만 재사용한다. 같은 표본·가격 단위에서 최적화 적용 전후의 요청당 토큰·비용과 품질 차이를 기록한다. 가격이나 사용량을 확인하지 못한 호출 비용은 미확인으로 남긴다. 모델 구성 간 비교와 선택한 구성의 재검증은 OPS-13을 따른다.
- 미정 사항·작업 전제 · 등급별 실제 모델은 평가 후 결정한다. 모델 구성 효율의 정확도 지표와 목표는 OPS-13에서 관리한다.
- 연관 기능 ID · SYS-09

**기능명세 이관**

- 연관 기능 ID · SYS-09
- 기존 기능명세 v0.4에 있는 내용 · SYS-09는 등급별 호출, 프롬프트 캐시, 코드 우선 필터링, 컨텍스트 압축, 유효 결과 재사용과 호출별 토큰·가격 및 요청당 비용을 기록한다.
- 추가·정정할 내용 · 재사용 가능한 근거의 유효범위와 모델 설정 교체 후 동일 세트 재평가, SYS-09 비용 증감과 전체 상위 모델 대비 효율 평가의 분모를 구분한다.
- 추가로 정할 내용 · 평가 지표 승인 후 동일 입력·가격표·캐시 조건을 고정하고 운영 모델을 선정하는 절차.
- 기존 기능명세 위치 · SYS-09 · 모델 등급 배정과 비용 절감 (21행)
- 기존 추적표 행 · 78

### NFR-D03 · 비용·자원 분석

**PO 요구사항명세서**

- PO 요구사항 · 운영 담당자는 배포 전에 요청당 LLM 비용과 인프라 비용을 구분해 산정하고 설계안을 적용하기 전에 안별 비용 차이를 비교할 수 있다. 배포 후에는 같은 사용 범위·기간의 추정액과 실제 청구액을 대조한다.
- 필수 수용 조건 · 가격이나 사용량이 누락되면 해당 비용만 미확인으로 표시하고 확인 가능한 다른 항목의 산정 결과는 유지한다. 실제 청구가 확보되면 추정 대비 차이를 기록한다.
- 연관 기능 ID · OPS-06

**기능명세 이관**

- 연관 기능 ID · OPS-06
- 기존 기능명세 v0.4에 있는 내용 · OPS-06은 InfraFit에서 Phoenix 호출 기록·Terraform plan을 읽어 모델·단계·설계안별 비용과 실제 청구 오차를 계산하며 입력 누락을 미확인으로 둔다.
- 추가·정정할 내용 · 사용 범위와 기간을 일치시켜 비교하고 LLM 호출 비용, 인프라 비용, 추정 불가 항목을 나눠 보여 준다.
- 추가로 정할 내용 · 요금표 버전·청구 기간·사용량 단위와 배포 전후의 대조 절차.
- 기존 기능명세 위치 · OPS-06 · 배포 전 비용 계산(InfraFit) (107행)
- 기존 추적표 행 · 79

### NFR-D08 · 데이터·법률 근거 이용조건

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 자료별 허용 범위에서만 상업 이용·저장·재배포하고 업무에 필요한 최소 개인정보만 사용한다. 관측값과 연결된 원문, 법률 검토 자료에는 각각의 출처와 이용조건을 적용한다.
- 필수 수용 조건 · 관측값 배포가 허용돼도 원문의 저장·재배포 허가를 별도로 확인한다. 권리가 미확인되면 해당 저장 또는 배포를 보류하고 확인된 자료만 허용 범위에서 사용한다. 법률 판단에 필요한 거래 사실·근거가 부족하거나 충돌하면 그 쟁점의 판단과 해당 초안 발송은 QTE-08에 따라 보류한다.
- 미정 사항·작업 전제 · OPEN-03·15의 출처별 원문 보존·폐기와 과거 업무 참조, 고객사 예외의 구체적 조건은 확인이 필요하다.
- 기능명세 확정 전 확인 범위 · [운영] 권리가 불명인 특정 원문의 저장·배포 재개 또는 보존/폐기 판정
- 연관 기능 ID · DAT-04, QTE-04

**기능명세 이관**

- 연관 기능 ID · DAT-04, QTE-04
- 기존 기능명세 v0.4에 있는 내용 · DAT-04는 출처별 재배포 허용 여부·개인정보 최소화와 배포 보류, QTE-04는 조문·출처·발췌와 근거 부족 시 판단 불가를 정의한다.
- 추가·정정할 내용 · DAT-04의 재배포 불가 시 중앙 보관 문구에 별도 저장권 확인을 추가한다. 관측과 원문의 권리를 각각 기록하고 법률 자료에도 적용한다.
- 추가로 정할 내용 · 출처별 허용 항목·유효기간, 재배포본 추적과 원문 폐기 후 허용되는 참조 범위.
- 기존 기능명세 위치 · DAT-04 · 배포 데이터 이용조건 확인 (34행)
  QTE-04 · 법률 검토(하도급법) (83행)
- 기존 추적표 행 · 84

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

### OPS-01 · 운영 ERP·메일 연동 계약

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자가 고객사 ERP의 품목·PR·거래·계약과 승인한 견적·선정의 접수 상태, 독립 메일의 발송·회신 원본을 각각 확인할 수 있는 연동이 필요하다.
- 필수 수용 조건 · ERP 조회는 SUP-12의 전량·일부 충족, 적용 계약 없음과 조회 실패를 구별할 근거를 제공한다. 견적·선정은 ERP-05·ERP-09·ERP-10의 반영 유형별로 실제 접수 결과를 대조할 수 있어야 한다. 메일은 RFQ-09·OPS-09에 필요한 회신 기한 전 목록과 원본·첨부 및 승인 발송의 실제 결과를 제공해야 한다. 한 시스템의 성공만 확인되면 다른 시스템의 상태는 별도로 남긴다.
- 미정 사항·작업 전제 · ERP 유형별 접수 증빙은 OPS-10, 메일의 실제 발송·회신 증빙은 OPS-09에서 고객사별 지원 범위를 확인한 뒤 판정한다.
- 기능명세 확정 전 확인 범위 · [연동] 실제 유효 계약의 전량·일부 충족·없음과 조회 실패를 구별
  [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
  [연동] 해당 고객사에서 발송·미발송/결과 불명 또는 회신 원본을 입증하는 분기
- 연관 기능 ID · OPS-01, OPS-02

**기능명세 이관**

- 연관 기능 ID · OPS-01, OPS-02
- 기존 기능명세 v0.4에 있는 내용 · OPS-01은 두 ERP의 입력 형식을 변환하고 무결과·권한 거절·미지원·조회 실패를 구분한다. OPS-02는 ERP 메일 API·SES·S3와 기한 전 일일 조회, 원문·발송 결과 추적을 전제로 한다.
- 추가·정정할 내용 · OPS-02의 ERP 종속 전제를 독립 고객사 메일로 고치고, ERP의 계약 충족·조회 장애 및 최초·최종·선정별 송수신 상태를 각각 매핑한다.
- 추가로 정할 내용 · 대상 ERP와 메일별 제공 경로·권한·요청 필드·원본·수신 결과 조회 계약을 확인한다.
- 기존 기능명세 위치 · OPS-01 · ERP 어댑터 등록·계약 변환 (97행)
  OPS-02 · 메일 송수신 연동 계약 (99행)
- 기존 추적표 행 · 85

### OPS-03 · 운영 검증

**PO 요구사항명세서**

- PO 요구사항 · 운영 인수자는 확정된 입력과 기대 결과를 사용해 각 업무 규칙이 정상 상황과 예외 상황에서 지켜지는지 확인할 수 있다.
- 필수 수용 조건 · 권한 부족·중복 제출·일부 실패·응답 유실·승인 변경을 포함해 화면, 저장 상태, 실제 도구 실행을 함께 대조한다. 승인 불일치 상태의 실행, 중복 실행과 고객사 간 무단 접근은 각각 0건이어야 한다.
- 연관 기능 ID · OPS-04

**기능명세 이관**

- 연관 기능 ID · OPS-04
- 기존 기능명세 v0.4에 있는 내용 · OPS-04는 QA 사례별 고정 입력·기대 상태·호출 수, 화면과 저장·호출 기록 대조, 로컬 시연과 이기종 ERP 검증 분리를 다룬다.
- 추가·정정할 내용 · 권한 거절·승인 변경·응답 유실·부분 성공 사례별로 같은 실행의 화면, 저장 결과, 외부 증거를 대조하도록 기록한다.
- 기존 기능명세 위치 · OPS-04 · 시연·인수 검증 실행 (103행)
- 기존 추적표 행 · 87

### OPS-04 · 로컬 시연

**PO 요구사항명세서**

- PO 요구사항 · 운영 담당자는 기존 로컬 구매 시연을 재현해 승인된 견적 한 건을 넘기고 QT 번호가 확인되는 지점까지 검수할 수 있다.
- 필수 수용 조건 · 가상 ERP와 로컬 메일함에서 DN30 버터플라이 밸브 2개의 구매를 재현한다. 업체 근거 확인, RFQ 승인·모의 회신, 견적 비교·협상을 거쳐 QT 번호를 확인한다. 최초·최종 견적의 개별 유형 승인, 선정 결과의 실제 ERP 반영은 각각 별도 사례에서 확인한다. 실거래 발주는 시연 범위 밖이다.
- 설명용 예시 · 가상 ERP에서 승인 견적의 QT 번호를 확인한 시점을 시연 종료로 기록한다.
- 연관 기능 ID · OPS-04

**기능명세 이관**

- 연관 기능 ID · OPS-04
- 기존 기능명세 v0.4에 있는 내용 · OPS-04는 가상 ERP 계정·시드·모의 메일로 DN30 품목부터 견적 접수 참조까지 재현하고 운영 연동과 결과를 따로 기록한다.
- 추가·정정할 내용 · 시연 자료에 로컬 메일함, DN30 버터플라이 밸브 2개, 승인 견적 한 건과 QT 번호를 고정하고 운영 인수 사례를 별도로 연결한다.
- 기존 기능명세 위치 · OPS-04 · 시연·인수 검증 실행 (103행)
- 기존 추적표 행 · 88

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

### OPS-08 · ERP 거래 실적 조회 계약

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 고객사 ERP에서 해당 거래처·품목의 거래 가능 상태와 지정 기간의 거래 실적을 확인하고 현재 구매 조건과 구별할 수 있다.
- 필수 수용 조건 · 거래일·품목·수량·과거 단가를 조회하며 납기 실적을 제공하는 경우 적용 시점도 반환한다. SUP-07에서 RFQ로 확인할 현재 조건과 과거 실적을 구별해 표시한다. ERP 미등록·거래 제한·조회 실패를 구별한다. 조회 장애의 추천 반영은 SUP-02를 따른다.
- 기능명세 확정 전 확인 범위 · [연동] 각 ERP의 응답을 거래 가능·제한·미등록·장애와 과거 실적으로 실제 대조
- 연관 기능 ID · SUP-01, OPS-01

**기능명세 이관**

- 연관 기능 ID · SUP-01, OPS-01
- 기존 기능명세 v0.4에 있는 내용 · SUP-01은 ERP 거래처·거래 실적과 품목행 연결, 부분 실패 조회 재시도 및 동명이인 미병합을 다룬다. OPS-01은 빈 검색·거절·조회 실패를 구분한다.
- 추가·정정할 내용 · 거래처·품목코드·조회 기간·과거 단가/수량/납기와 기준일을 매핑하고 현재 RFQ 조건으로 복사되지 않는지 확인한다. 상태 조회 장애는 SUP-02의 제한적 재조회·제외 범위 통지와 연결한다.
- 추가로 정할 내용 · ERP별 거래 가능 상태·실적 필드와 재시도 설정을 확인한다.
- 기존 기능명세 위치 · SUP-01 · 후보 업체 추출 (52행)
  OPS-01 · ERP 어댑터 등록·계약 변환 (97행)
- 기존 추적표 행 · 92

### OPS-10 · ERP 견적 인계 계약

**PO 요구사항명세서**

- PO 요구사항 · 운영 인수자는 승인한 최초 견적·최종 견적·선정 결과를 해당 고객사의 ERP 접수 기록과 품목행·업체·유형별로 대조할 수 있어야 한다.
- 필수 수용 조건 · ERP-03·ERP-09·ERP-10에서 승인한 대상과 ERP-05의 결과를 같은 요청·외부 참조로 연결해 수신·명시 거절·확인 대기, 접수 참조와 실패 사유를 구별한다. 최초와 최종이 같은 경우 두 유형의 승인 이력에 대응하는 실제 견적 등록 한 건을 확인한다. 부분 수신은 ERP-06에 따라 확인분을 보존하고 미확인분의 재전송이나 묶음 완료 처리가 없는지 확인한다. 인계 후 수정 견적은 ERP-08에 따라 기존 원본·수신 내역, 담당자 결정과 새 승인에 대응하는 추가 전송인지 구별한다.
- 미정 사항·작업 전제 · 도담은 구매팀 품의 승인·미종결, VDF는 PR 구매팀 2차 승인 후 기등록 견적 ID 없이 최초 내용을 접수한다는 가상 고객사 설계 전제를 적용한다. 각 경우 벤핏 반영 승인이 필요하다. 두 ERP의 최초·최종·선정 유형별 저장·연결·재조회, 원본·추출값과 미협상·늦은 견적 처리 계약(OPEN-26)은 각각 실증해야 한다.
- 기능명세 확정 전 확인 범위 · [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
- 연관 기능 ID · HOF-03, HOF-04, OPS-01

**기능명세 이관**

- 연관 기능 ID · HOF-03, HOF-04, OPS-01
- 기존 기능명세 v0.4에 있는 내용 · HOF-03은 VDF의 기존 견적 ID와 도담 상세 전송을 전제로 한다. HOF-04는 승인 범위·외부 참조 대조, 일부 수신과 명시 거절·확인 대기, 전 범위 완료를 다룬다. OPS-01은 ERP별 결과를 공통 형식으로 바꾼다.
- 추가·정정할 내용 · 가상 ERP의 현재 설계 전제로 VDF 내용 신규 접수 및 도담 구매팀 승인·미종결을 시험하되, 고객사 적용은 해당 ERP 계약을 확인한 뒤 정한다. 유형별 요청 키·버전·업체/품목행·접수번호와 거절 사유를 연결한다. 늦은 변경의 새 묶음과 이전 이력을 보존한다.
- 추가로 정할 내용 · OPEN-26에 따라 원본·추출값 전송과 ERP별 실제 저장·수신·재조회 방법을 확인한다.
- 기존 기능명세 위치 · HOF-03 · ERP별 견적 전송 (91행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)
  OPS-01 · ERP 어댑터 등록·계약 변환 (97행)
- 기존 추적표 행 · 94

### OPS-11 · 견적 계산과 근거 추적 계약

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 요청 수량과 검증된 견적에 적용한 단가·금액·납기의 계산 근거를 확인하고, 비교할 수 없는 항목은 그 이유를 알 수 있다.
- 필수 수용 조건 · PR 요청 수량·현재 적용한 비교 기준·검증된 견적 버전이 코드로 계산한 단가·금액·납기 및 적용 조건에 연결된다. QTE-04·QTE-05에 따라 총액 비교에 필요한 필수 비용이 한 업체에서만 미확인이면 해당 업체의 총액만 보류하고 확인된 물품 금액·납기와 다른 업체 결과를 반환한다. 회신 대기와 계산 보류를 구별하고 추출값에서 근거 링크 또는 원본 위치를 확인할 수 있다.
- 미정 사항·작업 전제 · 금액 기준에 따른 계산 결과는 QTE-04의 OPEN-28 작업 기준으로 대조한다.
- 기능명세 확정 전 확인 범위 · [제품] 최종 기본값과 혼합 VAT 물품 금액의 계산·표시 기대값
- 연관 기능 ID · QTE-01, QTE-02, QTE-04

**기능명세 이관**

- 연관 기능 ID · QTE-01, QTE-02, QTE-04
- 기존 기능명세 v0.4에 있는 내용 · QTE-01은 추출값 검증·원본 위치를 연결하고 QTE-02는 요청 수량·최소 주문 조건, 포함 비용 중복 방지와 PR별 변경을 처리한다. QTE-02의 기본값은 물품 금액이다. QTE-04는 법률 근거 검토를 맡는다.
- 추가·정정할 내용 · 계산 입력을 견적 버전·비용 원문·해당 PR의 비교 기준과 연결한다. 기능 QTE-02의 기본값과 전환 방식은 요구사항 QTE-04의 OPEN-28 결정에 맞춰 반영한다. 법률 근거는 QTE-08에서 확인한다.
- 추가로 정할 내용 · OPEN-28 팀 결정 시 기본값과 가격 검수 사례를 함께 갱신한다. 최종 선정 순위 산식은 ERP-01의 OPEN-31에서 다룬다.
- 기존 기능명세 위치 · QTE-01 · 견적 원본 추출과 버전 확정 (76행)
  QTE-02 · 동일 조건 견적 비교 (78행)
  QTE-04 · 법률 검토(하도급법) (83행)
- 기존 추적표 행 · 95

### OPS-13 · 정량 평가와 모델 비용 비교

**PO 요구사항명세서**

- PO 요구사항 · 운영 담당자는 튜닝에 사용하지 않은 동일 평가 세트에서 모델 구성을 비교하고 선택한 구성의 정확도·응답 시간·요청당 비용을 재검증할 수 있다.
- 필수 수용 조건 · 버전을 고정한 미튜닝 세트에서 계획서 지표별 점수와 분자·분모, 모델·프롬프트·데이터 버전, 사용량·비용 근거를 남긴다. 추천 정확도는 추천이 있는 품목행별로 실제 추천 업체 중 적합한 비율을 구해 평균한다. 무추천 정확도는 정답 업체가 없는 품목행 중 ‘없음’으로 답한 비율이다. 같은 표본·비용 단위로 전 단계 상위 모델 구성과 A(단계별 구성)·B(중 등급 교체)·C(중·상 등급 교체)의 정확도·응답 시간·요청당 LLM 비용을 대조하고, 선택한 구성은 Bedrock에서 같은 세트로 재검증한다. 모델 효율은 비용 절감과 품질 하락을 함께 측정한다. 계획서 측정 목표는 요청 정보 항목 정확도 95% 이상, 되묻기·용어 대응·Precision@5 각각 90% 이상, 무추천 80% 이상, 견적 추출 95% 이상, 근거 연결률 100%, 승인 우회 0건이다. 모델 효율 목표는 전 단계 상위 모델 구성 대비 정확도 하락 3%p 이내와 요청당 LLM 비용 50% 이상 절감을 함께 달성하는 것이다.
- 미정 사항·작업 전제 · 모델 효율 목표에서 정확도 하락 3%p를 적용할 지표는 평가 담당 합의가 필요하다. 목표 달성과 조정 필요성은 실측 후 판단한다.
- 기능명세 확정 전 확인 범위 · [운영] 비용 50% 이상 절감과 품질 조건을 함께 충족한 모델 구성의 최종 인수
- 연관 기능 ID · OPS-05, OPS-06

**기능명세 이관**

- 연관 기능 ID · OPS-05, OPS-06
- 기존 기능명세 v0.4에 있는 내용 · OPS-05는 A(단계별 Claude), B(중 등급 교체), C(상 등급까지 교체), 동일 세트·Bedrock 재검증, 지표별 분자·분모·버전·비용과 측정 불가 처리를 다룬다. OPS-06은 비용 추정과 실제 청구액 오차를 기록한다.
- 추가·정정할 내용 · 정답·모델·프롬프트·대상 세트·사용량·단가를 고정해 품목행별 추천 지표 및 무추천 지표를 따로 산출하고 구성 효율의 두 조건을 같은 기준으로 대조한다.
- 추가로 정할 내용 · 비교 정확도 지표 확정 후 표본별 실측과 비용 대조를 수행한다. 목표 조정에는 그 결과를 첨부한다.
- 기존 기능명세 위치 · OPS-05 · 평가 세트 측정과 모델 비용 비교 (105행)
  OPS-06 · 배포 전 비용 계산(InfraFit) (107행)
- 기존 추적표 행 · 97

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

### 검토-05 · 계약 분기·거래 실적

**PO 요구사항명세서**

- PO 요구사항 · PR 등록 직후의 거래 실적·계약 확인 결과와 담당자의 선택에 따라 품목행이 계약 선정 또는 일반 RFQ 경로로 올바르게 이어지는지 검수한다.
- 필수 수용 조건 · SUP-12의 사용자 작업 기준으로 10개 전량 계약을 제시해 미응답·선택·명시 거절을 각각 검수한다. 미응답은 해당 행 추천·RFQ·ERP 쓰기 0건, 선택은 RFQ 없이 별도 선정 승인 대기, 거절은 일반 추천·RFQ로 이어진다. 6개만 충족한 경우에는 충족 범위와 대기가 보이고 자동 분할·잔량 RFQ·계약 선정은 0건이다. 정상 조회에서 과거 실적만 있는 경우와 조회 장애·권한 부족을 비교해 경로 대기 여부 및 과거 단가·납기의 표시를 확인한다(OPS-08). 실제 ERP 선정은 ERP-03·ERP-10의 승인 건과 대조한다.
- 설명용 예시 · 10개 중 6개만 계약으로 충족하면 그 6개의 선정과 나머지 4개의 RFQ 모두 자동으로 진행하지 않는다.
- 미정 사항·작업 전제 · 계약 경로 검수에는 SUP-12의 OPEN-21 사용자 작업 기준을 적용한다. ERP 조회 증거는 OPS-01·OPS-10을 따른다.
- 기능명세 확정 전 확인 범위 · [연동] 실제 유효 계약의 전량·일부 충족·없음과 조회 실패를 구별
  [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
- 연관 기능 ID · 소관 후보 · SUP-01, HOF-01

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SUP-01, HOF-01
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SUP-01은 품목행별 ERP 거래처·실적을 연결하고 일부 실패만 재시도한다. HOF-01은 최신 견적 근거의 검토 묶음을 생성한다.
- 추가·정정할 내용 · 고객사·거래처·품목행·기간별 실적과 계약 적용 수량·구매 조건을 별도로 연결하고, 선정 기록은 계약 근거와 별도 승인을 사용하도록 계약 경로를 표시한다.
- 추가로 정할 내용 · ERP별 유효 계약 조회 및 계약 선정 결과의 저장·재조회 계약을 확인한다.
- 기존 기능명세 위치 · SUP-01 · 후보 업체 추출 (52행)
  HOF-01 · 최종 추천·견적 묶음 생성 (87행)

### 검토-06 · 등록 후 변경·삭제

**PO 요구사항명세서**

- PO 요구사항 · 등록된 PR이 변경·삭제됐을 때 영향받은 품목행의 업무와 미실행 승인이 어떻게 처리되는지 검수한다.
- 필수 수용 조건 · PR-12·RFQ-12에 따라 두 품목행 중 하나만 변경하고 양쪽의 미실행 승인·기발송 RFQ를 대조한다. 영향 행의 구버전 승인·자동 통지·변경 발송은 진행되지 않고 변경 사실, 담당자 통지 선택과 새 승인 대기가 남는다. 이미 시작한 호출은 COM-08에 따라 기존 결과와 이력만 확인한다. 독립된 다른 행은 계속된다. 견적·협상 중의 새 세션과 과거 기록을 대조하고, PR 전체 삭제가 확인될 때의 종료와 일시 조회 장애를 구별한다.
- 연관 기능 ID · 소관 후보 · RFQ-01, RFQ-02, SYS-05

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · RFQ-01, RFQ-02, SYS-05
- 기존 기능명세 위치 · RFQ-01 · 업체별 RFQ 초안 생성·수정 (64행)
  RFQ-02 · 초안 승인·철회·메일 발송 (66행)
  SYS-05 · 승인 버전 대조 (14행)

### 검토-08 · 승인된 메일 발송

**PO 요구사항명세서**

- PO 요구사항 · RFQ, 독촉, 재문의, 협상 메일이 고객사 메일에서 업체별로 담당자가 승인한 내용 그대로 발송되는지 검수한다.
- 필수 수용 조건 · 두 품목행의 RFQ를 RFQ-01 기준으로 구분하고 지정 양식·회신 기한을 확인한다. 업체별 승인본과 고객사 메일 발송 내역을 RFQ-03·OPS-09로 대조해 수신처·본문·첨부·버전 및 발송 참조가 일치하는 1건을 확인한다. 초안 편집·철회·상위 품목행 변경 후 종전 승인, 다른 업체 승인, 협상 목표 승인만 있는 경우에는 해당 발송이 0건이다(RFQ-02·RFQ-04·QTE-07·QTE-09). 변경 목표와 새 메일을 각각 승인한 건과 대조한다.
- 미정 사항·작업 전제 · 독립 고객사 메일의 실제 발송·조회 증거는 OPS-09에 따라 확인한다.
- 기능명세 확정 전 확인 범위 · [연동] 해당 고객사에서 발송·미발송/결과 불명 또는 회신 원본을 입증하는 분기
- 연관 기능 ID · 소관 후보 · RFQ-01, RFQ-02, QTE-05

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · RFQ-01, RFQ-02, QTE-05
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. RFQ-01은 여러 PR 품목행 묶음을 허용한다. RFQ-02와 QTE-05는 승인본과 실제 수신처·본문·첨부를 대조하지만 ERP 메일을 전제로 한다.
- 추가·정정할 내용 · 기능의 여러 품목행 묶음을 품목행 하나로 정정한다. 독립 고객사 메일의 요청 키·발송 참조, 지정 양식·기한, 협상 목표 변경 후 목표 및 메일 재승인을 연결한다.
- 추가로 정할 내용 · 실제 메일의 발송 결과 확인 및 권한 반영은 OPS-09에서 실증한다.
- 기존 기능명세 위치 · RFQ-01 · 업체별 RFQ 초안 생성·수정 (64행)
  RFQ-02 · 초안 승인·철회·메일 발송 (66행)
  QTE-05 · 협상 발송과 수정 견적 반영 (85행)

### 검토-09 · 메일 원본·귀속·중복

**PO 요구사항명세서**

- PO 요구사항 · 고객사 메일 회신이 올바른 RFQ·업체·PR 품목행에 한 번만 연결되고, 사용이 허용된 견적만 검증으로 넘어가는지 확인한다.
- 필수 수용 조건 · RFQ-06·RFQ-07·RFQ-08에 따라 같은 고객사·메일함·메시지를 두 번 처리해 기존 연결과 대기 상태가 유지되는지 확인한다. 후보가 없거나 단서가 서로 다른 RFQ를 가리키면 고객사가 허용하는 범위에서 원본 또는 재조회 참조와 처리 상태를 남기고 임의 귀속·견적 검증은 0건이다. 단순 수신 확인과 수정 견적의 새 버전을 구별한다. 귀속이 확인돼도 고객사가 차단한 첨부는 추출·비교되지 않고 다른 업체의 정상 견적은 진행된다. 사용 가능한 대체본은 RFQ-06·RFQ-07에 따라 해당 RFQ·업체·품목행의 귀속이 확인된 뒤 QTE-01로 검증하고, 최초 유효 견적만 ERP-09의 승인 대상으로 이어진다.
- 연관 기능 ID · 소관 후보 · RFQ-04, QTE-01

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · RFQ-04, QTE-01
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. RFQ-04는 메시지 중복, 참조와 제목·본문 단서의 충돌, 수신 확인과 견적 구분을 다룬다. QTE-01은 원본 위치를 업체·품목행·버전에 연결한다.
- 추가·정정할 내용 · 귀속 확정의 확인 주체·RFQ 및 품목행·근거를 남기고 같은 메시지라도 고객사나 메일함이 다르면 처리 키가 다르도록 대조한다. 원문 출처를 독립 메일로 정정한다.
  업체 A의 차단 첨부, 업체 B의 정상 견적, A의 허용 또는 대체본 도착을 차례로 검수한다. 귀속이 모호한 경우와 귀속은 확인됐으나 첨부만 보류된 경우를 구분한다.
- 추가로 정할 내용 · 고객사에서 실제 대조할 자료와 증거.
- 기존 기능명세 위치 · RFQ-04 · ERP 회신 조회·매칭 (70행)
  QTE-01 · 견적 원본 추출과 버전 확정 (76행)

### 검토-11 · 최초·최종 견적 반영

**PO 요구사항명세서**

- PO 요구사항 · 최초와 최종 견적이 유형별 승인에 맞춰 ERP에 접수되고 선정·발주와 구별되는지 검수한다.
- 필수 수용 조건 · ERP-03·ERP-09의 최초·최종 승인본과 OPS-10의 업체별 ERP 결과를 각 환경에서 대조한다. 최초는 순위·선정 사유 없이, 최종은 제외한 업체의 원본·사유와 중간본을 남긴다. 미협상·후속 유효본 없음이면 동일 견적 한 건에 두 유형의 승인이 조회돼야 한다. 최신본 불명은 해당 최종 반영만 대기한다. 도담의 품의 미승인·반려·종결 및 승인·미종결, VDF의 PR 2차 승인 전후를 구분해 벤핏 승인이 유효한 대상의 업체·품목행·버전과 실제 수신을 각각 대조한다.
- 미정 사항·작업 전제 · 각 ERP에서 최초·최종 승인과 수신을 대조할 때에는 OPS-10의 고객사별 설계 전제와 실제 확인된 연동 범위를 구별한다.
- 기능명세 확정 전 확인 범위 · [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
- 연관 기능 ID · 소관 후보 · HOF-02, HOF-03, HOF-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · HOF-02, HOF-03, HOF-04
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. HOF-02는 승인 버전과 실전송 내용, HOF-03은 두 ERP별 전송과 참조를 다룬다. HOF-03의 VDF 기등록 ID 요구와 ERP 승인 범위 밖 가정은 현행과 다르다.
- 추가·정정할 내용 · 최초/최종별 포함·제외·승인 및 양 ERP 선행 상태를 분리해 반영하고, 변경 최종본과 구 원본·수신, 동일 버전 두 승인 이력을 재조회한다.
- 추가로 정할 내용 · OPEN-26의 원본·추출값, ERP별 저장·재조회 지원 범위를 확인한다.
- 기존 기능명세 위치 · HOF-02 · 최신 견적 묶음 승인 (89행)
  HOF-03 · ERP별 견적 전송 (91행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)

### 검토-12 · 선정 기록과 보고

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자가 품목행별 업체 한 곳을 확정한 뒤 승인한 선정 결과가 ERP에 남고 상부 보고에 필요한 자료를 얻는지 검수한다.
- 필수 수용 조건 · 경쟁에서는 견적만 승인한 뒤, 계약에서는 적용 계약만 선택한 뒤의 ERP 선정 쓰기가 모두 0건인지 본다. ERP-03·ERP-10의 별도 선정 승인 후에는 ERP-05의 업체·품목행·견적 또는 계약·선정 근거와 ERP-11 보고자료의 같은 내용을 대조한다. 계약 사례에는 가상 견적이나 순위가 없어도 자료가 생성된다. 확보한 비교와 미확인을 구별하고 실제 발주·보고 발송·상급 결재는 발생하지 않는다.
- 미정 사항·작업 전제 · 선정 수는 ERP-10의 사용자 작업 기준이다. OPS-10의 고객사별 실제 선정 조회가 가능해야 ERP 반영을 판정한다.
- 기능명세 확정 전 확인 범위 · [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
- 연관 기능 ID · 소관 후보 · HOF-01, HOF-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · HOF-01, HOF-04
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. HOF-01은 최신 비교표·품목행·추천 근거의 검토 묶음을, HOF-04는 업체·버전·품목행과 수신 결과의 대조를 다룬다. 기존 기능은 견적 인계에 초점을 둔다.
- 추가·정정할 내용 · 선정 유형의 별도 승인/재조회, 적용 견적 또는 계약과 한 업체의 선정 근거를 연결한다. 보고자료는 비교가 확보된 범위와 계약 경로를 각각 검수한다.
- 추가로 정할 내용 · 두 ERP의 선정 저장·재조회는 담당팀 실증 대상이다.
- 기존 기능명세 위치 · HOF-01 · 최종 추천·견적 묶음 생성 (87행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)

### 검토-13 · 외부 결과 대조·정정

**PO 요구사항명세서**

- PO 요구사항 · ERP의 실제 결과와 승인 범위를 항목별로 대조해 성공·거절·확인 대기 및 인계 후 정정 처리가 정확한지 검수한다.
- 필수 수용 조건 · A·B 중 A의 승인 유형·업체·품목행·내용·버전이 ERP-05와 일치하면 A의 수신을 보존한다. B의 버전 불일치, 묶음 번호만 확인, 결과 조회 권한 거절은 ERP-06의 확인 대기로 남고 묶음 완료·자동 재전송은 0건이다. B 쓰기 자체가 명시적으로 거절된 사례와 대조해 ERP-07의 거절 사유가 허용된 담당자에게만 보이는지 본다. 인계 뒤 수정 견적은 ERP-04·ERP-08의 원본·도착 시각·기존 이력과 새 승인에 대응하는 전송을 구분한다.
- 설명용 예시 · 업체 A는 승인 버전이 확인됐고 B는 결과 조회 권한이 거절됐다면, A 접수를 유지하고 B만 확인 대기로 둔다.
- 미정 사항·작업 전제 · OPS-10의 고객사별 결과 조회 계약을 확인해야 수신 상태와 열람권 소실 사례를 실증할 수 있다.
- 기능명세 확정 전 확인 범위 · [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
- 연관 기능 ID · 소관 후보 · HOF-04, HOF-05

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · HOF-04, HOF-05
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. HOF-04는 승인 범위의 업체별 일부 성공·명시 거절·확인 대기·재승인을 구분하고 HOF-05는 인계 후 수정본 원문·시각·새 승인 처리를 다룬다.
- 추가·정정할 내용 · 고객사·요청·외부 참조, 견적/선정 유형·내용·버전, 계약 참조와 적법한 조회 주체를 대조해 이전 접수 근거와 정정본을 함께 추적한다.
- 추가로 정할 내용 · ERP별 항목 조회와 권한 거절 응답의 보장 범위를 실증한다.
- 기존 기능명세 위치 · HOF-04 · 업체별 접수 대조와 완료 (93행)
  HOF-05 · 인계 이후 수정 견적 접수 (95행)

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

### 검토-17 · 공개 정보·근거 및 탐색 한도

**PO 요구사항명세서**

- PO 요구사항 · 공개 근거의 유효 범위와 PR별 탐색 한도를 지키면서 확인된 업체 조건과 미확인 조건이 구분되는지 검수한다.
- 필수 수용 조건 · 병렬 수집·재개 중 한 업체 항목의 세부 상한과 PR 전체 한도를 각각 소진시켜 COM-10·SUP-05의 중단 범위를 확인한다. 전자에서는 해당 추가 호출만 멈추고 잔여 예산 내 평가는 계속된다. 전체 소진 뒤에는 동시 실행 한 자리가 비어도 추가 집행이 없고 부분 결과·미완료 사유가 남는다. SUP-06·NFR-D08에 따라 허용 출처·시점·모델/사업장 범위를 대조하며 공개 근거 미확인이 부적합이나 필수 조건 충족으로 바뀌지 않는지 본다.
- 미정 사항·작업 전제 · 수치로 상한 도달을 판정하려면 COM-10의 OPEN-34 한도 실험 결과가 필요하다.
- 기능명세 확정 전 확인 범위 · [운영] 배정된 실제 숫자에서 허용/중단이 발생하는 인수 기준
- 연관 기능 ID · 소관 후보 · SUP-02, SUP-03, SYS-06

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SUP-02, SUP-03, SYS-06
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SUP-02·03은 모델/사업장별 근거와 발췌·출처 충돌·미확인을 기록한다. SYS-06은 허용 도구·구조화 출력과 예산을 검사한다. SUP-03의 요청당 1~3개 표기는 초안이다.
- 추가·정정할 내용 · 자료 없음과 확인된 부적합을 구분한다. 병렬·재개가 공유하는 누적량과 해제 가능한 동시 점유를 다른 항목으로 계산하고 실험 전 수치를 고정하지 않는다.
- 추가로 정할 내용 · 자동·직접 요청별 대표 부하 및 비용으로 OPEN-34의 수치를 결정한다.
- 기존 기능명세 위치 · SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)
  SUP-03 · 메타데이터 수집 (56행)
  SYS-06 · 하네스 실행 상한·출력 검증 (16행)

### 검토-19 · ERP별 기능·결과 경계

**PO 요구사항명세서**

- PO 요구사항 · 도담과 VDF에서 동일한 구매 결과를 각 ERP의 실제 승인·접수 조건으로 검수하고 고객사 메일·신원 확인 결과도 각각 판정한다.
- 필수 수용 조건 · 같은 경쟁·계약 사례를 도담·VDF 각 환경에서 실행해 ERP-03·ERP-05·ERP-09·ERP-10의 승인과 업체·품목행별 최초 견적, 연결된 최종본, 별도 선정 근거가 실제로 재조회되는지 대조한다. 최초=최종이면 두 승인 이력과 한 견적의 외부 효과를 확인한다. 묶음 참조만 있거나 해당 기능 미지원·권한 거절·결과 불명인 유형은 대기 또는 미검증으로 기록하고 정상 무결과와 구별한다. 같은 사례에서 메일 회신·첨부·실제 발송 결과, IdP 신원 및 벤핏·ERP 현재 권한을 각각 확인한다.
- 미정 사항·작업 전제 · OPS-10의 고객사별 설계 전제와 OPS-09·COM-03의 실제 권한·결과 증빙을 대조한 범위에서만 환경별 검수를 판정한다.
- 기능명세 확정 전 확인 범위 · [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
  [연동] 해당 고객사에서 발송·미발송/결과 불명 또는 회신 원본을 입증하는 분기
  [연동] 해당 고객사에서 신원과 양쪽의 허용·거절 결과가 일치하는지 검수
- 연관 기능 ID · 소관 후보 · OPS-01, HOF-03, HOF-04, OPS-02

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · OPS-01, HOF-03, HOF-04, OPS-02
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. OPS-01은 이기종 ERP 공통 응답, HOF-03·04는 ERP별 전송과 승인 범위 대조, OPS-02는 ERP 종속 메일을 전제한다. HOF-03의 VDF 기등록 ID 전제도 현행과 다르다.
- 추가·정정할 내용 · 고객사별 식별자·현재 권한·선행 상태·유형별 내용과 실접수 참조를 매핑하고, 독립 메일·IdP의 결과를 별도로 기록한다. 모의 메일 응답은 실제 발송 증거로 사용하지 않는다.
- 추가로 정할 내용 · 가상 ERP 두 구현 및 고객사별 연동에서 저장·재조회와 권한 소실 시 처리, 메일 원본·실발송 계약을 실증한다.
- 기존 기능명세 위치 · OPS-01 · ERP 어댑터 등록·계약 변환 (97행)
  HOF-03 · ERP별 견적 전송 (91행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)
  OPS-02 · 메일 송수신 연동 계약 (99행)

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

### 검토-22 · 원본 보존과 시연·인수 기대

**PO 요구사항명세서**

- PO 요구사항 · 운영 인수자는 로컬 시연의 종료와 고객사별 외부 연동의 성공을 각각의 증거로 판정한다.
- 필수 수용 조건 · OPS-04의 DN30 로컬 시연에서 승인 견적 한 건의 QT를 확인한 뒤 동일 사례의 화면·저장·실행 기록을 OPS-03과 대조한다. 실제 도담·VDF별 최초·최종·선정 수신 및 부분 실패는 OPS-10의 품목행·업체별 외부 참조로, 독립 메일 수신·발송은 OPS-09의 실제 원본·발송 결과로 확인한다. QT 또는 모의 응답만 있는 범위는 실제 연동 미검증으로 기록한다.
- 미정 사항·작업 전제 · 실제 외부 연동의 판정에는 OPS-09·OPS-10의 고객사별 증거가 필요하다.
- 기능명세 확정 전 확인 범위 · [연동] 각 ERP에서 어떤 업체·행·유형이 실제로 수신됐는지 판정
  [연동] 해당 고객사에서 발송·미발송/결과 불명 또는 회신 원본을 입증하는 분기
- 연관 기능 ID · 소관 후보 · OPS-04, HOF-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · OPS-04, HOF-04
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. OPS-04는 시연·운영 계약 검증을 따로 기록하고 기대 상태·호출 수를 실제 기록과 대조한다. HOF-04는 ERP 항목별 접수 대조를 다룬다.
- 추가·정정할 내용 · DN30 로컬 fixture의 QT 종료, 실제 ERP 두 곳의 유형별 수신 및 부분 실패, 독립 메일의 모의·실제 결과에 별도의 입력·권한·승인 범위·증거를 연결한다.
- 추가로 정할 내용 · 가상 환경과 실제 환경별 접수/발송 기록을 확보한다.
- 기존 기능명세 위치 · OPS-04 · 시연·인수 검증 실행 (103행)
  HOF-04 · 업체별 접수 대조와 완료 (93행)
