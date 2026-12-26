# B 담당 작성지시서 · 업체 추천·견적요청·회신

**제출할 결과물**은 본인 담당 기능의 명세 초안 한 부다. 기존 기능 ID 17개를 기준으로 아래 PO 52행의 수용 조건을 추적한다. 담당자는 계약 또는 경쟁 경로를 구분할 수 있고, C는 어떤 업체·품목행의 어떤 자료를 검증할 수 있는지 알 수 있다.

**이미 초안을 작성한 경우** · 이전 지시서로 완성한 초안은 그대로 제출한다. 작성 중이면 같은 파일에서 남은 담당 기능만 마무리한다. 이전 배포본이나 초안 끝에 적힌 팀원 간 검토 배정은 이번 절차에서 제외한다.

**시작점** · 기존 초안은 아래 사례를 설명하는 절과 검수 사례부터 찾는다. 빈 분기만 보완한다. 처음 쓰는 경우에는 다음 순서로 작성한다. SUP-01로 시작한다. 계약 적용과 보류 기준은 PO SUP-12를 참조한다. 하나의 PR에서 두 행의 판정이 갈리는 사례로, 어느 행의 어떤 근거와 상태를 저장하고 어느 행만 다음 기능에 넘기는지 적는다.

[공유 PO 요구사항명세서](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401) · [기능명세 이관표](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431) · [기존 기능명세 v0.4](../../../sources/벤핏_기능_명세서_v0.4_공유용.xlsx)

## 담당 기능과 작성 범위

한 기능에는 본문 한 곳을 둔다. 화면·데이터·운영 조건은 그 동작을 소유한 기능에 연결한다. 아래 기능명은 구판의 위치를 찾기 위한 표기이며, 현재 동작은 PO 본문·수용 조건과 이관표의 추가·정정 열을 따른다.

| 단독 작성할 기능 ID | v0.4 기능명 | 기능명세 행 | 관련 PO 행 수(참조 포함) |
|---|---|---:|---:|
| DAT-01 | 공개 자료 배치 수집·검증 | 28 | 3 |
| DAT-02 | 공통 데이터 사내 미러링 | 30 | 7 |
| DAT-03 | 공통 품목·규격 정규화 | 32 | 7 |
| DAT-04 | 배포 데이터 이용조건 확인 | 34 | 4 |
| SUP-01 | 후보 업체 추출 | 52 | 7 |
| SUP-02 | 제외 조건·코드 판정·1차 판정 | 54 | 10 |
| SUP-03 | 메타데이터 수집 | 56 | 6 |
| SUP-04 | 재판정·추천과 RFQ 대상 저장 | 58 | 6 |
| SUP-05 | 업체별 갱신 선점과 관측 공개 | 60 | 6 |
| SUP-06 | 추가 조건 재추천과 근거 추가 요청 | 62 | 4 |
| RFQ-01 | 업체별 RFQ 초안 생성·수정 | 64 | 8 |
| RFQ-02 | 초안 승인·철회·메일 발송 | 66 | 8 |
| RFQ-03 | 업체별 발송 결과 확인 | 68 | 4 |
| RFQ-04 | ERP 회신 조회·매칭 | 70 | 6 |
| RFQ-05 | 독촉 초안 유지·발송 전 조회 | 72 | 4 |
| RFQ-06 | 회신 마감과 지연 견적 | 74 | 4 |
| OPS-02 | 메일 송수신 연동 계약 | 99 | 6 |

## 다른 담당자의 산출물을 기다리지 않고 시작하는 방법

아래 입력·출력은 기능 초안 작성에 사용하는 업무 조건이다. 예시값으로 정상·보류·실패 사례를 작성한다. 상대의 API 필드명·상태 코드가 정해져야 하는 부분은 논리적 의미와 확인할 항목을 적어 두고 통합 시 대조한다.

| 접점 | 접점 설명 주작성자 | 작성에 사용할 입력·출력·보류 조건 | PO 근거 |
|---|:---:|---|---|
| 등록 완료 및 중복 통지 | A | A가 등록을 확인한 고객사·PR·품목행·버전을 전달한다. B는 품목행별 계약 확인부터 시작한다. 동일 사건 재전달 시 기존 실행을 사용한다. | PR-10, COM-02, COM-06, SUP-12 |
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

**결정 대기 사항** · SUP-01의 1차 후보 규모와 SUP-08의 신규 후보 정의는 미정이다. SUP-07의 추천 수와 근거는 현재 검수 기준이다. OPEN-34의 수치는 C의 공통 한도 명세에 연결하고, B는 수치가 주어졌을 때 탐색을 중단하는 범위와 잔여 업무를 쓴다. 미정인 분기는 두 선택이 실제 결과를 어떻게 바꾸는지 표시하고, 그 앞뒤의 확정 동작은 작성한다.

**완료 확인**

- 아래 주담당 행마다 그 수용 조건을 다룬 본인 기능과 검수 사례를 찾을 수 있다. 운영 설계 및 PO의 검토 항목은 관련 기능의 검수 사례로 연결한다.
- 소관 후보 행을 검토해 기존 기능 확장 위치를 적는다. 기존 기능에 맞지 않으면 필요한 추가 기능과 근거를 제안으로 표시한다.
- 다음 사례를 본인의 명세만으로 설명할 수 있다.

1. 10개 요청에 유효 계약이 6개만 충족한다 → 해당 행을 보류한다. 자동 분할·잔량 RFQ는 시작하지 않는다.
2. 전량 충족 계약을 담당자가 선택한다 → 해당 행의 RFQ를 생략하고 선택한 계약과 근거를 C에 전달한다.
3. A사 회신의 첨부가 차단되고 B사 견적은 정상이다 → A사 회신 도착과 첨부 차단을 구분해 표시하고 B사의 견적만 검증으로 전달한다.

## 담당자가 다음 단계로 넘길 설계 근거

**논리 ERD** · 한 RFQ가 속하는 PR 품목행, 업체별 발송·회신·독촉, 계약 근거·담당자 의사, 메일함·메시지·첨부의 귀속 관계를 그린다. 중앙 업체·관측과 고객사 전용 평가·메일 기록의 경계를 표시한다.

**API·비기능** · A의 등록 사건을 받은 행별 계약 조회, RFQ 대상 확정·승인본 발송, 독립 메일 수신, C로의 견적 원본 전달을 나눈다. 일부 수량만 계약으로 충족되거나 한 업체의 첨부가 격리된 사례에서 보류 범위·재전달 키·현재 권한과 C가 받는 결과를 적는다.

**WBS 인계** · 계약 분기와 추천, 업체별 발송·결과 대사, 회신 귀속과 첨부 검증을 나눈다. 미발송 초안과 기발송 이력을 함께 둔 뒤 A의 변경 통지, C의 추출 입력까지 검수할 수 있게 선행 작업·완료 증거를 적는다.

[DB v4.4 목표 명세](../../../sources/벤핏_DB_통합_명세_v4.4.md) · [공통 작성 지시문](../../../prompts/기능명세_작성.md)

**예외 처리 검수** · 업체 A의 회신은 도착했지만 첨부가 격리되고 업체 B의 자료는 사용 가능할 때를 다룬다. 회신 수신 상태와 첨부 사용 상태를 따로 기록하고 C에 전달할 범위, A 자료의 재확인 조건과 중복 회신 처리 결과를 표시한다. 기존 초안에서 이 조건을 다룬 경우 해당 절과 검수 사례를 인용한다.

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
| [DAT-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B14) | 공통 업체 데이터 최신화 | DAT-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D14:G14) |
| [DAT-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B15) | 공통 업체 데이터 검증 | DAT-01, DAT-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D15:G15) |
| [DAT-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B16) | 공통 업체 데이터 사내 동기화 | DAT-02, DAT-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D16:G16) |
| [DAT-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B17) | 공통 업체 데이터 갱신·동기화 장애 대응 | DAT-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D17:G17) |
| [DAT-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B18) | 기업 간 품목 용어 대응 및 규격 정규화 | DAT-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D18:G18) |
| [DAT-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B19) | 서비스 대상 업체 관리 | SUP-02 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D19:G19) |
| [DAT-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B20) | 동기화 데이터 무결성 검증 | DAT-02 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D20:G20) |
| [SUP-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B36) | 후보 업체 및 거래 실적 조회 | SUP-01, SUP-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D36:G36) |
| [SUP-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B37) | 기본 적격성 확인 | SUP-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D37:G37) |
| [SUP-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B38) | 품목 적합성 판단 | DAT-03, SUP-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D38:G38) |
| [SUP-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B39) | 실패·후보 없음·미확인 구분 | SUP-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D39:G39) |
| [SUP-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B40) | 부족한 평가 근거 수집 | SUP-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D40:G40) |
| [SUP-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B41) | 평가 근거와 적용 범위 관리 | SUP-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D41:G41) |
| [SUP-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B42) | 근거 기반 RFQ 대상 업체 추천 | SUP-04, SUP-06 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D42:G42) |
| [SUP-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B43) | 추가 후보 탐색 | SUP-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D43:G43) |
| [SUP-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B44) | RFQ 대상 선택 및 변경 | SUP-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D44:G44) |
| [SUP-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B45) | 업체 메타데이터 갱신과 재사용 | SUP-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D45:G45) |
| [SUP-11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B46) | 추가 조건 재추천 및 근거 추가 요청 | SUP-06 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D46:G46) |
| [SUP-12](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B47) | 기존 거래 및 계약 확인과 구매 절차 분기 | SUP-01 | HOF-03(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D47:G47) |
| [SUP-13](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B48) | 구매요청별 업체 평가 | SUP-02, SUP-04 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D48:G48) |
| [RFQ-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B49) | 업체별 RFQ 초안 작성 | RFQ-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D49:G49) |
| [RFQ-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B50) | RFQ 초안 변경과 재승인 | RFQ-01 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D50:G50) |
| [RFQ-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B51) | 업체별 RFQ 승인 및 발송 | RFQ-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D51:G51) |
| [RFQ-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B52) | 발송 거절과 승인 철회 | RFQ-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D52:G52) |
| [RFQ-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B53) | 부분 발송 실패와 응답 유실 | RFQ-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D53:G53) |
| [RFQ-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B54) | 업체 회신 원본 보존 및 연결 | RFQ-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D54:G54) |
| [RFQ-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B55) | 수신 확인 및 모호한 회신 연결 처리 | RFQ-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D55:G55) |
| [RFQ-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B56) | 회신 중복 처리 및 수정 견적 구분 | RFQ-04 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D56:G56) |
| [RFQ-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B57) | 일일 회신 확인과 독촉 초안 | RFQ-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D57:G57) |
| [RFQ-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B58) | 독촉 직전 회신 재확인 | RFQ-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D58:G58) |
| [RFQ-11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B59) | 회신 마감 및 기한 후 회신 처리 | RFQ-06 | HOF-05(C) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D59:G59) |
| [RFQ-12](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B60) | 발송 이후 RFQ 변경·취소 대응 | RFQ-01, RFQ-02 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D60:G60) |
| [TMP-11D-UI-D-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B93) | 업체 근거 확인과 RFQ 대상 선택 | SUP-04, SUP-06 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D93:G93) |
| [TMP-11D-UI-D-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B94) | 업체별 메일 검토와 승인 | RFQ-01, RFQ-02, RFQ-05 | QTE-05(C) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D94:G94) |
| [DB-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B101) | 업체 증빙과 적용 범위 | SUP-02, SUP-05 | OPS-03(A) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D101:G101) |
| [DB-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B102) | PR 품목행의 평가 기록 | SUP-01, SUP-02, SUP-04, SUP-06 | OPS-03(A) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D102:G102) |
| [DB-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B103) | 고객사별 추가 메타데이터 정의 및 관리 | DAT-02, SUP-03, SUP-05 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D103:G103) |
| [DB-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B104) | RFQ별 업체 상태 | RFQ-01, RFQ-03, RFQ-06, OPS-02 | OPS-03(A) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D104:G104) |
| [DB-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B105) | 메일 원본과 회신 식별 | RFQ-04, OPS-02 | OPS-03(A) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D105:G105) |
| [NFR-D08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B116) | 데이터·법률 근거 이용조건 | DAT-04 | QTE-04(C) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D116:G116) |
| [OPS-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B127) | ERP 거래 실적 조회 계약 | SUP-01 | OPS-01(C) | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D127:G127) |
| [OPS-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B128) | 메일 연동 계약 | RFQ-02, RFQ-04, OPS-02 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D128:G128) |
| [OPS-12](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B131) | 추천과 탐색 결과 계약 | SUP-02, SUP-03 | — | [기존 연결](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D131:G131) |
| [OD-N01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B133) | 공통 데이터 갱신·동기화·장애 복구 | DAT-01, DAT-02, DAT-04 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D133:G133) |
| [검토-05](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B143) | 계약 분기·거래 실적 | SUP-01 | HOF-01(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D143:G143) |
| [검토-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B144) | 등록 후 변경·삭제 | RFQ-01, RFQ-02 | SYS-05(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D144:G144) |
| [검토-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B146) | 승인된 메일 발송 | RFQ-01, RFQ-02 | QTE-05(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D146:G146) |
| [검토-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B147) | 메일 원본·귀속·중복 | RFQ-04 | QTE-01(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D147:G147) |
| [검토-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B148) | 독촉·기한 후 회신 | RFQ-05, RFQ-06 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D148:G148) |
| [검토-15](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B153) | 공통 동기화·배포 권리 | DAT-02, DAT-04 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D153:G153) |
| [검토-17](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B155) | 공개 정보·근거 및 탐색 한도 | SUP-02, SUP-03 | SYS-06(C) | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D155:G155) |
| [검토-21](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B159) | 공개 정보 이용·업체 적격성 | SUP-02, SUP-04 | — | [소관 후보](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121431&range=D159:G159) |

