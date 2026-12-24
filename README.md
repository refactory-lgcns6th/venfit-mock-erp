<div align="center">

<img src="docs/images/brand/banner.png" alt="venfit-mock-erp · Ven:Fit ERP 연동 테스트베드" width="100%">

<br>

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![stdlib](https://img.shields.io/badge/dependencies-stdlib%20only-2ea44f)
![SQLite](https://img.shields.io/badge/SQLite-per%20service-003B57?logo=sqlite&logoColor=white)
![Kafka](https://img.shields.io/badge/Kafka-outbox-231F20?logo=apachekafka&logoColor=white)
![Kubernetes](https://img.shields.io/badge/kind-Kubernetes-326CE5?logo=kubernetes&logoColor=white)
![Argo CD](https://img.shields.io/badge/Argo%20CD-GitOps-EF7B4D?logo=argo&logoColor=white)

**Re:Factory 5조 최종 프로젝트 벤핏(Ven:Fit)이 고객사 ERP와 어떻게 이어지는지, ERP 네 곳을 직접 띄워 시연하고 검증하는 저장소입니다.**

[한눈에 보기](#한눈에-보기) · [화면](#화면-둘러보기) · [구조](#어떻게-이어지나) · [빠른 시작](#빠른-시작) · [매뉴얼](#사용-매뉴얼) · [문서](#문서) · [협업](#협업-규칙)

</div>

> [!NOTE]
> 모든 회사·사람·거래처·금액은 가상 데이터입니다. 화면은 실제 ERP의 배치를 참고했지만 제품 이름이나 로고는 쓰지 않습니다.

## 한눈에 보기

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/images/vdf/g03-rfq-compare.png"><img src="docs/images/vdf/g03-rfq-compare.png" alt="VDF디스플레이 견적 비교"></a>
<h3>VDF디스플레이</h3>
<b>mock 고객사 ERP · Odoo 18형 구매</b><br>
구매요청 → 2단계 승인 → 견적요청서(유형 4종) → 공급사별 발송·견적 비교 → 발주. 마이크로서비스 5개, 회사 전용 Kafka.<br>
<sub>직원 화면 <code>:8100</code> · Ven:Fit API <code>:8101/api</code> · <a href="mock_companies/README.md#VDF디스플레이-b형">mock_companies</a></sub>
</td>
<td width="50%" valign="top">
<a href="docs/images/dodam/d02-req.png"><img src="docs/images/dodam/d02-req.png" alt="도담푸드 청구품의등록"></a>
<h3>도담푸드</h3>
<b>mock 고객사 ERP · K-ERP형 구매·입고</b><br>
청구품의 → 결재 → 견적요청·비교 → 발주 → 입고·검사·재고 반영. 사번 × 사업장 × 메뉴 × 행위 권한.<br>
<sub>직원 화면 <code>:8200</code> · Ven:Fit API <code>:8201/erp</code> · <a href="mock_companies/README.md#도담푸드-k-erp형">mock_companies</a></sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="docs/images/erp-first/work-compare.png"><img src="docs/images/erp-first/work-compare.png" alt="ERP_first 벤핏 Work 견적 비교"></a>
<h3>ERP_first</h3>
<b>기존 시연 · ERP + 벤핏 Chat·Work 한 서버</b><br>
자연어 요청 접수, 견적요청·비교·ERP 전달, 시연 메일함, 법령 검토, 현장 입고·검수.<br>
<sub>화면 <code>:8765</code> · <a href="ERP_first/README.md">ERP_first</a></sub>
</td>
<td width="50%" valign="top">
<a href="docs/images/narugyeol/compare.png"><img src="docs/images/narugyeol/compare.png" alt="나루결 ERP 공급사 견적 비교"></a>
<h3>나루결 ERP</h3>
<b>A안 · 문서 분리형 구매 ERP</b><br>
구매요청·견적요청·공급사 견적·발주를 각각의 전표로. RFQ 메일 로컬 큐, Ven:Fit 조회 API.<br>
<sub>화면 <code>:8768</code> · <a href="ERP_second/README.md">ERP_second</a></sub>
</td>
</tr>
</table>

## 무엇을 만들었나

- **Ven:Fit이 붙을 고객사 ERP를 진짜처럼.** VDF(Odoo 18형)과 도담(K-ERP형)은 서로 모르는 두 회사입니다. DB, Kafka, 네트워크, 인증이 모두 따로이고, 직원 화면은 실제 ERP 화면 배치를 따릅니다.
- **Ven:Fit 전용 외부 API 하나.** 회사마다 gateway가 허용 목록에 있는 경로만 엽니다. Ven:Fit이 쓰는 곳은 **PR 등록**과 **추천 견적 전송** 두 곳뿐이고, 승인·발주 확정·입고는 회사 직원이 합니다. 응답을 못 받고 다시 보내도 요청 키로 한 번만 처리되고, VDF는 견적 내용을 받아 회신 견적으로 기록합니다(수행계획서 v1.0, 실제 ERP 방식 기준).
- **마이크로서비스와 이벤트.** 서비스 10개(회사마다 기준정보·구매·메일/입고·gateway·web)가 각자 DB를 갖고, 조회는 내부 API로, 상태 변화는 트랜잭셔널 아웃박스를 거친 Kafka 이벤트로 알립니다. 같은 이벤트가 두 번 와도 한 번만 반영합니다.
- **GitOps 배포.** kind 클러스터에 Argo CD가 회사별 네임스페이스로 배포하고, NetworkPolicy로 회사끼리 막습니다. 로컬에서는 `pip install` 없이 표준 라이브러리만으로 같은 주소에 뜹니다.
- **업무 규칙은 서버가 지킵니다.** 잔량 초과 발주, 입고된 발주의 취소(이중 구매), 재고 중복 반영, 수정 전 견적으로 발주, 다른 사업장 권한 부여 같은 실수를 막고, 각각 자동 테스트로 재현합니다.

## 화면 둘러보기

<details open>
<summary><b>VDF디스플레이</b> · 구매요청 → 견적요청 → 견적 비교 → 발주</summary>
<br>

| | |
| :---: | :---: |
| <img src="docs/images/vdf/g01-pr-list.png" alt="VDF 구매요청 목록"> | <img src="docs/images/vdf/g06-rfq-compose.png" alt="VDF 견적요청 메일 작성"> |
| 구매요청 목록과 상세 (상태 바, 잔량) | 견적요청 메일 작성 |
| <img src="docs/images/vdf/g04-pr-venfit.png" alt="VDF Ven:Fit 추천"> | <img src="docs/images/vdf/g07-po-award.png" alt="VDF 회신 견적으로 발주"> |
| Ven:Fit이 보낸 추천 견적 (1·2순위) | 회신 견적으로 부분 발주, 합계 792,000원 |

</details>

<details open>
<summary><b>도담푸드</b> · 청구품의 → 결재 → 발주 → 입고</summary>
<br>

| | |
| :---: | :---: |
| <img src="docs/images/dodam/d01-home.png" alt="도담 HOME 업무흐름"> | <img src="docs/images/dodam/d04-inbox.png" alt="도담 추천견적접수"> |
| HOME 업무흐름 (상자를 누르면 그 화면) | Ven:Fit 추천견적접수 → 이 거래처로 발주 작성 |
| <img src="docs/images/dodam/d06-order.png" alt="도담 발주등록"> | <img src="docs/images/dodam/d10-receiving.png" alt="도담 입고처리"> |
| 발주등록 (발주서 인쇄, 종결처리) | 입고처리 (검사 합격 후 재고 반영) |

</details>

<details>
<summary><b>ERP_first</b> · 벤핏 Chat·Work와 ERP를 한 서버로</summary>
<br>

| | |
| :---: | :---: |
| <img src="docs/images/erp-first/login.png" alt="ERP_first 시연 계정 로그인"> | <img src="docs/images/erp-first/dashboard.png" alt="ERP_first 구매 운영 대시보드"> |
| 시연 계정 5개로 로그인 | 구매 운영 대시보드 |
| <img src="docs/images/erp-first/work-requests.png" alt="ERP_first 벤핏 Work"> | <img src="docs/images/erp-first/receipt.png" alt="ERP_first 현장 입고·검수"> |
| 벤핏 Work와 시나리오 안내 | 현장 입고·검수 |

<sub>API 키 없이 찍은 화면입니다. 자연어 접수와 법령 답변은 <code>ANTHROPIC_API_KEY</code>가 있어야 합니다.</sub>

</details>

<details>
<summary><b>나루결 ERP</b> · 전표를 나누고 링크로 잇는 A안</summary>
<br>

| | |
| :---: | :---: |
| <img src="docs/images/narugyeol/list.png" alt="나루결 구매요청 조회"> | <img src="docs/images/narugyeol/rfq.png" alt="나루결 견적요청 상세"> |
| 구매요청 조회 | 견적요청과 공급사 메일 |
| <img src="docs/images/narugyeol/po.png" alt="나루결 발주서"> | <img src="docs/images/narugyeol/request-remaining.png" alt="나루결 원본 요청 잔량"> |
| 출처 견적이 남는 발주서 | 원본 요청의 발주 수량과 잔량 |

</details>

## 어떻게 이어지나

```mermaid
flowchart LR
  VF["Ven:Fit<br/>(이 저장소 밖)"]
  subgraph G["VDF디스플레이"]
    GG["gateway :8101<br/>Ven:Fit 허용 경로만"] --> GS["기준정보 · 구매 · 메일"]
    GW["web :8100<br/>직원 화면"] --> GS
    GS -. 상태 변화 .- GK[("Kafka")]
  end
  subgraph D["도담푸드"]
    DG["gateway :8201<br/>Ven:Fit 허용 경로만"] --> DS["기준정보 · 구매 · 입고"]
    DW["web :8200<br/>직원 화면"] --> DS
    DS -. 상태 변화 .- DK[("Kafka")]
  end
  VF -- "PR 등록, 추천 견적 전송, 조회" --> GG
  VF -- "PR 등록, 추천 견적 전송, 조회" --> DG
```

- VDF와 도담은 **서로 모르는 두 회사**입니다. 각자 외부 API 하나로만 Ven:Fit과 이어집니다.
- ERP_first와 나루결은 한 서버에 화면·API·SQLite를 담은 시연용 ERP입니다. 나루결은 Ven:Fit 백엔드용 읽기 전용 조회 API를 엽니다.
- 주소, 헤더, 허용 경로, 오류 형식, 워크북과 다른 점은 [Ven:Fit 연결 대응표](mock_companies/docs/venfit-integration.md)에 있습니다.

## 빠른 시작

Python 3.11 이상만 있으면 됩니다. 저장소 루트에서 실행합니다.

| ERP | 실행 | 열기 |
| --- | --- | --- |
| VDF + 도담 | `python -B mock_companies\run.py --reset --demo` | http://127.0.0.1:8100 · http://127.0.0.1:8200 |
| ERP_first | `python -B ERP_first\server.py --setup` 후 `python -B ERP_first\server.py` | http://127.0.0.1:8765 |
| 나루결 ERP | `python -B ERP_second\server.py --setup` 후 `python -B ERP_second\server.py` | http://127.0.0.1:8768 |

- 로그인 대신 화면에서 계정이나 사번을 고릅니다.
- mock ERP는 `--demo`를 빼면 회사와 관리자 계정만 있는 **빈 ERP**로 시작합니다. Docker(`docker compose up --build`)나 kind + Argo CD(`mock_companies\deploy\local-up.ps1`)로도 같은 주소에 뜹니다.
- 포트가 겹치지 않아 네 ERP를 함께 띄울 수 있습니다.

## 사용 매뉴얼

화면 캡처로 따라 하는 팀원용 PDF입니다. 원본(HTML)은 [`docs/manuals/src/`](docs/manuals/src/)에 있습니다.

| 매뉴얼 | 내용 |
| --- | --- |
| [mock ERP 실행·사용 설명서](docs/manuals/mock-erp-manual.pdf) | VDF·도담 실행(run.py, Docker, kind), 계정, 화면별 업무, Ven:Fit 연결 |
| [ERP_first 실행·사용 매뉴얼](docs/manuals/erp-first-manual.pdf) | 실행과 API 키, 계정, Chat·Work 견적 처리, 입고·검수, 시연 시나리오 |
| [나루결 ERP 실행·사용 매뉴얼](docs/manuals/narugyeol-manual.pdf) | 실행, 계정, 구매요청부터 부분 발주까지, Ven:Fit 조회 API |

## 문서

| 문서 | 내용 |
| --- | --- |
| [mock_companies/README.md](mock_companies/README.md) | mock ERP 전체 설명: 기준정보, 직원 화면, 구조, Kafka 이벤트, 회사별 API |
| [mock_companies/docs/venfit-integration.md](mock_companies/docs/venfit-integration.md) | Ven:Fit 연결 대응표 |
| [ERP_first/README.md](ERP_first/README.md) · [SYSTEM_FLOW.md](ERP_first/SYSTEM_FLOW.md) | 기존 시연 ERP의 실행, 데이터 구조, 화면·버튼별 API |
| [ERP_second/README.md](ERP_second/README.md) · [MANUAL.md](ERP_second/MANUAL.md) | 나루결 ERP 실행과 인수인계 |
| [docs/README.md](docs/README.md) | docs 폴더 안내 (매뉴얼, 이미지, 법령 원문) |
| [docs/agent-log.md](docs/agent-log.md) | AI 작업 기록 |

## 저장소 구조

```text
venfit-mock-erp/
├── mock_companies/        VDF·도담 mock ERP (마이크로서비스, Kafka, kind·Argo CD)
│   ├── vdf/ · dodam/    회사별 서비스: 기준정보 · 구매 · 메일|입고 · gateway · web
│   ├── kit/               공통 HTTP 서버·DB·이벤트(아웃박스) 도구
│   ├── deploy/            k8s 매니페스트, Argo CD Application, kind 스크립트
│   ├── docs/              Ven:Fit 연결 대응표
│   └── tests/
├── ERP_first/             기존 시연: ERP + 벤핏 Chat·Work·메일함·법령 (한 서버)
├── ERP_second/            나루결 ERP: 문서 분리형 A안 (한 서버)
└── docs/
    ├── manuals/           ERP별 사용 매뉴얼 PDF + 원본(src/)
    ├── images/            README·매뉴얼 화면 캡처와 로고(brand/)
    ├── law_file/          법령 공식 원문 보관본 (ERP_first 법령 검토가 읽음)
    └── agent-log.md
```

## 준비물과 포트

- **Python 3.11 이상**, SQLite 3.37 이상(Python에 포함). 세 폴더 모두 표준 라이브러리만 씁니다. mock_companies의 Docker 이미지만 Kafka 연결에 `kafka-python`을 설치합니다.
- mock_companies를 Docker나 kind로 띄울 때만 Docker Desktop, kind, kubectl, PowerShell 7이 필요합니다.
- ERP_first의 자연어 접수·법령 기능만 `ANTHROPIC_API_KEY`가 필요합니다(`ERP_first/.env.example` → `.env.local`). 키와 `.env.local`은 커밋하지 않습니다.

| 사용처 | 포트 |
| --- | --- |
| VDF디스플레이 | 8100 화면 · 8101 Ven:Fit API · 8111–8113 내부 서비스 |
| 도담푸드 | 8200 화면 · 8201 Ven:Fit API · 8211–8213 내부 서비스 |
| ERP_first | 8765–8767 |
| 나루결 ERP | 8768 |

## 테스트

```bat
cd mock_companies && python -B -m unittest discover -s tests -t . -v && cd ..
python -B -m unittest discover -s ERP_first/tests -v
python -B -m unittest discover -s ERP_second/tests -v
```

## 협업 규칙

| 폴더 | 담당 |
| --- | --- |
| `mock_companies/` | 반정욱 |
| `ERP_first/` | yhi9839 |
| `ERP_second/` | kmg8187 |

- `종류/이슈번호/내용`(예: `feat/12/login-api`) → `develop` → `main` 순서로 PR로만 합칩니다. 이슈·PR은 [org `.github` 레포](https://github.com/refactory-lgcns6th/.github)의 템플릿을 따릅니다.
- 다른 사람 폴더를 고쳐야 하면 먼저 담당자에게 알립니다.
- AI가 한 작업은 [docs/agent-log.md](docs/agent-log.md)에 남깁니다.

<div align="center">
<br>
<img src="docs/images/brand/logo.svg" alt="" width="40">
<br>
<sub>로고는 Ven:Fit의 콜론(:)을 두 ERP가 각자 통로 하나로 꽂히는 플러그로 그렸습니다 · <a href="docs/images/brand/logo.md">로고 이야기</a></sub>
</div>
