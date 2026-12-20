# Ven:Fit 화면 목업

벤핏 채팅형 구매 업무 앱 목업입니다. 대화에서 VDF mock ERP를 조회하고, 카드 버튼으로 구매요청 등록·메일 발송·ERP 기록을 실행합니다.

- 화면 디자인: 확정 시안(`venfit-ui-proposal`)의 레이아웃·컴포넌트와 세 화면 모드(기본·라이트·다크)
- 명세 대비 점검: [docs/명세_대비_점검.md](docs/명세_대비_점검.md)

## 실행

Node 22.18 이상과 VDF mock ERP가 필요합니다. ERP 견적요청 메일을 발송하려면 Mailpit SMTP도 실행합니다. VDF의 기본 SMTP 주소는 `127.0.0.1:1025`입니다.

```bash
# 1) 저장소 루트에서 VDF mock ERP (시연 데이터 포함)
python -B mock_companies/run.py vdf --reset --demo

# 2) 이 폴더에서
cd venfit_mockup
cp .env.example .env   # ANTHROPIC_API_KEY 채우기
npm install
npm run dev            # http://localhost:5180 (화면 + /api)
```

- `#/login`에서 회사 계정(김민준 요청자, 박민수 구매 담당자)을 골라 들어갑니다. VDF 시연 계정과 같습니다.
- 사이드바 아래 버튼으로 기본·라이트·다크 모드를 바꿉니다. 고른 모드는 브라우저에 저장됩니다.
- `npm run build && npm start`는 빌드한 화면과 /api를 한 포트(5180)에서 띄웁니다.
- 데스크톱 앱: 5180을 띄운 채로 `npm run desktop`. 앱 창에서 다른 앱으로 넘어가면 화면 오른쪽 아래에 마스코트가 나오고, 새 알림(회신·대기·확인)을 말풍선으로 띄웁니다. 마스코트나 말풍선을 누르면 앱 창으로 돌아갑니다. 다른 주소는 `VENFIT_URL`로 지정합니다.
- `node server/selfcheck.ts`는 VDF 시연 DB와 SMTP를 사용해 협상 흐름(견적 2회·선정 1회), 협상 생략 흐름(견적 1회·선정 1회), PR 등록을 점검합니다. 목업 저장 파일은 기본으로 임시 폴더에 생성합니다. VDF 시연 DB에는 실제 기록이 남습니다.

## 어떻게 움직이나

- **대화**: 사용자가 보낸 말을 Claude(`claude-opus-5-5`)가 받고, 도구로 VDF ERP를 조회하고 카드를 만듭니다(`server/agent.ts`). 응답 끝의 다음 할 일 버튼, 추천 칩, Tab 자동완성 후보도 Claude가 만듭니다.
- **ERP 기록**은 최초 유효 견적, 최종 유효 견적, 업체 선정 결과 순으로 카드에서 승인합니다. 협상을 생략하면 최종 카드에 ‘최초와 같음 · 추가 기록 없음’을 표시합니다. 승인 뒤 견적판이 바뀌면 재승인을 받습니다. 접수 카드에서 문서별 ERP 견적번호·차수·상태와 전체 수신 여부를 확인합니다. 발주서는 ERP 직원이 별도로 생성합니다.
- **VDF 연동**은 외부 게이트웨이(기본 8101)의 SAP형 OData와 ERP 메일 API를 사용합니다. 견적 쓰기는 `SupplierQuotationS4Request_In`, 선정 쓰기는 `RecordAward`, 접수 조회는 `A_IntegrationDocument`를 사용합니다. 응답을 잃으면 처음 쓴 외부 참조로 조회하거나 동일한 본문으로 재실행합니다.
- **업체 회신**은 VDF에서 견적요청 메일 초안 생성·승인·발송을 마친 뒤 ERP 받은 메일에서 가져옵니다. RFQ 번호와 연결 상태로 회신을 선별합니다. 줄마다 `단가: 98000`, `수량: 20`, `납기: 2026-12-30`, `결제 조건: 납품 후 30일`, `최소 주문 수량: 1` 형식으로 적힌 회신은 견적 비교에 반영합니다. 자유 형식의 본문과 첨부 파일명은 원문 카드에서 확인합니다.
- **시연 견적**은 `VENFIT_DEMO_REPLIES=1`일 때 ERP 발송이 확인된 메일에만 추가합니다. `VENFIT_REPLY_MS`는 주입 지연(기본 20초)입니다. 이 견적에는 시연 출처가 표시됩니다.
- **신규 업체**는 중앙 업체 DB 예시(`server/data/vendor-db.json`)에 표시합니다. ERP 견적요청의 수신자는 VDF에 등록된 거래처 연락처를 사용합니다.
- **법률 검토**: 저장소 `docs/law_file`의 조문 원문에서 찾아 인용합니다.
- **저장**: 대화, 발송함, 견적은 `server/data/store.json`(커밋 안 함)에 둡니다. 초기화는 `POST /api/reset`.
- 거절된 요청을 다른 모델로 다시 시도하는 server-side fallback(`fallbacks: "default"`, 베타)을 켜 두었습니다.

## 구조

```
venfit_mockup/
├─ shared/contract.ts     프론트·서버가 같이 쓰는 데이터 모양(세션, 메시지, 카드, 스트림 이벤트)
├─ server/                /api: agent(Claude·도구), actions(승인 버튼), vdf(ERP 어댑터), store, api(라우터), index(배포용)
├─ src/app/               실제 앱: 로그인, 첫 화면, 대화, 카드 렌더러, API 클라이언트
├─ src/components/        ChatScreen(셸), Sidebar(차례별 묶음·모드 전환), Composer(Tab 자동완성), Menu, ui
├─ src/styles/            app.css(기본 모드·레이아웃·컴포넌트), theme-team·light·dark.css(모드별 색)
└─ public/brand/          로고·파비콘·마스코트
```

## 화면을 고칠 때

- 대화 화면은 `ChatScreen`으로 감쌉니다. 결과는 `Card`·`KV`·표, 카드 버튼은 `Actions`, 다음 할 일은 `NextStep`(첫 버튼만 주 버튼)을 씁니다.
- 색은 CSS 변수만 씁니다. 기본 모드 값은 `app.css`, 라이트·다크 값은 `theme-*.css`에 있어서 새 색은 세 모드 모두에 정해야 합니다.
- 버튼은 세 모드 모두 단색이고, 그라데이션은 벤핏이 일하는 곳(작업 줄, 마스코트 둘레, 입력창 테두리, 채우는 중인 카드)에만 씁니다.
- 추천 칩은 `chips`(최대 3개), 빈 입력창 자동완성은 `predictions`로 줍니다. 칩 문장은 입력 중 자동완성 후보로도 쓰입니다.

## 알아 둘 점

- 모든 회사·사람·금액·메일 주소는 가상 데이터입니다. 결제 조건·최소 주문 수량, 견적 원본 문장, 진공그립텍 메일 전문은 피그마에 없어 예시로 채웠습니다.
- 법률 검토(10-F)의 조문 발췌는 저장소 `docs/law_file`의 하도급법 원문을 옮겼고, 판정 내용은 예시입니다.
- Pretendard는 CDN(jsDelivr)에서 불러옵니다.