## 타 담당 요구사항에서 받아 쓰는 조건

아래 행의 원 규칙은 주담당자가 관리한다. 링크에서 수용 조건을 읽고 오른쪽에 적힌 본인 기능의 입력 또는 결과에 반영한다.

| 참조 PO ID | 요구사항명 | 원 규칙 담당 | 본인 기능 |
|---|---|:---:|---|
| [COM-06](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B8) | 동일 업무의 중복 실행 방지 | A | SUP-05 |
| [COM-07](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B9) | 일부 업무 실패와 재개 | C | SUP-05 |
| [COM-08](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B10) | 외부 처리 결과 확인 | C | RFQ-03 |
| [COM-09](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B11) | 승인 내용과 실제 실행의 일치 | C | RFQ-02 |
| [PR-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B21) | 구매요청 조건 추출 및 확인 | A | DAT-03 |
| [PR-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B22) | ERP 품목 식별 | A | DAT-03 |
| [PR-12](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B30) | 등록 이후 구매요청 변경·삭제 대응 | A | RFQ-01 |
| [QTE-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B63) | 최신 견적 확인 | C | DAT-03 |
| [ERP-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B72) | 미회신·미확인 상태 확인 | C | RFQ-06 |
| [TMP-10-OPEN22-D-02](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B83) | 과거 세션 조건 검색 및 목록 조회 | A | DAT-03 |
| [TMP-10-OPEN22-D-03](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B84) | 과거 세션 상세 및 관련 업무 기록 조회 | A | OPS-02 |
| [DB-10](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B108) | 외부 실행 결과 연결 | C | RFQ-03 |
| [NFR-D11](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B119) | 복원 후 업무 이력과 재개 | A | DAT-02 |
| [OPS-01](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B120) | 운영 ERP·메일 연동 계약 | C | OPS-02 |
| [OD-N04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B136) | 모델 장애·수집 한도 및 부분 결과 | C | SUP-03 |
| [검토-04](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B142) | 등록 사건·후속 전달 | A | SUP-01 |
| [검토-19](https://docs.google.com/spreadsheets/d/1ALc8HiKFNow_0Q7YTJdQffxBDl3y49m6deFJFJHUGHE/edit#gid=26121401&range=B157) | ERP별 기능·결과 경계 | C | OPS-02 |

## 담당 범위 원문 사본

2026-12-15 조회한 공유 두 탭의 같은 ID를 짝지었다. 주담당과 타 담당 참조 행을 모두 수록했다. 셀 메모의 결정 원문과 이후 변경은 해당 공유 시트에서 확인한다.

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

### DAT-01 · 공통 업체 데이터 최신화

**PO 요구사항명세서**

- PO 요구사항 · 중앙 벤핏은 공통 업체 정보를 최신 상태로 유지한다. 매일 항목별 재확인 주기가 도래한 정보를 수집하고 검증한 뒤 반영한다.
- 필수 수용 조건 · 반영한 정보에는 출처와 정보 기준 시점이 남는다. 재확인 예정일과 실제 정보의 유효기간을 구별한다. 이 중앙 갱신으로 개별 구매요청의 업체 평가가 생성되지 않는다.
- 연관 기능 ID · DAT-01

**기능명세 이관**

- 연관 기능 ID · DAT-01
- 기존 기능명세 v0.4에 있는 내용 · DAT-01은 매일 설정 시각에 공개 자료를 수집하고, 출처·기준 시점·버전 및 실패 범위를 기록하며 PR 평가와 구분한다.
- 추가·정정할 내용 · DAT-01에 당일 재확인 대상 선별과 실제 유효기간·재확인 예정일의 구분을 반영한다.
- 추가로 정할 내용 · 항목별 주기와 실행 시각을 설정하는 방법을 정한다.
  OPEN-02의 기본 메타데이터 52종 가운데 초안 상태였던 5종의 활성화 여부를 최신 개발 데이터와 대조한다.
- 기존 기능명세 위치 · DAT-01 · 공개 자료 배치 수집·검증 (28행)
- 기존 추적표 행 · 16

### DAT-02 · 공통 업체 데이터 검증

**PO 요구사항명세서**

- PO 요구사항 · 중앙 벤핏은 수집한 정보가 어느 업체와 품목에 해당하는지, 출처와 뒷받침하는 자료가 무엇인지, 이미 수집한 정보인지 검증한다.
- 필수 수용 조건 · 업체·품목별로 검증 결과와 근거, 정보가 적용되는 기준일과 실제 확인 시각을 확인할 수 있다. 귀속이 불분명한 자료는 특정 업체의 확인된 정보로 반영하지 않는다.
- 연관 기능 ID · DAT-01, DAT-03

**기능명세 이관**

- 연관 기능 ID · DAT-01, DAT-03
- 기존 기능명세 v0.4에 있는 내용 · DAT-01은 출처·기준 시점과 업체·품목 연결, 중복 검증을 다룬다. DAT-03은 품목 원문과 규격·대응 근거를 보존한다.
- 추가·정정할 내용 · 중앙 수집 검증에 업체 귀속의 근거·미확인 상태와 정보 기준일·확인 시각을 각각 기록하도록 명시한다.
- 기존 기능명세 위치 · DAT-01 · 공개 자료 배치 수집·검증 (28행)
  DAT-03 · 공통 품목·규격 정규화 (32행)
- 기존 추적표 행 · 17

### DAT-03 · 공통 업체 데이터 사내 동기화

**PO 요구사항명세서**

- PO 요구사항 · 최초 설치 때 사내 벤핏에 배포가 허용된 공통 업체 데이터와 현재 추천에 활용할 수 있는 관측값의 근거 원문을 동기화한다. 이후에는 매일 변경분을 반영한다.
- 필수 수용 조건 · 변경·폐기·삭제된 중앙 자료는 사내 공통 데이터에도 반영한다. 고객사 자체 수집 정보와 기존 업무 판단에 쓰인 원문 및 그 참조 관계는 보존한다. 배포권이 확인되지 않은 자료는 배포를 보류하고, 재배포가 금지된 자료는 배포에서 제외한다.
- 미정 사항·작업 전제 · 원문 보존 기간·폐기 조건(OPEN-03), 중앙 내부 수집 로그 포함 여부(OPEN-04)와 출처별 원문 이용·재배포 권리 확인이 남아 있다.
- 기능명세 확정 전 확인 범위 · [운영] 각 출처의 동기화 가능 원문과 폐기 후 허용되는 원문·참조. 권리 미확인은 배포 보류로 작성한다.
  [제품] 동기화 묶음의 중앙 내부 로그 포함 범위.
- 연관 기능 ID · DAT-02, DAT-04

**기능명세 이관**

- 연관 기능 ID · DAT-02, DAT-04
- 기존 기능명세 v0.4에 있는 내용 · DAT-02는 일일 변경분의 서명·전송, 중앙 삭제 반영, 사내 관측 보존을 기술한다. DAT-04는 출처별 재배포 허용·금지·미확인 처리를 구별한다. DAT-02의 배포 범위에서는 원문이 제외돼 있다.
- 추가·정정할 내용 · 최초 동기화와 재배포가 허용된 실제 원문의 반영, 과거 업무 근거의 고객사 내부 참조 보존을 추가한다.
- 추가로 정할 내용 · 변경분과 근거 원문의 연결·중복 식별, 출처별 배포권 확인 방식을 정한다.
  OPEN-15의 중앙 데이터 폐기와 과거 업무 참조 보존의 구현 방식은 후속 DB 설계에서 확인한다.
- 기존 기능명세 위치 · DAT-02 · 공통 데이터 사내 미러링 (30행)
  DAT-04 · 배포 데이터 이용조건 확인 (34행)
- 기존 추적표 행 · 18

### DAT-04 · 공통 업체 데이터 갱신·동기화 장애 대응

**PO 요구사항명세서**

- PO 요구사항 · 중앙 갱신이나 사내 동기화가 실패해도 사내 벤핏은 마지막으로 정상 반영한 데이터로 조회를 계속 제공한다. 사용자는 마지막 성공 시각과 이후 갱신 실패 여부를 확인할 수 있다.
- 필수 수용 조건 · COM-07에 따라 실패한 범위만 다시 처리한다. 사용자에게 정상 반영 범위·마지막 성공 시각과 갱신에 실패한 범위·사유를 구분해 보여 준다. 재처리 중에도 마지막 정상 자료는 조회할 수 있고 이전 값을 새로 확인한 값으로 표시하지 않는다.
- 연관 기능 ID · DAT-02

**기능명세 이관**

- 연관 기능 ID · DAT-02
- 기존 기능명세 v0.4에 있는 내용 · DAT-02는 서명 불일치, 부분 실패, 중앙 중단 시 마지막 반영본과 실패 범위를 보존하고 실패 범위만 재처리한다.
- 추가·정정할 내용 · 사내 동기화와 중앙 갱신 실패 각각의 원인·마지막 성공 시각·조회 시 최신화 상태 표시를 연결한다.
- 기존 기능명세 위치 · DAT-02 · 공통 데이터 사내 미러링 (30행)
- 기존 추적표 행 · 19

### DAT-05 · 기업 간 품목 용어 대응 및 규격 정규화

**PO 요구사항명세서**

- PO 요구사항 · 벤핏은 기업마다 다른 품목명과 규격 표현을 대응시켜 업체 탐색, 품목 적합성 판단과 견적 비교에 활용한다. 고객사와 공급업체의 원본 품목명·규격은 보존한다.
- 필수 수용 조건 · PR 등록에서는 고객사 품목을 공통 표준 개념으로 바꾸지 않는다. 이미 확인한 고객사 자재코드와 사내 대응 관계는 해당 고객사에서만 재사용한다. 용어 매핑 누락만으로 검색 후보를 제외하지 않는다. 검색 단서·모호한 별칭만으로 값을 확정하지 않고, 표준 개념이 같아도 모델·규격이 다르면 같은 제품으로 판정하지 않는다.
- 설명용 예시 · ‘커플링’이 여러 품목의 별칭이라면 문맥을 확인한다. 공급업체 용어가 사전에 없더라도 취급 품목 검색 대상에는 남는다.
- 미정 사항·작업 전제 · 고객사 별칭 관리 기능(OPEN-06), 별도 ERP 품목 대응표(OPEN-07), 기업 간 직접 용어 매핑(OPEN-08)의 채택 여부는 미정이다.
- 기능명세 확정 전 확인 범위 · [제품] 그 기능의 지원 범위와 화면·검수. 미매핑 후보 유지와 고객사 내 확인된 대응 재사용은 작성 가능하다.
- 연관 기능 ID · DAT-03

**기능명세 이관**

- 연관 기능 ID · DAT-03
- 기존 기능명세 v0.4에 있는 내용 · DAT-03은 공통 용어집, 원문·적용 버전, 별칭 질문·미매핑 후보 유지·규격 검증 및 고객사 범위 재사용을 기술한다. 요청부터 같은 정규화 기능을 쓰고 별도 사내 대응표를 사용한다고 적었다.
- 추가·정정할 내용 · PR 등록의 공통 개념 변환을 제거하고, 검색·적합성·견적에서 확정 대응과 검색 단서를 구별한다. 사내 대응표는 확정 설계에서 분리한다.
- 추가로 정할 내용 · 규격 축·모델별 비교 방법 및 미결 매핑 방식의 후속 설계를 정한다.
- 기존 기능명세 위치 · DAT-03 · 공통 품목·규격 정규화 (32행)
- 기존 추적표 행 · 20

### DAT-06 · 서비스 대상 업체 관리

**PO 요구사항명세서**

- PO 요구사항 · 유효한 사업자등록번호가 있고 국세청에서 영업 중임을 확인한 업체를 서비스 대상으로 한다. 추천 직전에 영업 상태를 재확인한다.
- 필수 수용 조건 · 국세청 조회 결과의 ‘계속사업자’를 영업 중으로 본다. 사업자번호가 유효하지 않거나 영업 상태가 휴·폐업 또는 미확인이면 이번 평가·추천에서 해당 업체를 제외한다. 재확인 실패 때 과거 계속사업자 값을 현재 값으로 쓰지 않는다. 기존 정보와 확인 이력은 보존하고 실제 휴·폐업과 조회 실패 사유를 구분한다. 고객사별 ERP 거래 가능 여부는 SUP-02에서 별도로 판정한다.
- 미정 사항·작업 전제 · 추천 직전의 국세청 영업 상태 확인을 매번 직접 실시간 호출하고 코드로 제외하는 방식까지 필수로 검수할지는 팀 미정이다.
- 기능명세 확정 전 확인 범위 · [제품] 국세청 확인 수단을 특정하는 합격 조건. 과거 값 대체 금지·현재 확인 실패 제외는 확정 가능하다.
- 연관 기능 ID · 소관 후보 · SUP-02

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SUP-02
- 기존 기능명세 v0.4에 있는 내용 · 매핑 대기. 관련 기능 후보 SUP-02는 사업자 상태 미확인과 휴·폐업 제외, 기존 자료 보존을 기술하지만 외부 제재까지 제외 사유로 든다.
- 추가·정정할 내용 · SUP-02 관련 검토에서 유효 번호·추천 직전 영업 상태와 확인 이력, 실패 사유를 구별하고 독립적인 외부 제재 판정을 제거한다.
- 추가로 정할 내용 · 국세청 확인 결과·확인 시점의 증빙 방식을 정한다.
- 기존 기능명세 위치 · SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)

