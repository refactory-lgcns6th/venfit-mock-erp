<div align="center">

<img src="docs/images/brand/banner.png" alt="venfit-mock-erp · Ven:Fit ERP 연동 테스트베드" width="100%">

<br>

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-per%20service-003B57?logo=sqlite&logoColor=white)
![Kafka](https://img.shields.io/badge/Kafka-outbox-231F20?logo=apachekafka&logoColor=white)
![Kubernetes](https://img.shields.io/badge/kind-Kubernetes-326CE5?logo=kubernetes&logoColor=white)
![Argo CD](https://img.shields.io/badge/Argo%20CD-GitOps-EF7B4D?logo=argo&logoColor=white)

**Re:Factory 5조 최종 프로젝트 벤핏(Ven:Fit)이 고객사 ERP와 어떻게 이어지는지, 고객사 ERP 두 곳을 직접 띄워 시연하고 검증하는 저장소입니다.**

[한눈에 보기](#한눈에-보기) · [화면](#화면-둘러보기) · [구조](#어떻게-이어지나) · [빠른 시작](#빠른-시작) · [매뉴얼](#사용-매뉴얼) · [문서](#문서) · [협업](#협업-규칙)

</div>

> [!NOTE]
> 모든 회사·사람·거래처·금액은 가상 데이터입니다. 화면은 실제 ERP의 배치를 참고했지만 제품 이름이나 로고는 쓰지 않습니다.

## 한눈에 보기

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/images/vdf/v02-launchpad.png"><img src="docs/images/vdf/v02-launchpad.png" alt="VDF디스플레이 Launchpad"></a>
<h3>VDF디스플레이</h3>
<b>mock 고객사 ERP · SAP S/4HANA형 구매</b><br>
구매요청 → 2단계 승인 → 견적요청 메일 발송(RFQ 발행) → 공급사 견적 → 낙찰 → 구매 오더. 마이크로서비스 5개, 회사 전용 Kafka.<br>
<sub>직원 화면 <code>:8100</code> · 연동 gateway <code>:8101</code>(OData, Keycloak 토큰) · <a href="mock_companies/README.md#직원-화면">mock_companies</a></sub>
</td>
<td width="50%" valign="top">
<a href="docs/images/dodam/d02-rfq-compare.png"><img src="docs/images/dodam/d02-rfq-compare.png" alt="도담푸드 견적접수비교"></a>
<h3>도담푸드</h3>
<b>mock 고객사 ERP · 국산 ERP형 구매·입고</b><br>
청구품의 → 결재 → 견적요청 → 견적접수비교·단가확정 → 발주 → 입고·검사·재고 반영. 사번 × 사업장 × 메뉴 × 행위 권한.<br>
<sub>직원 화면 <code>:8200</code> · 연동 gateway <code>:8201</code>(Keycloak 토큰) · <a href="mock_companies/README.md#직원-화면">mock_companies</a></sub>
</td>
</tr>
</table>

## 무엇을 만들었나

- **Ven:Fit이 붙을 고객사 ERP를 진짜처럼.** VDF(SAP S/4HANA형)과 도담(국산 ERP형)은 서로 모르는 두 회사입니다. DB, Kafka, 네트워크, 권한 모델이 모두 따로이고, 직원은 ERP 계정으로 로그인해 실제 ERP 화면 배치를 따른 화면을 씁니다.
- **Ven:Fit 전용 연동 gateway 하나.** 회사마다 gateway가 허용 목록에 있는 경로만 엽니다. Ven:Fit은 Keycloak이 발급한 ERP용 토큰(`Authorization: Bearer`)으로 그 직원의 권한만 씁니다. Ven:Fit이 쓰는 일은 구매요청 등록, 견적요청 메일(VDF), 공급사 견적 기록, 업체 선정(VDF 낙찰·도담 단가확정), 조회입니다. 승인·발주·입고는 회사 직원이 합니다. 같은 외부 참조로 다시 보내면 한 번만 처리합니다.
- **마이크로서비스와 이벤트.** 서비스 10개(회사마다 기준정보·구매·메일/입고·gateway·web)가 각자 DB를 갖고, 조회는 내부 API로, 상태 변화는 트랜잭셔널 아웃박스를 거친 Kafka 이벤트로 알립니다. 같은 이벤트가 두 번 와도 한 번만 반영합니다.
- **GitOps 배포.** kind 클러스터에 Argo CD가 회사별 네임스페이스로 배포하고, NetworkPolicy로 회사끼리 막습니다. 로컬에서도 `pip install -r mock_companies/requirements.txt`만 설치하면 같은 주소에 뜹니다.
- **업무 규칙은 서버가 지킵니다.** 잔량 초과 발주, 입고된 발주의 취소(이중 구매), 재고 중복 반영, 수정 전 견적으로 발주, 다른 사업장 권한 부여 같은 실수를 막고, 각각 자동 테스트로 재현합니다.

## 화면 둘러보기

<details open>
<summary><b>VDF디스플레이</b> · 로그온 → Launchpad → 목록 → 상세</summary>
<br>

| | |
| :---: | :---: |
| <img src="docs/images/vdf/v01-logon.png" alt="VDF 로그온"> | <img src="docs/images/vdf/v02-launchpad.png" alt="VDF Launchpad"> |
| ERP 계정 로그온 | Launchpad 앱 타일 |
| <img src="docs/images/vdf/v03-pr-list.png" alt="VDF 구매 요청 관리 목록"> | <img src="docs/images/vdf/v04-pr-detail.png" alt="VDF 구매요청 상세"> |
| 구매 요청 관리 목록 (필터 바, 10자리 번호) | 구매요청 상세 (진행 단계, 탭, 기록) |

</details>

<details open>
<summary><b>도담푸드</b> · 로그인 → 견적접수비교 → 단가확정 → 발주</summary>
<br>

| | |
| :---: | :---: |
| <img src="docs/images/dodam/d01-login.png" alt="도담 로그인"> | <img src="docs/images/dodam/d02-rfq-compare.png" alt="도담 견적접수비교"> |
| 회사코드·사번 로그인 | 견적접수비교 (공급사 응답 비교) |
| <img src="docs/images/dodam/d03-price-fix.png" alt="도담 단가확정"> | <img src="docs/images/dodam/d04-order-load.png" alt="도담 발주등록 확정 건 불러오기"> |
| 단가확정 (업체 선정) | 발주등록에서 확정 건 불러오기 |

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
  VF -- "Keycloak 토큰 · 구매요청, 견적 메일, 견적·낙찰, 조회" --> GG
  VF -- "Keycloak 토큰 · 청구품의, 견적·단가확정, 조회" --> DG
```

- VDF와 도담은 **서로 모르는 두 회사**입니다. 각자 연동 gateway 하나로만 Ven:Fit과 이어집니다.
- 인증, 허용 경로, 문서번호, 멱등, 오류 형식은 [Ven:Fit 연동 계약](mock_companies/docs/venfit-integration.md)에 있습니다.

## 빠른 시작

Python 3.11 이상과 `mock_companies/requirements.txt` 설치가 필요합니다. 저장소 루트에서 실행합니다.

| 단계 | 실행 | 열기 |
| --- | --- | --- |
| 의존성 설치 (최초 1회) | `pip install -r mock_companies\requirements.txt` | — |
| VDF + 도담 실행 | `python -B mock_companies\run.py --reset --demo` | http://127.0.0.1:8100 · http://127.0.0.1:8200 |

- 시연 계정으로 로그인합니다. 비밀번호는 모두 `Demo!2026`입니다([계정 표](mock_companies/README.md#계정)).
- mock ERP는 `--demo`를 빼면 회사와 본사 관리자 계정(비밀번호 같음)만 있는 **빈 ERP**로 시작합니다. Docker(`mock_companies` 폴더에서 `docker compose up --build`)나 kind + Argo CD(`mock_companies\deploy\local-up.ps1`)로도 같은 주소에 뜹니다.
- 연동 gateway 호출에는 `ERP_TOKEN_ISSUER` 설정이 필요합니다(비어 있으면 직원 화면은 되지만 연동 호출은 502). 공개키 주소가 다르면 `ERP_TOKEN_JWKS_URL`, VDF CSRF 서명 키는 `VDF_CSRF_KEY`를 줍니다.
- 두 회사의 포트가 겹치지 않아 함께 띄울 수 있습니다.

## 사용 매뉴얼

화면 캡처로 따라 하는 팀원용 PDF입니다. 원본(HTML)은 [`docs/manuals/src/`](docs/manuals/src/)에 있습니다.

| 매뉴얼 | 내용 |
| --- | --- |
| [mock ERP 실행·사용 설명서](docs/manuals/mock-erp-manual.pdf) | VDF·도담 실행(run.py, Docker, kind), 로그인과 계정, 화면별 업무, Ven:Fit 연동 인증 |

## 문서

| 문서 | 내용 |
| --- | --- |
| [mock_companies/README.md](mock_companies/README.md) | 실행, 계정, 직원 화면, 구조, Kafka 이벤트 |
| [mock_companies/docs/venfit-integration.md](mock_companies/docs/venfit-integration.md) | Ven:Fit 연동 계약 (인증, 허용 경로, 예시, 멱등, 오류, mock 가정) |
| [docs/README.md](docs/README.md) | docs 폴더 안내 (매뉴얼, 이미지, 법령 원문) |

## 저장소 구조

```text
venfit-mock-erp/
├── mock_companies/        VDF·도담 mock ERP (마이크로서비스, Kafka, kind·Argo CD)
│   ├── vdf/ · dodam/    회사별 서비스: 기준정보 · 구매 · 메일|입고 · gateway · web
│   ├── kit/               공통 HTTP 서버·DB·토큰 검증·이벤트(아웃박스) 도구
│   ├── deploy/            k8s 매니페스트, Argo CD Application, kind 스크립트
│   ├── docs/              Ven:Fit 연동 계약
│   └── tests/
└── docs/
    ├── manuals/           ERP별 사용 매뉴얼 PDF + 원본(src/)
    ├── images/            README·매뉴얼 화면 캡처와 로고(brand/)
    └── law_file/          법령 공식 원문 보관본
```

## 준비물과 포트

- **Python 3.11 이상**, SQLite 3.37 이상(Python에 포함). 토큰 검증에 `PyJWT[crypto]`(`PyJWT`, `cryptography`)를 쓰며, `mock_companies/requirements.txt`로 설치합니다(컨테이너 Kafka 연결용 `kafka-python` 포함).
- mock_companies를 Docker나 kind로 띄울 때만 Docker Desktop, kind, kubectl, PowerShell 7이 필요합니다.

| 사용처 | 포트 |
| --- | --- |
| VDF디스플레이 | 8100 화면 · 8101 연동 gateway · 8111–8113 내부 서비스 |
| 도담푸드 | 8200 화면 · 8201 연동 gateway · 8211–8213 내부 서비스 |

## 테스트

```bat
cd mock_companies && python -B -m unittest discover -s tests -t . -v && cd ..
```

## 협업 규칙

| 폴더 | 담당 |
| --- | --- |
| `mock_companies/` | 반정욱 |

- `종류/이슈번호/내용`(예: `feat/12/login-api`) 브랜치에서 작업하고 `main`에 PR로만 합칩니다. 이슈·PR은 [org `.github` 레포](https://github.com/refactory-lgcns6th/.github)의 템플릿을 따릅니다.
- 다른 사람 폴더를 고쳐야 하면 먼저 담당자에게 알립니다.

<div align="center">
<br>
<img src="docs/images/brand/logo.svg" alt="" width="40">
<br>
<sub>로고는 Ven:Fit의 콜론(:)을 두 ERP가 각자 통로 하나로 꽂히는 플러그로 그렸습니다 · <a href="docs/images/brand/logo.md">로고 이야기</a></sub>
</div>