### DAT-07 · 동기화 데이터 무결성 검증

**PO 요구사항명세서**

- PO 요구사항 · 사내 벤핏은 중앙에서 받은 데이터의 출처가 확인되고 전달 과정에서 내용이 훼손되지 않았는지 검증한 뒤 반영한다.
- 필수 수용 조건 · 출처 또는 무결성 검증에 실패한 전달분은 반영하지 않고 마지막 정상 반영본을 계속 사용한다. 검증을 통과한 데이터만 사내 공통 데이터에 반영할 수 있다.
- 연관 기능 ID · 소관 후보 · DAT-02

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · DAT-02
- 기존 기능명세 v0.4에 있는 내용 · 매핑 대기. 관련 기능 후보 DAT-02는 배포 묶음 서명·배포 권한 확인과 서명 불일치 때 반영 차단·마지막 성공분 보존을 기술한다.
- 추가·정정할 내용 · 기능 추적 대상에 DAT-07의 출처·무결성 검증과 반영 차단을 연결한다.
- 추가로 정할 내용 · 검증 단위와 오류 근거를 기록하는 방식을 정한다.
- 기존 기능명세 위치 · DAT-02 · 공통 데이터 사내 미러링 (30행)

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

### SUP-01 · 후보 업체 및 거래 실적 조회

**PO 요구사항명세서**

- PO 요구사항 · 견적요청이 필요한 품목행마다 ERP 거래 실적과 사내 공통 업체 데이터에서 관련 후보를 찾는다. 평가 대상으로 삼은 업체는 SUP-02에 따라 기본 적격성을 확인하고 통과한 업체를 평가한다.
- 필수 수용 조건 · 업체 탐색에 DAT-05의 용어 대응 기준을 적용한다. 동일한 업체 ID로 확인된 경우만 한 곳으로 집계하고 사업장·출처별 근거와 거래 실적은 유지한다. 같은 고객사·PR·요청 조건의 유효한 실행 결과는 재사용한다.
- 미정 사항·작업 전제 · 1차 후보 상한, 평가 대상 규모와 LLM에 전달할 정보량은 팀 미정이다.
- 기능명세 확정 전 확인 범위 · [제품] 1차 후보·평가 규모의 고정 상한과 전수 처리 합격 기준
- 연관 기능 ID · SUP-01, SUP-05

**기능명세 이관**

- 연관 기능 ID · SUP-01, SUP-05
- 기존 기능명세 v0.4에 있는 내용 · SUP-01의 구판은 고정 상한 없는 후보 추출을 명시하고 SUP-05는 기존 실행을 재사용한다.
- 추가·정정할 내용 · 후보 추출과 LLM 입력량을 분리해 설계하고 업체 ID가 확인된 근거의 합산 조건을 반영한다.
- 추가로 정할 내용 · 추출 상한과 모델에 전달할 양의 비용·품질 영향을 측정한다.
- 기존 기능명세 위치 · SUP-01 · 후보 업체 추출 (52행)
  SUP-05 · 업체별 갱신 선점과 관측 공개 (60행)
- 기존 추적표 행 · 37

### SUP-02 · 기본 적격성 확인

**PO 요구사항명세서**

- PO 요구사항 · DAT-06의 국세청 영업 상태 기준을 충족하고 해당 구매 업무에 ERP 거래 제한이 없는 업체만 평가·추천한다. 두 조회 결과와 근거를 구별해 보존한다.
- 필수 수용 조건 · ERP 미등록만으로는 제외하지 않는다. 거래 제한, 미등록, 조회 장애와 DAT-06에 따른 영업 상태 확인 결과를 구별하고 기존 정보를 보존한다. 12월 13일 사용자 작업 기준에 따라 ERP 조회에 실패한 업체만 제한적으로 재조회한다. 끝내 미확인이면 이번 추천에서 그 업체를 제외하고 다른 적격 업체로 계속한다. 구매 담당자에게 장애와 제외 범위를 알리고, 남은 적격 업체가 없으면 사유를 알린다.
- 미정 사항·작업 전제 · ERP 재시도 횟수·간격은 연동 설정에서 정한다. 국세청 직접 재조회 및 코드 제외 방식의 기술 검수 여부는 DAT-06의 팀 확인 사항이다.
- 연관 기능 ID · SUP-02

**기능명세 이관**

- 연관 기능 ID · SUP-02
- 기존 기능명세 v0.4에 있는 내용 · SUP-02에는 휴·폐업·상태 미확인·ERP 제한 업체의 제외 및 정보 보존이 있다.
- 추가·정정할 내용 · 국세청의 계속사업자 상태와 사용자 표현 ‘영업 중’을 대응하고 ERP 미등록과 조회 실패 처리·통지를 반영한다. v0.4의 제재 여부가 독립 제외 조건으로 작동하지 않도록 DEC-015와 대조해 정정한다.
- 추가로 정할 내용 · 재시도 횟수·간격 및 매회 직접 조회·코드 제외를 기술 검수할지 확인한다.
- 기존 기능명세 위치 · SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)
- 기존 추적표 행 · 38

### SUP-03 · 품목 적합성 판단

**PO 요구사항명세서**

- PO 요구사항 · 요청한 품목과 규격을 공급할 수 있는지 업체의 실제 제품·사업장 근거로 판단한다.
- 필수 수용 조건 · 품목코드·호칭 규격·소재는 같은 모델, 필수 인증은 대상·범위·유효기간, 필수 공정과 소재는 해당 사업장 근거로 확인한다. 서로 다른 모델·사업장의 자료를 합쳐 충족으로 판정하지 않는다. 표준 품목 개념으로 제품을 식별할 때는 DAT-05를 따른다.
- 연관 기능 ID · DAT-03, SUP-02

**기능명세 이관**

- 연관 기능 ID · DAT-03, SUP-02
- 기존 기능명세 v0.4에 있는 내용 · DAT-03은 표기·규격 정규화, SUP-02는 정형·비정형 근거의 적합성 판정을 다룬다.
- 추가·정정할 내용 · 모델·사업장별 근거를 검증할 기준과 상충 증거 처리를 작성한다.
- 기존 기능명세 위치 · DAT-03 · 공통 품목·규격 정규화 (32행)
  SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)
- 기존 추적표 행 · 39

### SUP-04 · 실패·후보 없음·미확인 구분

**PO 요구사항명세서**

- PO 요구사항 · 담당자는 후보 없음, 조회 실패, 필수 근거 미확인을 구별하고 그 사유를 확인할 수 있다. 구매 조건이 모호하면 요청자에게 확인한다.
- 필수 수용 조건 · COM-07에 따라 확보한 자료를 보존하고 실패한 조회만 재시도한다. ERP 거래 상태 조회 장애는 SUP-02, 계약 조회·적용 여부 불명은 SUP-12의 결과로 표시한다.
- 연관 기능 ID · SUP-02

**기능명세 이관**

- 연관 기능 ID · SUP-02
- 기존 기능명세 v0.4에 있는 내용 · 기능 SUP-02는 제외 조건과 미확인 판정을 다룬다.
- 추가·정정할 내용 · 빈 후보·접근 실패·거래 상태 미확인·계약 미확인의 다음 조치를 구분한다.
- 기존 기능명세 위치 · SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)
- 기존 추적표 행 · 40

### SUP-05 · 부족한 평가 근거 수집

**PO 요구사항명세서**

- PO 요구사항 · 평가에 필요한 기존 근거는 SUP-10의 유효성·적용 범위 기준으로 재사용하고, 없거나 재확인이 필요한 업체·항목만 조사한다.
- 필수 수용 조건 · 기본 항목, 고객사 추가 항목, PR별 추가 조건에 대해 허용된 출처와 항목별 수집·검증 기준을 적용한다. 고객사 요청 정보에는 COM-11의 고객사 사내 보존 기준을 적용한다. 사전 정책 안의 백그라운드 수집은 개별 승인 없이 진행하고, 담당자 요청 수집은 권한을 확인해 허용 범위 안에서만 한도를 조정한다. COM-10에 따라 한도에 이른 범위의 수집을 멈추고 확보한 평가 근거·미확인 사유와 계속 평가할 수 있는 범위를 제시한다. 미확인 조건은 SUP-13의 항목별 판정에 반영한다.
- 미정 사항·작업 전제 · 구체적 자원 한도(OPEN-34)와 PR별 추가 항목 수는 COM-10에서 추적한다. 고객사 자체 설정 화면의 범위는 DB-05를 따른다.
- 기능명세 확정 전 확인 범위 · [운영] 실제 운영 수치와 그 수치로 판정하는 정량 검수
  [제품] 사용자가 PR에 추가 항목을 등록할 수 있는 최대 수
- 연관 기능 ID · SUP-03

**기능명세 이관**

- 연관 기능 ID · SUP-03
- 기존 기능명세 v0.4에 있는 내용 · SUP-03은 웹 수집·근거 재사용과 요청별 1~3개를 명시한다.
- 추가·정정할 내용 · 고정 수치 대신 한도별 영향, 고객사별 보관 및 허용 출처·검증 기준을 구체화한다.
- 추가로 정할 내용 · 대표 부하·비용 실험으로 수치를 정한다.
- 기존 기능명세 위치 · SUP-03 · 메타데이터 수집 (56행)
- 기존 추적표 행 · 41

### SUP-06 · 평가 근거와 적용 범위 관리

**PO 요구사항명세서**

- PO 요구사항 · 평가 근거는 어느 업체·항목·제품·사업장에 언제 적용할 수 있는지와 함께 보존한다. 확인할 수 없는 내용에는 사유를 표시한다.
- 필수 수용 조건 · 값·출처·원문 위치·정보 기준일·확인 시각·적용 범위·확인 상태를 추적한다. 미시도·탐색 결과 없음·접근 불가·판단 모호·탐색 오류, 자료 충돌과 한도 도달을 구분한다. 추정이나 미확인을 확정값으로 쓰지 않는다.
- 연관 기능 ID · SUP-03

**기능명세 이관**

- 연관 기능 ID · SUP-03
- 기존 기능명세 v0.4에 있는 내용 · SUP-03은 값·출처·발췌·시점·적용 범위와 미확인 사유를 저장한다.
- 추가·정정할 내용 · 제품·사업장 범위와 근거 충돌·접근 불가 등 사유의 표현 방식을 연결한다.
- 기존 기능명세 위치 · SUP-03 · 메타데이터 수집 (56행)
- 기존 추적표 행 · 42

### SUP-07 · 근거 기반 RFQ 대상 업체 추천

**PO 요구사항명세서**

- PO 요구사항 · 품목행별로 SUP-02·SUP-13의 적격·필수 조건을 충족한 기존 거래처와 신규 업체를 함께 검토한다. 12월 14일 사용자 검수 기준에 따라 RFQ 전 추천은 이 중 최대 5곳과 그 근거를 제시한다.
- 필수 수용 조건 · 적격 업체가 상한보다 적으면 해당 업체만, 없으면 사유를 알린다. 추천 업체만 표시하며 기존 거래 여부·항목별 판정·출처·기준 시점을 제공한다. 일반 정보 미확인은 SUP-13의 판정을 따른다. 현재 단가·납기·공급 가능 수량은 RFQ에서 확인한다. 적격 업체가 부족하면 담당자는 SUP-11의 추가 조사·평가를 요청할 수 있다.
- 미정 사항·작업 전제 · 상한을 초과한 동등한 적격 후보 중 어느 업체를 고를지는 추천 설계에서 정한다. 12월 14일 사용자가 지정한 검수 범위는 추천 수와 근거다.
- 연관 기능 ID · SUP-04, SUP-06

**기능명세 이관**

- 연관 기능 ID · SUP-04, SUP-06
- 기존 기능명세 v0.4에 있는 내용 · SUP-04의 구판은 기존 거래처 밖에서 5곳을 추천하고 기존 거래처 목록을 별도 표시한다. SUP-06은 재추천을 다룬다.
- 추가·정정할 내용 · 거래처를 합쳐 품목행당 최대 5곳을 추천하도록 정정한다.
- 추가로 정할 내용 · 동률의 구체 선택 방식은 추천 설계에서 정한다.
- 기존 기능명세 위치 · SUP-04 · 재판정·추천과 RFQ 대상 저장 (58행)
  SUP-06 · 추가 조건 재추천과 근거 추가 요청 (62행)
- 기존 추적표 행 · 43

### SUP-08 · 추가 후보 탐색

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자가 신규 후보를 요청하면 해당 PR의 조건과 근거로 공통 업체 데이터에서 추가 후보를 탐색한다.
- 필수 수용 조건 · 추가 탐색 결과도 SUP-02·SUP-13의 기본 적격성 및 품목행별 항목 판정과 SUP-07의 추천 기준을 적용한다. 담당자는 새로 찾은 후보에 대한 판정과 근거를 확인할 수 있다.
- 미정 사항·작업 전제 · 직전 추천에 없던 기존 거래처도 신규 후보인지 팀 미정이다.
- 기능명세 확정 전 확인 범위 · [제품] 추가 후보 요청에서 해당 기존 거래처의 포함 여부
- 연관 기능 ID · SUP-01

**기능명세 이관**

- 연관 기능 ID · SUP-01
- 기존 기능명세 v0.4에 있는 내용 · SUP-01에 공통 DB 후보 탐색 및 코드 구현이 적혀 있다.
- 추가·정정할 내용 · 코드 사용을 검수 대상으로 고정하지 않고 추가 탐색 계기와 동일 기준 적용을 확인한다.
- 기존 기능명세 위치 · SUP-01 · 후보 업체 추출 (52행)
- 기존 추적표 행 · 44

### SUP-09 · RFQ 대상 선택 및 변경

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 추천된 업체 중 견적을 요청할 대상을 품목행별로 선택·변경하고, 선택한 업체의 RFQ 초안을 작성할 수 있다.
- 필수 수용 조건 · 품목행별 선택 업체를 저장해 RFQ-01의 초안 작성으로 연결한다. 추가 추천에서 선택한 업체까지 포함한 실제 발송 대상 수에는 SUP-07의 목록 상한을 적용하지 않는다. 대상 교체 시 RFQ-02에 따라 바뀐 업체만 초안·승인을 갱신하고 기존 발송 이력을 유지한다. 실제 발송 여부는 RFQ-03에서 판정한다.
- 연관 기능 ID · SUP-04

**기능명세 이관**

- 연관 기능 ID · SUP-04
- 기존 기능명세 v0.4에 있는 내용 · SUP-04는 RFQ 대상 선택·저장을 다룬다.
- 추가·정정할 내용 · 변경이 영향을 미치는 업체만 초안·승인을 무효화하고 기발송 이력을 연결한다.
- 기존 기능명세 위치 · SUP-04 · 재판정·추천과 RFQ 대상 저장 (58행)
- 기존 추적표 행 · 45

### SUP-10 · 업체 메타데이터 갱신과 재사용

**PO 요구사항명세서**

- PO 요구사항 · 허용된 범위와 시점에 여전히 유효한 업체 정보만 재사용한다. 같은 업체·항목이라도 적용 사업장 등 범위가 다른 갱신은 각각 처리한다.
- 필수 수용 조건 · 접근 권한, 고객사·PR·모델·사업장, 유효기간과 재확인 예정일을 확인한다. 수집 계기 PR과 재사용 범위를 구분한다. 같은 고객사·업체·항목의 범위가 겹칠 때만 한 번 처리한다. 갱신 중에는 여전히 유효한 기존값에 기준 시각·갱신 상태를 표시한다. 새 값은 검증 후 적용하고 실패하면 마지막 정상값과 재시도 이력을 보존한다.
- 설명용 예시 · A공장과 B공장 인증 갱신은 각각 처리한다.
- 연관 기능 ID · SUP-05

**기능명세 이관**

- 연관 기능 ID · SUP-05
- 기존 기능명세 v0.4에 있는 내용 · SUP-05에 동시 갱신과 기존 값 재사용이 있다.
- 추가·정정할 내용 · 동일한 업체·항목이라도 다른 범위의 갱신을 보전하도록 식별 단위를 명시한다.
- 기존 기능명세 위치 · SUP-05 · 업체별 갱신 선점과 관측 공개 (60행)
- 기존 추적표 행 · 46

### SUP-11 · 추가 조건 재추천 및 근거 추가 요청

**PO 요구사항명세서**

- PO 요구사항 · 담당자가 평가 조건을 추가하거나 적격 업체 부족으로 재추천을 요청하면 SUP-05에 따라 근거를 보강하고 변경된 조건으로 다시 평가·추천한다.
- 필수 수용 조건 · 특정 업체의 근거 추가 요청은 그 업체·항목에 연결해 수집 시도와 결과를 기록한다. 두 종류의 요청 모두 SUP-05의 수집·검증 및 담당자 한도 조정 조건과 COM-10의 자원 한도를 적용한다.
- 연관 기능 ID · SUP-06

**기능명세 이관**

- 연관 기능 ID · SUP-06
- 기존 기능명세 v0.4에 있는 내용 · SUP-06은 조건 변경 재추천과 근거 추가 수집 요청을 다룬다.
- 추가·정정할 내용 · 적격 업체 부족과 조건 변경을 구분해 영향받은 평가만 갱신한다.
- 기존 기능명세 위치 · SUP-06 · 추가 조건 재추천과 근거 추가 요청 (62행)
- 기존 추적표 행 · 47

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

### SUP-13 · 구매요청별 업체 평가

**PO 요구사항명세서**

- PO 요구사항 · 기본 적격성, 기술·공급 역량, 기업 안정성, 거래 적합성의 네 영역에서 업체를 평가하고 항목별 충족·불충족·미확인과 근거를 제공한다.
- 필수 수용 조건 · 정보의 유무뿐 아니라 내용·출처 신뢰성·최신성을 고려한다. 기본 적격성과 명시적 필수 조건은 확인해야 한다. 일반 정보 부족만으로 탈락시키지 않는다. 정형 자료로 판단할 수 있으면 기준에 따라 판정하고, 그 밖에는 비정형 근거를 확인한다. 판단이 어려우면 해당 항목과 사유를 미확인으로 남긴다.
- 미정 사항·작업 전제 · 신규 업체를 우선할지는 팀 미정이다.
- 기능명세 확정 전 확인 범위 · [제품] 별도 신규 업체 우대 기준을 사용할지. 5곳과 근거 제공에 관한 SUP-07 검수는 가능
- 연관 기능 ID · 소관 후보 · SUP-02, SUP-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SUP-02, SUP-04
- 기존 기능명세 v0.4에 있는 내용 · 직접 추적 없음. SUP-02는 정형 조건의 코드 판정, SUP-04는 추천을 다룬다.
- 추가·정정할 내용 · 네 영역·기본 적격성 및 해당 PR의 명시적 필수 조건·미확인 처리와 검증 근거를 연결한다.
- 추가로 정할 내용 · 코드·모델의 분담은 개발 재량이다.
- 기존 기능명세 위치 · SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)
  SUP-04 · 재판정·추천과 RFQ 대상 저장 (58행)

### RFQ-01 · 업체별 RFQ 초안 작성

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자가 견적을 요청할 PR 품목행과 업체를 선택하면 업체별 견적요청(RFQ) 메일 초안을 작성해 검토할 수 있게 한다. MVP에서 RFQ 하나에는 PR 품목행 하나만 담으며, 여러 행은 각각 별도의 RFQ로 작성한다.
- 필수 수용 조건 · 선택된 업체·수신처, RFQ 유형, 고객사의 원본 품목명·코드·요구 규격, 수량·희망 입고일·회신 기한·첨부 조건을 확인하고 공급업체가 작성할 견적서 양식을 지정한다. 공급업체의 확인된 품목 용어는 원본을 유지하면서 보조 표기한다. 구매 조건을 PR 품목행·RFQ 기록과 대조해 업체별 검토 버전을 보존한다. 필요한 값이 없거나 불명확하거나 원본과 다르면 해당 초안을 승인 가능한 상태로 확정하지 않는다.
- 설명용 예시 · 같은 업체에 두 PR의 밸브를 요청해도 품목행별로 RFQ를 따로 작성한다. 한 행을 두 업체에 요청하면 두 업체의 메일을 각각 검토한다.
- 연관 기능 ID · RFQ-01

**기능명세 이관**

- 연관 기능 ID · RFQ-01
- 기존 기능명세 v0.4에 있는 내용 · RFQ-01은 업체별 초안·버전·수신처·기한 및 PR 구매 조건 대조, 누락·불일치 보류를 기술한다. 동일 기능에 복수 PR 품목행을 한 RFQ에 묶는 구판 조건이 있다.
- 추가·정정할 내용 · MVP의 PR 품목행 연결을 RFQ당 한 행으로 정정한다. 고객사 원문과 업체 보조 명칭, 지정 견적 양식, 업체별 검토 묶음과 첨부 확인을 명시한다.
- 추가로 정할 내용 · RFQ 유형의 허용값과 지정 양식·첨부를 제공하고 검증하는 방식을 정한다.
- 기존 기능명세 위치 · RFQ-01 · 업체별 RFQ 초안 생성·수정 (64행)
- 기존 추적표 행 · 48

### RFQ-02 · RFQ 초안 변경과 재승인

**PO 요구사항명세서**

- PO 요구사항 · 업체별 RFQ의 수신자·본문·첨부를 바꾸면 새 검토 버전을 남기고 변경 전 승인을 무효화한다. 발송 전 상위 PR 품목행이 바뀐 경우에도 그 행의 초안을 새 구매 조건으로 다시 작성한다.
- 필수 수용 조건 · 변경된 초안은 구매 담당자가 최신 버전을 재승인하기 전 발송하지 않는다. 업체 교체 시 이전·새 초안의 관계와 이미 발송한 이력을 보존하고, 이전 업체의 승인을 새 업체에 쓰지 않는다. 품목행·승인 대상·내용·버전이 그대로인 다른 업체에는 이 교체만으로 재승인을 요구하지 않는다.
- 설명용 예시 · 업체 B를 C로 교체하면 C의 새 초안은 승인이 필요하다. 같은 행 A사의 기존 승인 대상과 내용이 그대로라면 A사의 승인은 이 교체만으로 무효가 되지 않는다.
- 연관 기능 ID · RFQ-01

**기능명세 이관**

- 연관 기능 ID · RFQ-01
- 기존 기능명세 v0.4에 있는 내용 · RFQ-01은 수신처·본문·첨부 변경 시 최신 버전 승인 대기, 기발송 이력 보존을 기술한다.
- 추가·정정할 내용 · 상위 품목행 변경만으로도 해당 미발송 초안을 재작성·재승인하는 분기와 업체 교체 전후 연결, 영향 없는 업체의 승인 유지를 명시한다.
  같은 PR 품목행에서 어느 업체의 초안을 어느 업체의 초안으로 교체했는지 확인할 수 있게 한다.
- 기존 기능명세 위치 · RFQ-01 · 업체별 RFQ 초안 생성·수정 (64행)
- 기존 추적표 행 · 49

### RFQ-03 · 업체별 RFQ 승인 및 발송

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자가 승인한 업체별 최신 RFQ를 ERP와 독립된 고객사 메일 시스템에서 발송한다. 발송 직전에 COM-09를 적용해 해당 업체·품목행에 승인된 메일만 보낸다.
- 필수 수용 조건 · COM-09의 메일 대조 조건을 통과하지 못한 업체의 RFQ만 발송을 보류한다. 업체별 발송 식별값·결과·회신 기한을 보존하고, 같은 승인본을 다시 요청하면 COM-06에 따라 기존 발송 상태를 돌려준다.
- 기능명세 확정 전 확인 범위 · [연동] 해당 고객사의 발송 요청·응답 계약 및 실제 접수 검수
- 연관 기능 ID · RFQ-02

**기능명세 이관**

- 연관 기능 ID · RFQ-02
- 기존 기능명세 v0.4에 있는 내용 · RFQ-02는 최신 승인본·실제 발송값 대조, 식별자 및 회신 기한 보존, 구버전·철회·권한 없음 차단을 기술하지만 ERP 메일 API로 발송하게 되어 있다.
- 추가·정정할 내용 · 발송·결과 확인 주체를 독립 고객사 메일로 고치고, 해당 품목행·업체의 현재 발송 가능 상태를 실행 직전 검증한다.
- 추가로 정할 내용 · 고객사 메일별 발송·조회 권한, 식별값과 응답 계약을 확인한다.
- 기존 기능명세 위치 · RFQ-02 · 초안 승인·철회·메일 발송 (66행)
- 기존 추적표 행 · 50

### RFQ-04 · 발송 거절과 승인 철회

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자가 RFQ 발송을 승인하지 않거나 실제 발송 전에 승인을 철회하면 그 업체의 발송을 보류한다. 내용 변경이 필요하면 새 초안을 검토할 수 있다.
- 필수 수용 조건 · 미승인·거절 또는 발송 시작 전 철회한 업체의 발송은 0건이다. 수정본은 RFQ-02에 따라 재승인한다. 다른 업체는 각자 유효한 승인과 발송 조건으로 판단한다. 이미 발송을 시작한 뒤의 철회 요청은 기존 호출의 실제 결과와 함께 기록한다.
- 연관 기능 ID · RFQ-02

**기능명세 이관**

- 연관 기능 ID · RFQ-02
- 기존 기능명세 v0.4에 있는 내용 · RFQ-02는 외부 실행 전 거절·철회, 실행 시작 후 철회 이력 기록, 변경된 초안 재승인을 구분한다.
- 추가로 정할 내용 · 철회와 발송 시작의 순서를 판별하고 승인 당시 내용·실행 결과를 연결하는 방법을 정한다.
- 기존 기능명세 위치 · RFQ-02 · 초안 승인·철회·메일 발송 (66행)
- 기존 추적표 행 · 51

### RFQ-05 · 부분 발송 실패와 응답 유실

**PO 요구사항명세서**

- PO 요구사항 · 일부 업체에만 RFQ가 발송됐거나 발송 응답을 잃으면, 정상 발송 결과를 유지하고 미확인 업체별로 기존 발송 참조를 사용해 고객사 메일의 실제 결과를 조회한다.
- 필수 수용 조건 · 해당 요청·업체·승인 버전과 일치한 발송을 찾으면 발송 이력만 복구한다. 조회 권한·연동 범위 부족 또는 결과 불명이면 그 업체만 확인 대기로 두고 재발송하지 않는다. COM-08의 미처리 확인과 재실행 조건을 충족한 업체만 재시도한다.
- 설명용 예시 · A사는 발송 확인, B사는 응답 유실이면 A사는 그대로 둔다. B사의 기존 발송이 확인되면 B사 이력만 복구하며, B사 응답이 없다는 이유로 다시 보내지 않는다.
- 미정 사항·작업 전제 · 메일 서비스가 기존 참조로 발송·미발송을 구별할 수 있는지와 실제 조회 권한은 고객사별 연동 확인이 필요하다.
- 기능명세 확정 전 확인 범위 · [연동] 해당 고객사에서 B의 미발송을 확정해 재시도할 수 있는 응답
- 연관 기능 ID · RFQ-03

**기능명세 이관**

- 연관 기능 ID · RFQ-03
- 기존 기능명세 v0.4에 있는 내용 · RFQ-03은 기존 발송 이력·참조로 성공·실패·불명을 확인하고 성공분 보존, 미발송 확인 전 재발송 보류를 기술한다.
- 추가·정정할 내용 · 결과가 승인 당시 대상·버전과 일치하는지, 재시도 시 현재 발송 권한과 상태가 유효한지 검증하도록 보완한다.
- 추가로 정할 내용 · 고객사 메일별 결과 조회 참조와 미발송을 확정할 수 있는 응답을 정한다.
- 기존 기능명세 위치 · RFQ-03 · 업체별 발송 결과 확인 (68행)
- 기존 추적표 행 · 52

### RFQ-06 · 업체 회신 원본 보존 및 연결

**PO 요구사항명세서**

- PO 요구사항 · 고객사 메일로 받은 회신을 발송 이력과 대조해 해당 RFQ·업체·PR 품목행을 확인한다. 귀속이 확인되어도 고객사 보안 절차에서 차단했거나 사용 가능 여부를 확인해야 하는 첨부는 견적 추출·비교에 사용하지 않는다.
- 필수 수용 조건 · 메시지 식별자·수신 시각·발신자·제목·본문·첨부·회신 참조는 고객사가 허용하는 범위에서 원본 또는 재조회 참조로 보존한다. 첨부에 견적행이 여러 개면 귀속이 확인된 행만 처리한다. 해당 업체의 회신 도착을 표시하고, 첨부가 차단됐는지 사용 가능 여부를 확인 중인지 구분해 사유를 알린다. 다른 업체의 정상 견적은 계속 처리한다. 고객사 절차에서 사용을 허용하거나 사용 가능한 대체 견적을 받으면 해당 자료만 QTE-01에 따라 검증한다. 최초 유효 견적은 ERP-09·ERP-03의 반영 대상 확인과 승인으로 연결한다.
- 설명용 예시 · A사의 회신은 확인됐지만 견적 PDF가 차단되면 ‘A사 회신 도착 · 첨부 차단’으로 표시한다. B사의 정상 견적은 비교할 수 있다.
- 미정 사항·작업 전제 · 고객사의 통상 메일 절차로 허용된 첨부를 처리한다. 모든 파일에 개별 검사 결과가 제공된다는 전제는 두지 않는다. 고객사별 제공 상태는 OPS-09에서 확인한다.
- 기능명세 확정 전 확인 범위 · [연동] 실제 회신의 조회·귀속과 첨부 사용 허용·차단·확인 대기를 구분할 수 있는 고객사별 범위
- 연관 기능 ID · RFQ-04

**기능명세 이관**

- 연관 기능 ID · RFQ-04
- 기존 기능명세 v0.4에 있는 내용 · RFQ-04는 원문·첨부 저장 및 고객사·메일함·PR·업체 발송 참조 대조, QTE-01 전달을 기술한다. 기능명과 수신처·수신 시각은 ERP 메일함으로 적혀 있다.
- 추가·정정할 내용 · 실제 고객사 메일의 식별자·시각으로 정정한다. 한 첨부의 견적행별 RFQ·업체·PR 품목행 귀속과 최초 유효 견적의 별도 승인 절차 연결을 명시한다.
  귀속 확인과 첨부 사용 허용을 따로 처리한다. 회신이 확인된 업체는 회신 도착으로 표시하고, 차단 또는 확인 대기인 첨부에서 값을 추출하거나 비교에 쓰지 않는다. 다른 업체의 정상 견적은 진행한다. 고객사에서 사용을 허용하거나 사용 가능한 대체본을 받으면 해당 견적을 검증한다.
- 추가로 정할 내용 · 메일별 원문·첨부·회신 참조의 조회와 접근권 확인 방식을 정한다.
  고객사 통상 메일 절차의 허용 범위, 차단·확인 대기 사유와 해제 여부를 판정할 수 있는 근거. 모든 첨부별 별도 검사 결과를 요구하지 않는다.
- 기존 기능명세 위치 · RFQ-04 · ERP 회신 조회·매칭 (70행)
- 기존 추적표 행 · 53

### RFQ-07 · 수신 확인 및 모호한 회신 연결 처리

**PO 요구사항명세서**

- PO 요구사항 · 수신 확인만 담긴 답장은 해당 업체의 ‘회신 있음·견적 대기’로 표시한다. 어떤 구매 건의 회신인지 확정할 수 없으면 RFQ-06의 고객사 허용 범위에서 원본 또는 재조회 참조를 보존하고 구매 담당자에게 확인을 요청한다.
- 필수 수용 조건 · 대상이 확정된 수신 확인 답장은 독촉을 종료하지만 견적 비교를 시작하지 않는다. 후보가 없거나 여러 개이거나 회신 참조와 제목·본문 등 단서가 충돌하면, 열람 권한이 있는 원본·후보만 제공한다. 확인 전 임의 연결·PR 상태 변경·견적 추출을 하지 않고, 담당자가 RFQ·업체·PR 품목행을 확인한 범위만 처리한다.
- 설명용 예시 · 같은 업체가 두 RFQ를 받았고 참조와 본문이 서로 다른 RFQ를 가리키면, 담당자가 귀속을 확인하기 전 어느 쪽에도 연결하지 않는다.
- 연관 기능 ID · RFQ-04

**기능명세 이관**

- 연관 기능 ID · RFQ-04
- 기존 기능명세 v0.4에 있는 내용 · RFQ-04는 수신확인·질문을 견적 대기로 분류하고, 연결 후보 없음·복수·충돌 시 권한 내 확인 후 해당 회신만 재개한다. 원문 위치가 ERP 메일로 적혀 있다.
- 추가·정정할 내용 · 고객사 독립 메일 원본과 발송 이력으로 확인하고, 담당자가 확인할 대상에 RFQ·업체·PR 품목행을 모두 명시한다. 단순 수신 확인은 독촉 종료와 연결한다.
  귀속 확인과 첨부 사용 허용을 따로 처리한다. 회신이 확인된 업체는 회신 도착으로 표시하고, 차단 또는 확인 대기인 첨부에서 값을 추출하거나 비교에 쓰지 않는다. 다른 업체의 정상 견적은 진행한다. 고객사에서 사용을 허용하거나 사용 가능한 대체본을 받으면 해당 견적을 검증한다.
- 추가로 정할 내용 · 고객사 통상 메일 절차의 허용 범위, 차단·확인 대기 사유와 해제 여부를 판정할 수 있는 근거. 모든 첨부별 별도 검사 결과를 요구하지 않는다.
- 기존 기능명세 위치 · RFQ-04 · ERP 회신 조회·매칭 (70행)
- 기존 추적표 행 · 54

### RFQ-08 · 회신 중복 처리 및 수정 견적 구분

**PO 요구사항명세서**

- PO 요구사항 · 같은 고객사·메일함에서 동일 메시지 ID의 회신을 다시 받으면 기존 처리 상태와 연결 결과를 재사용한다. 별도로 도착한 수정 견적은 이전 원본·처리 이력을 보존하고 새 견적 버전으로 구분한다.
- 필수 수용 조건 · 귀속·검증이 끝난 견적을 반복 조회해도 원본 연결과 견적 반영은 각각 한 번뿐이다. 연결 대기 중인 회신을 다시 받으면 기존 대기 상태를 유지한다. 다른 고객사·메일함의 같은 메시지 ID는 동일 회신으로 합치지 않는다. 별도 수정 견적은 원본 간 관계를 남기고 QTE-03의 최신본 확인으로 넘긴다. 내부에 저장한 수정본을 ERP에 반영할지는 ERP-09를 따른다.
- 설명용 예시 · 같은 메일함에서 월요일에 처리한 회신을 화요일에 다시 조회하면 원래 처리로 돌아간다. 업체가 별도로 보낸 정정 견적은 이전 원본과 구분해 보존한다.
- 미정 사항·작업 전제 · ERP 원본·추출값의 저장 및 재조회 범위(OPEN-26)는 ERP-09에서 추적한다.
- 연관 기능 ID · RFQ-04

**기능명세 이관**

- 연관 기능 ID · RFQ-04
- 기존 기능명세 v0.4에 있는 내용 · RFQ-04는 고객사·메일함·메시지 ID로 중복을 판별하고 재수신 시 기존 결과를 재사용한다. 기능 본문은 ERP 메일함을 전제하고 별도 수정 견적의 버전 관계를 명시하지 않는다.
- 추가·정정할 내용 · 독립 메일 기준으로 정정하고, 동일 회신 재처리와 별도 수정본의 이전 원본·버전 관계 보존을 분리한다. 견적 선후 확인은 견적 검증 단계로 연결한다.
- 추가로 정할 내용 · 메일함별 재조회 위치와 중복 검사를 일관되게 갱신하는 방법을 정한다.
- 기존 기능명세 위치 · RFQ-04 · ERP 회신 조회·매칭 (70행)
- 기존 추적표 행 · 55

### RFQ-09 · 일일 회신 확인과 독촉 초안

**PO 요구사항명세서**

- PO 요구사항 · 회신 기한 전까지 매일 고객사 메일의 신규 회신과 RFQ별 업체 회신 상태를 확인한다. 미회신 업체만 독촉 초안의 대상이 되며 구매 담당자의 발송 승인을 기다린다.
- 필수 수용 조건 · 같은 RFQ·업체에 승인 대기 중인 독촉 초안이 있으면 그 초안과 버전을 재사용하고, 없는 경우에만 새 초안을 만든다. 업체별 설정 상한에 이르면 새 독촉 초안·추가 발송 없이 담당자에게 알린다. 일일 확인이나 초안 생성만으로는 발송하지 않으며 발송 직전 RFQ-10의 회신 재확인을 거친다.
- 연관 기능 ID · RFQ-05

**기능명세 이관**

- 연관 기능 ID · RFQ-05
- 기존 기능명세 v0.4에 있는 내용 · RFQ-05는 일일 확인, 업체별 기존 초안 재사용, 상한 도달 시 새 초안 중단·담당자 인계를 다룬다. 직전 확인의 메일함을 ERP로 표기한다.
- 추가·정정할 내용 · 일일·발송 직전 조회 대상을 고객사 독립 메일로 통일하고 같은 RFQ·업체의 기존 초안 버전 재사용을 명시한다.
- 추가로 정할 내용 · 독촉 횟수의 설정값과 일일 확인 시각을 정한다.
- 기존 기능명세 위치 · RFQ-05 · 독촉 초안 유지·발송 전 조회 (72행)
- 기존 추적표 행 · 56

### RFQ-10 · 독촉 직전 회신 재확인

**PO 요구사항명세서**

- PO 요구사항 · 독촉 발송 승인이 있어도 실제 발송 직전에 고객사 독립 메일에서 해당 RFQ·업체가 회신했는지 다시 확인한다.
- 필수 수용 조건 · 회신이 확인되면 해당 독촉을 종료한다. 조회 실패 또는 연결이 모호하면 해당 업체의 독촉을 회신 확인 대기에 두고 발송하지 않는다. 장애·귀속 문제가 해소되면 다시 조회해 미회신을 확인하고 COM-09를 충족한 승인본만 발송한다.
- 설명용 예시 · 일일 확인 뒤에 해당 업체가 수신 확인 답장만 보내도, 실제 독촉 직전에 이를 확인하면 독촉은 발송하지 않는다.
- 연관 기능 ID · RFQ-05

**기능명세 이관**

- 연관 기능 ID · RFQ-05
- 기존 기능명세 v0.4에 있는 내용 · RFQ-05는 발송 직전 재조회, 회신이면 종료, 조회 실패·연결 모호면 대기, 승인된 미회신 건만 발송을 규정한다. ERP 메일함 조회로 적혀 있다.
- 추가·정정할 내용 · 독립 메일의 최신 회신으로 확인하고, 보류 해소 후의 재조회·현재 권한·승인 검증을 명시한다.
- 기존 기능명세 위치 · RFQ-05 · 독촉 초안 유지·발송 전 조회 (72행)
- 기존 추적표 행 · 57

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

### RFQ-12 · 발송 이후 RFQ 변경·취소 대응

**PO 요구사항명세서**

- PO 요구사항 · RFQ 발송 뒤 PR-12에서 확인한 품목행 변경·삭제가 해당 RFQ에 영향을 주면 구매 담당자에게 알린다. 변경 시 해당 RFQ의 후속 업무를 중단하고 삭제 시 종료하며, 기존 발송본·회신 이력을 보존한다.
- 필수 수용 조건 · 공급업체에 통지할지, RFQ를 변경하거나 취소할지는 구매 담당자가 결정한다. 변경 RFQ는 RFQ-02에 따라 새 승인을 거쳐 발송하고, 변경·취소 사실을 공급업체에 자동 발송하지 않는다. 영향을 받는 품목행의 범위는 PR-12를 따른다.
- 연관 기능 ID · 소관 후보 · RFQ-01, RFQ-02

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · RFQ-01, RFQ-02
- 기존 기능명세 v0.4에 있는 내용 · 매핑 대기. 관련 기능 후보 RFQ-01은 이미 발송한 초안의 이력 보존, RFQ-02는 변경 초안 재승인 및 승인된 내용 발송을 다룬다. 발송 후 PR 변경·삭제에 따른 중단·종료와 업체 통지 판단은 명시되지 않았다.
- 추가·정정할 내용 · 발송본과 회신 이력 보존, 품목행별 후속 업무 중단·종료, 담당자 안내, 외부 통지 결정과 변경 RFQ 재승인을 기능에 연결한다.
- 추가로 정할 내용 · ERP 변경·삭제가 기존 발송·회신 이력에 연결되는 방법과 변경본 승인 경로를 정한다.
- 기존 기능명세 위치 · RFQ-01 · 업체별 RFQ 초안 생성·수정 (64행)
  RFQ-02 · 초안 승인·철회·메일 발송 (66행)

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

### TMP-11D-UI-D-04 · 업체 근거 확인과 RFQ 대상 선택

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 품목행별 추천 업체와 근거를 화면에서 비교하고 실제 RFQ 대상을 선택·변경하거나 추가 탐색을 요청한다.
- 필수 수용 조건 · SUP-07의 품목행별 추천 화면에는 적격 업체가 최대 5곳까지 근거와 함께 보인다. 5곳 미만이면 실제 수와 사유, 없으면 추천 없음과 사유를 표시한다. SUP-02의 ERP 조회 장애로 제외된 범위와 다른 적격 업체의 결과, 필수 조건 불충족·미확인과 일반 정보 결측을 구별한다. 기존 거래 여부, 기술·공급 역량·안정성·거래 적합성, 항목별 근거의 출처·시점·모델/사업장·허용 원문, 추가 수집의 결과·남은 범위를 확인할 수 있다. 현재 단가·납기·공급량은 RFQ 확인 항목으로 표시한다. SUP-09에 따라 추천 순위와 저장된 선택을 구별하고 추가 추천으로 실제 RFQ 대상이 5곳을 넘어도 선택 내역이 보인다. DB-05에 따라 이미 정의된 고객사 항목, 거래 이력·PR 추가 조건의 근거를 열람한다.
- 미정 사항·작업 전제 · RFQ 전 동률 처리 방식은 SUP-07에 따라 추천 설계에서 정한다.
- 연관 기능 ID · SUP-04, SUP-06

**기능명세 이관**

- 연관 기능 ID · SUP-04, SUP-06
- 기존 기능명세 v0.4에 있는 내용 · SUP-04는 기존 거래처 목록과 추천을 분리해 선택을 저장하고 SUP-06은 추가 조건·업체 근거 요청 후 재평가 및 이전 결과 보존을 다룬다.
- 추가·정정할 내용 · 기존 업체를 포함한 합계 5곳, 필수조건 미확인 제외와 일반정보 미확인 허용, ERP 상태 확인 실패 통지·부분 진행을 화면에 반영한다. 업체별 기정의 항목·거래 이력 활용은 DB-05와 맞춘다.
- 추가로 정할 내용 · 추천 수와 추천 근거는 검수한다. 동등한 적격 업체가 5곳을 초과할 때의 동률 처리 방식만 추천 설계에서 정한다.
- 기존 기능명세 위치 · SUP-04 · 재판정·추천과 RFQ 대상 저장 (58행)
  SUP-06 · 추가 조건 재추천과 근거 추가 요청 (62행)
- 기존 추적표 행 · 111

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

### DB-05 · 고객사별 추가 메타데이터 정의 및 관리

**PO 요구사항명세서**

- PO 요구사항 · MVP에서 구매 담당자는 RFQ 대상을 검토할 때 기본 항목, 고객사에 이미 정의된 항목, 거래 이력과 PR별 추가 조건을 활용한다. 고객사가 기본 52개 외의 항목을 직접 정의·변경·관리하는 화면은 MVP 후순위다.
- 필수 수용 조건 · SUP-05·SUP-10에 따라 유효한 근거는 재사용하고 부족한 값은 허용된 출처에서 보완한다. 해당 고객사의 ERP와 자료에 대한 현재 권한, 출처·시점·적용 범위를 확인할 수 있어야 하며 대상·값의 근거가 없으면 미확인으로 남긴다. 고객사 전용 정의·수집 결과는 사내에서만 관리하고 정의 변경 뒤에도 기존 평가의 의미와 당시 근거를 조회할 수 있다. 후순위 직접 관리 화면을 제공할 때는 권한 있는 사용자만 이용하며 고객사별 필수·참고 평가 항목 지정과 평가 정책 버전 관리는 제외한다.
- 연관 기능 ID · DAT-02, SUP-03, SUP-05

**기능명세 이관**

- 연관 기능 ID · DAT-02, SUP-03, SUP-05
- 기존 기능명세 v0.4에 있는 내용 · DAT-02는 배포 가능 공통 정의와 사내 전용 관측을 구분한다. SUP-03은 부족한 항목과 근거를 수집하고 SUP-05는 유효한 관측·정의 버전과 범위를 검사한다.
- 추가·정정할 내용 · SUP-03의 고객사 평가정책 버전·고정 기본 출처 가정을 바로잡고 기정의 항목·PR 추가 조건과 권한 있는 ERP를 반영한다. 요청당 1~3개를 확정 수용 조건으로 옮기지 않는다. 후순위 화면과 사내 정의 변경 이력을 나눈다.
- 추가로 정할 내용 · 기정의 항목의 공급 방법과 과거 정의 조회 방식, 후순위 권한·화면 설계.
- 기존 기능명세 위치 · DAT-02 · 공통 데이터 사내 미러링 (30행)
  SUP-03 · 메타데이터 수집 (56행)
  SUP-05 · 업체별 갱신 선점과 관측 공개 (60행)
- 기존 추적표 행 · 102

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

### OPS-09 · 메일 연동 계약

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 현재 권한이 있는 고객사 메일함에서 승인한 메일의 발송 결과와 회신 원본·첨부를 추적할 수 있다.
- 필수 수용 조건 · RFQ-03·QTE-09의 승인 대상·버전에 해당하는 실제 발송 결과를 메일의 발송 식별자나 처리 상태로 확인한다. 응답 유실은 COM-08에 따라 원 발송 결과부터 확인하며 결과 불명은 미발송과 구별한다. 목록과 원본·첨부는 현재 고객사의 허용된 메일함·조회 범위 안에서만 제공하고 수신 시각·회신 참조를 보존한다. 다른 고객사·메일함의 같은 메시지 ID로는 해당 원본을 열 수 없다.
- 미정 사항·작업 전제 · 고객사별 독립 메일의 인가, 실제 발송 결과와 회신 원본·첨부 조회 범위를 실제 계정과 연동 기록으로 확인한다. 고객사 보안 절차가 차단하거나 확인을 요구한 첨부를 벤핏에서 구별하는 방법과 사용 허용·대체본 수신을 확인할 수 있는 범위도 확인한다.
- 기능명세 확정 전 확인 범위 · [연동] 해당 고객사의 발송 결과·회신 원본 증빙과 RFQ-06의 첨부 보류·재개를 판정할 수 있는 조건
- 연관 기능 ID · RFQ-02, RFQ-04, OPS-02

**기능명세 이관**

- 연관 기능 ID · RFQ-02, RFQ-04, OPS-02
- 기존 기능명세 v0.4에 있는 내용 · RFQ-02는 승인된 수신처·본문·첨부·버전과 요청 키, RFQ-04는 고객사·메일함·메시지와 회신 귀속을 확인한다. OPS-02는 ERP 메일 API·SES 및 커서 기반 원문 조회를 전제로 한다.
- 추가·정정할 내용 · 독립 메일 서비스의 인증·발송 식별자·발송 결과·원문 참조를 구축하고 ERP 참조가 필요할 때만 명시적으로 연결한다. 타 메일함 동일 메시지 번호의 직접 조회를 검수한다.
  원본이 고객사에서 격리돼 제공되지 않으면 허용 범위에서 재조회 참조와 처리 상태로 회신을 추적한다. 발신자가 발송 사실을 확인했더라도 고객사가 차단한 첨부는 그 사실만으로 사용하지 않는다.
- 추가로 정할 내용 · 실제 메일 서비스의 결과 조회 범위, 권한 변경 반영 시점, 미발송 판별 원천을 확인한다.
  메일함별 실제 제공 상태, 권한, 차단·해제 시점과 대체본 조회를 확인한다.
- 기존 기능명세 위치 · RFQ-02 · 초안 승인·철회·메일 발송 (66행)
  RFQ-04 · ERP 회신 조회·매칭 (70행)
  OPS-02 · 메일 송수신 연동 계약 (99행)
- 기존 추적표 행 · 93

### OPS-12 · 추천과 탐색 결과 계약

**PO 요구사항명세서**

- PO 요구사항 · 구매 담당자는 PR 품목·규격에 대해 업체가 필수 조건을 충족하는지, 그 판정에 사용한 근거가 어느 모델이나 사업장에 적용되는지 확인할 수 있다.
- 필수 수용 조건 · SUP-03·SUP-06의 판단에 필요한 고객사·PR 품목·업체·모델 또는 사업장과 근거 값·출처 위치·시점·적용 범위가 연결된다. 다른 모델·사업장의 자료만 반환된 경우에는 대상 조건의 미확인 사유를 확인할 수 있다. SUP-05의 추가 탐색 요청은 미확인 업체·항목으로 한정되고 해당 요청에 대응하는 결과 또는 미확인 사유를 돌려준다.
- 연관 기능 ID · SUP-02, SUP-03

**기능명세 이관**

- 연관 기능 ID · SUP-02, SUP-03
- 기존 기능명세 v0.4에 있는 내용 · SUP-02는 근거 ID·모델·사업장의 값을 확인하고 SUP-03은 DB에 유효값이 없는 업체×항목의 발췌·시점·충돌과 탐색 한도를 기록한다. 두 기능에는 고객사별 필수·참고 평가 정책 전제가 있다.
- 추가·정정할 내용 · 고객사별 필수·참고 설정 대신 기본 적격성과 PR 명시 필수 조건을 적용한다. 모델·사업장 범위가 다른 증빙과 일반 정보 부족을 분리하고 요청당 1~3개를 확정 상한으로 쓰지 않는다.
- 추가로 정할 내용 · 탐색 상한값은 OPEN-34의 실험 결과로 정한다.
- 기존 기능명세 위치 · SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)
  SUP-03 · 메타데이터 수집 (56행)
- 기존 추적표 행 · 96

### OD-N01 · 공통 데이터 갱신·동기화·장애 복구

**PO 요구사항명세서**

- PO 요구사항 · 운영 담당자는 고객사에 배포할 공통 자료 중 검증된 자료를 갱신하고 실패한 부분을 골라 복구할 수 있다.
- 필수 수용 조건 · DAT-01·DAT-02의 재확인·검증 시점과 DAT-03·DAT-07의 최초 전체본 및 일일 변경분 반영을 각각 확인한다. 원문 권리·출처·무결성을 확인할 수 없는 일부 배포를 격리했을 때 정상 공통 자료, 고객사 고유 자료와 과거 업무 참조가 보존되는지 본다. DAT-04에 따라 마지막 정상 자료로 계속할 수 있는 업무, 자료 기준 시각과 최신화 실패를 알리고 해당 범위만 복구한 결과를 확인한다.
- 미정 사항·작업 전제 · 권리 미확인 자료의 복구·재배포는 DAT-03·NFR-D08의 출처별 확인 결과를 따른다.
- 기능명세 확정 전 확인 범위 · [운영] 권리가 불명인 특정 원문의 저장·배포 재개 또는 보존/폐기 판정
- 연관 기능 ID · 소관 후보 · DAT-01, DAT-02, DAT-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · DAT-01, DAT-02, DAT-04
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. 관련 DAT-01은 일일 수집과 실패분 재시도, DAT-02는 서명 검증·읽기 전용 미러와 변경·폐기·삭제, DAT-04는 출처별 재배포 권리를 다룬다.
- 추가·정정할 내용 · 원천별 일일 재확인 대상·고정 용어집/규칙과 사내 배포 일정을 구분한다. 최초 전체본과 이후 변경분에서 현재 사용 원문 중복 방지, 과거 사용본 별도 보존, 실패분 복구·시각 표시를 검수한다.
- 추가로 정할 내용 · 출처별 재배포·보존 권리와 고객사 예외를 확인한다.
- 기존 기능명세 위치 · DAT-01 · 공개 자료 배치 수집·검증 (28행)
  DAT-02 · 공통 데이터 사내 미러링 (30행)
  DAT-04 · 배포 데이터 이용조건 확인 (34행)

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

### 검토-10 · 독촉·기한 후 회신

**PO 요구사항명세서**

- PO 요구사항 · 회신 기한 전 독촉과 기한 후 견적 처리가 업체별 회신 상태 및 구매 담당자의 결정에 따라 이루어지는지 검수한다.
- 필수 수용 조건 · RFQ-09의 일일 확인을 반복해 승인 대기 독촉이 중복되지 않고 업체별 상한 도달 시 추가 발송 0건과 담당자 안내를 확인한다. RFQ-10의 발송 직전 해당 업체의 단순 수신 확인이 도착하면 독촉만 종료되고 견적은 대기한다. 조회 장애·귀속 불명 중에는 발송이 없다. 마감 후 도착한 견적은 RFQ-11·ERP-08의 수신 시각·원본·담당자 처리 결정을 대조해 결정 전 자동 반영이 없는지 본다.
- 연관 기능 ID · 소관 후보 · RFQ-05, RFQ-06

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · RFQ-05, RFQ-06
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. RFQ-05는 같은 대기 초안·직전 재조회·업체 상한을, RFQ-06은 마감 결정·지연 플래그·원본 보존을 다룬다. 두 기능은 ERP 메일함·ERP 수신 시각을 전제한다.
- 추가·정정할 내용 · 독립 고객사 메일함 시각을 기한 판단 근거로 연결하고, 상한 도달 통지 및 단순 수신 확인의 비교 제외를 업체별로 검수한다.
- 기존 기능명세 위치 · RFQ-05 · 독촉 초안 유지·발송 전 조회 (72행)
  RFQ-06 · 회신 마감과 지연 견적 (74행)

### 검토-15 · 공통 동기화·배포 권리

**PO 요구사항명세서**

- PO 요구사항 · 중앙 공통 자료가 권리와 출처를 검증한 범위에서 사내에 반영되고 고객사 관측과 과거 업무 근거가 보존되는지 검수한다.
- 필수 수용 조건 · DAT-03의 최초 배포·변경분 반영 과정에서 같은 원문을 다시 받고 출처 불명·무결성 실패 또는 원문 배포권 미확인 자료를 함께 입력한다. DAT-04·DAT-07·NFR-D08 기준으로 실패분 미적용, 정상 근거 참조·마지막 성공 시각의 보존과 해당 부분 복구를 확인한다. 동일 원문은 중복 저장되지 않고 업무별 참조와 허용된 과거 사용본은 보존되는지 확인한다. 같은 고객사 사용자가 중앙 공통 행과 고객사 자체 관측 자료를 각각 수정해 공통 행은 검증된 배포만 반영되고 권한 내 고객사 자료 관리는 계속되는지 본다.
- 미정 사항·작업 전제 · 미러 및 과거 업무 원문에 적용할 권리는 DAT-03·NFR-D08의 확인 결과를 따른다.
- 기능명세 확정 전 확인 범위 · [운영] 권리가 불명인 특정 원문의 저장·배포 재개 또는 보존/폐기 판정
- 연관 기능 ID · 소관 후보 · DAT-02, DAT-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · DAT-02, DAT-04
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. DAT-02는 읽기 전용 공통 미러·서명 검증·변경분 재처리 및 고객사 관측 보존, DAT-04는 출처별 재배포 허용·불명 보류를 다룬다. DAT-02에는 원문 제외 전제가 있다.
- 추가·정정할 내용 · 현재 추천 근거 원문의 개별 배포권 및 검증된 공통 행 업데이트와 고객사 자체 관측 쓰기를 별도 대조한다. 원문 중복 없이 모든 업무 참조와 과거 사용본을 추적한다.
- 추가로 정할 내용 · 출처별 원문 저장·재배포·과거 사용본 보존의 권리를 확인한다.
- 기존 기능명세 위치 · DAT-02 · 공통 데이터 사내 미러링 (30행)
  DAT-04 · 배포 데이터 이용조건 확인 (34행)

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

### 검토-21 · 공개 정보 이용·업체 적격성

**PO 요구사항명세서**

- PO 요구사항 · 업체의 국세청 영업 상태와 ERP 거래 가능 상태를 별도 확인해 추천 적격성과 조회 장애의 영향을 올바르게 판정하는지 검수한다.
- 필수 수용 조건 · 추천 직전의 국세청 영업 상태 확인 결과와 ERP 거래 상태를 DAT-06·SUP-02 기준으로 대조한다. 국세청 계속사업이 확인된 업체를 ERP 미등록·조회 장애·확인된 거래 제한으로 각각 시험해 세 사유가 구별되고 미등록만으로 거래 제한이나 제외가 되지 않는지 확인한다. 조회 장애가 계속되면 해당 업체의 이번 추천 제외·안내, 다른 적격 업체의 계속 진행 또는 추천 없음 사유가 보인다. 국세청 미확인·휴폐업과 ERP 거래 제한은 근거를 따로 보존한다. OPS-08의 과거 거래와 현재 공급 조건을 구별하며 외부 제재 자료를 평가 근거로 요구하지 않는다.
- 미정 사항·작업 전제 · 추천 직전 국세청 확인은 DAT-06의 기준이고, ERP 거래 상태 조회 실패·제외·안내는 SUP-02의 사용자 작업 기준이다. 국세청 확인 방식의 팀 검수 여부는 DAT-06, ERP 재조회 설정은 SUP-02를 따른다.
- 기능명세 확정 전 확인 범위 · [제품] 특정 호출/구현 방식을 팀 인수의 필수 조건으로 삼을지
- 연관 기능 ID · 소관 후보 · SUP-02, SUP-04

**기능명세 이관**

- 연관 기능 ID · 소관 후보 · SUP-02, SUP-04
- 기존 기능명세 v0.4에 있는 내용 · 기능 ID 매핑 대기. SUP-02는 ERP 거래 중지 및 국세청 확인 불가 제외와 자료 보존을 두지만 별도 제재 판정도 포함한다. SUP-04는 추천 직전 국세청 재확인 및 적격 없음 표시를 둔다.
- 추가·정정할 내용 · 별도 제재 수집·판정을 제거하고 미등록과 장애, 명시적 ERP 제한을 별도 기록한다. 제한적 재조회 후 미확인 업체·추천 범위·장애 사유를 구매 담당자에게 알린다.
- 추가로 정할 내용 · 거래 가능 상태 조회의 재시도 횟수·간격은 연동 설정과 실증으로 확인한다.
- 기존 기능명세 위치 · SUP-02 · 제외 조건·코드 판정·1차 판정 (54행)
  SUP-04 · 재판정·추천과 RFQ 대상 저장 (58행)
