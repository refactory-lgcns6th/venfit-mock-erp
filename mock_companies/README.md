# mock 회사 ERP (마이크로서비스)

> 처음이라면 [팀원용 실행·사용 설명서 (PDF)](../docs/manuals/mock-erp-manual.pdf)부터 보세요.

벤핏이 연결될 **고객사 구매 ERP 두 곳**입니다. 시연 시나리오만 담은 mock이 아니라, 빈 상태에서 관리자가 기준정보를 등록하고 직원이 구매 업무를 하는 ERP 자체입니다. 두 ERP 모두 마이크로서비스로 구축됐다고 가정합니다. 두 회사는 서로 모르는 별개 회사이고, API 주소·인증 방식·문서 번호 체계·DB가 모두 다릅니다. 벤핏 서비스 자체는 이 폴더에 없습니다.

회사마다 입구가 둘입니다.

- **Ven:Fit 외부 API (gateway)**: 벤핏이 붙는 유일한 주소입니다. [대응표](docs/venfit-integration.md)에 있는 경로만 열고, 발주 확정·승인·입고 같은 ERP 내부 업무는 404로 막습니다.
- **직원용 진입점 (web)**: 회사 직원이 쓰는 입구입니다. 모든 업무 경로를 내부 서비스로 넘깁니다.

| 회사 (가상) | ERP 모델 | Ven:Fit 외부 API | 직원용 | 서비스 |
| --- | --- | --- | --- | --- |
| **VDF디스플레이** `vdf/` | 신규 B안 (Odoo 참고, 상태 전환형). 구매요청·견적요청서는 Ven:Fit 가상 고객사 양식·정책 | `http://127.0.0.1:8101/api` | 화면 [`http://127.0.0.1:8100`](http://127.0.0.1:8100), API `/api` | 기준정보 8111 · 구매 8112 · 메일 8113 |
| **도담푸드** `dodam/` | K-ERP 참고 모델 (청구품의 → 견적요청 → 발주 → 입고·검사·재고) | `http://127.0.0.1:8201/erp` | 화면 [`http://127.0.0.1:8200`](http://127.0.0.1:8200), API `/erp` | 기준정보 8211 · 구매 8212 · 입고 8213 |

회사·거래처·사업자번호·이메일은 모두 가상 데이터입니다. 처음 데이터는 아래 "처음 데이터와 기준정보"를 보세요.

## 실행 (Windows cmd 기준)

Python 3.11 이상만 있으면 됩니다. 외부 패키지가 없어서 `pip install`이 필요 없습니다. 저장소 루트에서 실행합니다.

```bat
python -B mock_companies\run.py --reset
python -B mock_companies\run.py --reset --demo
```

첫 줄은 빈 ERP(회사 + 관리자 계정, 비밀번호 `Demo!2026`)로, 둘째 줄은 시연 데이터(PR-1042 등)를 넣어 시작합니다. 기존 VDF·도담 구매 DB는 견적 접수 스키마로 자동 갱신됩니다. 데이터 보존이 필요하면 `--reset` 없이 실행하세요. `--reset`은 DB를 지우고 다시 만들고, `--demo`는 DB를 새로 만들 때만 시연 데이터를 넣습니다. 이어서 실행할 때는 `--reset`을 빼면 됩니다. 한 회사만 띄우려면 `run.py vdf` 또는 `run.py dodam`, 서비스 하나만 띄우려면 `run.py vdf.purchase`를 씁니다(환경변수 `MOCK_ERP_SERVICE`로도 지정). DB는 `mock_companies\data\`에 서비스마다 하나씩 생깁니다.

테스트는 서비스 10개를 빈 포트에 띄워 시나리오를 돌립니다. 벤핏이 하는 단계는 Ven:Fit 외부 API로, ERP 담당자가 하는 단계는 직원용 진입점으로 부릅니다.

```bat
cd mock_companies
python -B -m unittest discover -s tests -t . -v
```

Docker로 띄우려면 `mock_companies` 폴더에서 `docker compose up --build`를 실행합니다. 시연 데이터를 넣으려면 볼륨이 빈 상태에서 `MOCK_ERP_DEMO=1`을 줍니다(cmd: `set MOCK_ERP_DEMO=1`). 이미지는 서비스마다 하나씩(`mock-erp/{회사}-{서비스}:dev`, 10개) 만들고, 각 이미지에는 그 서비스 코드만 들어갑니다. 회사마다 네트워크가 분리되어 있어 바깥에는 Ven:Fit API(8101, 8201)와 직원용(8100, 8200) 포트만 열립니다.

### k8s(kind) + Argo CD로 띄우기

Docker, kind, kubectl, PowerShell 7이 있어야 합니다. `mock_companies` 폴더에서 실행합니다.

```powershell
.\deploy\local-up.ps1          # 빈 ERP
.\deploy\local-up.ps1 -Demo    # 시연 데이터를 넣어 시작
kind delete cluster --name mock-erp
```

- 스크립트가 하는 일:
  1. 클러스터 `mock-erp`가 없으면 만듭니다.
  2. 이미지 10개를 빌드해 Kafka 이미지와 함께 클러스터에 넣습니다.
  3. Argo CD(v3.6.4)를 설치하고 회사마다 Application을 하나씩 만듭니다.
  4. Application이 Healthy가 될 때까지 기다렸다가 주소와 Argo CD admin 비밀번호를 출력합니다.
- 주소는 compose·`run.py`와 같습니다(8100/8101/8200/8201). Ven:Fit 쪽 설정을 바꿀 필요가 없습니다.
- Argo CD는 이 저장소의 `develop` 브랜치에서 `mock_companies/deploy/k8s/{회사}`를 읽어 맞춥니다(자동 sync, prune, selfHeal). 다른 브랜치를 보게 하려면 `-Revision 브랜치이름`을 줍니다.
- 코드를 고친 뒤에는 `-ImagesOnly`로 이미지만 다시 넣고 파드를 재시작합니다. 이미지는 저장소가 아니라 로컬에서 빌드하기 때문입니다.
- 시연 데이터는 서비스 PVC가 비어 있을 때만 들어갑니다. 빈 ERP로 되돌리려면 클러스터를 지우고 다시 띄웁니다.

| 파일 | 내용 |
| --- | --- |
| `deploy/k8s/{회사}/` | 네임스페이스 `mock-vdf`/`mock-dodam`. Kafka StatefulSet, 서비스마다 Deployment(replicas 1, SQLite라 `Recreate`) + PVC + Service, 키·토큰 Secret(시연용 값) |
| `deploy/k8s/{회사}/networkpolicy.yaml` | 네임스페이스 안끼리만 호출합니다. 바깥에서는 gateway와 web만 들어옵니다. 다른 회사 네임스페이스의 서비스나 Kafka는 부를 수 없습니다 |
| `deploy/argocd/{회사}.yaml` | Argo CD Application |
| `deploy/kind/cluster.yaml` | NodePort 30100/30101/30200/30201을 127.0.0.1의 8100/8101/8200/8201로 엽니다 |

## 처음 데이터와 기준정보

새 DB에는 `bootstrap.sql`의 행만 들어갑니다. 나머지는 관리자가 직원용 화면의 기준정보 메뉴나 API로 등록합니다.

| | VDF디스플레이 | 도담푸드 |
| --- | --- | --- |
| 처음 있는 것 | 회사 `C01`, 본사 `HQ`, 관리팀, 관리자 `C01/HQ/admin`(역할 `admin`), 단위 `EA`, 메일 템플릿 `RFQ`(견적요청)·`PO`(발주서) | 본사 사업장 `HQ`, 관리자 사번 `E0001`(`HQ`에서 `MST/manage`) |
| 기준정보 API | `GET`·`PUT /api/master/admin/{종류}` | `GET`·`PUT /erp/master/sites/{site}/admin/{종류}` |
| 종류 | `plants` `departments` `members` `units` `items` `suppliers` `contacts` `prices` `stock` | `sites` `employees` `permissions` `items` `vendors` `prices` `policies` |
| 누가 | 역할 `admin` | 그 사업장에서 `MST/manage` 권한이 있는 사번 |
| 조직·사원 목록 | `GET /api/master/accounts` | `GET /erp/master/accounts` |

- `PUT`은 등록과 수정을 같이 합니다. 키가 같은 행이 있으면 보낸 열만 고칩니다.
- VDF `members`와 도담 `employees`에서 `locked`를 설정하거나 `password`로 비밀번호를 초기화합니다. 비밀번호는 쓰기 전용입니다. 초기화하거나 잠그면 그 사용자의 기존 직원 세션과 도담 연동(OAPI) 세션은 다음 요청에서 끊깁니다. 도담 사원 행에는 사업장이 없어서 비밀번호 초기화와 잠금 변경은 본사(`HQ`) 관리자만 합니다.
- 시연 없이 새로 만든 DB에도 본사 관리자(VDF `admin`, 도담 `E0001`)는 비밀번호 `Demo!2026`으로 로그인할 수 있습니다. 로그인한 뒤 비밀번호를 바꾸세요. 업그레이드한 기존 DB의 계정에는 비밀번호가 없습니다. 아래 명령을 `mock_companies`에서 실행해 사용할 ERP의 본사 관리자 비밀번호를 먼저 설정합니다. 기본 DB 경로를 바꿨다면 해당 파일 경로를 넣습니다. 관리자로 로그인한 뒤 다른 사원의 비밀번호를 설정할 수 있습니다.

  ```powershell
  python -B -c "import sqlite3; from getpass import getpass; from kit.auth import hash_secret; db=sqlite3.connect('data/vdf-master.sqlite3'); db.execute('UPDATE member SET password_hash=? WHERE login=?', (hash_secret(getpass()), 'admin')); db.commit()"
  python -B -c "import sqlite3; from getpass import getpass; from kit.auth import hash_secret; db=sqlite3.connect('data/dodam-master.sqlite3'); db.execute('UPDATE employee SET password_hash=? WHERE company_code=? AND employee_id=?', (hash_secret(getpass()), 'D01', 'E0001')); db.commit()"
  ```

- 옛 VDF DB에 사업장만 다른 같은 로그인이 있으면 기준정보 서비스가 DB를 갱신하기 전에 멈추고 그 로그인을 알려 줍니다. 한쪽 로그인을 바꾸거나(구매·메일 DB의 요청자·작성자도 함께) `--reset`으로 DB를 새로 만듭니다.
- 기준정보는 지우지 않습니다. 지난 거래가 참조하기 때문입니다.
- 도담에서 사업장이 정해진 행(사업장, 권한, 구매단계설정)은 그 사업장의 관리자나 본사(`HQ`) 관리자만 고칩니다. 한 사업장 관리자가 다른 사업장의 권한을 줄 수는 없습니다.
  - 거래처는 `active`로 막습니다.
  - 도담 구매 단계 설정은 고치는 대신 새 버전을 만듭니다(같은 버전은 409).
- 도담 **견적요청정책**(RFQ 유형별 항목 수준, 회사 전체 하나)은 구매 서비스가 가지고 기준정보 관리 권한으로 바꿉니다: `GET`·`PUT /erp/purchase/sites/HQ/admin/rfq-policy` `{note, require: {키: "OROO"}, respond: {...}}`.
  - 수준은 일반 물품/단가계약/설비·자산/주문제작 순서의 한 글자입니다. R 필수, O 선택, C 해당 시 필수, - 쓰지 않음이고, 모든 항목을 보내야 합니다.
  - 저장할 때마다 새 버전이 되고 고치지 않습니다. 견적요청서는 만든 때의 버전(`policy_version`)을 남기고, 공급사 응답도 그 버전으로 검사합니다.
  - 빈 ERP는 기동할 때 `policy.py`의 정책 문서 기본값으로 버전 1을 만듭니다.
  - 도담 권한만 회수할 수 있습니다: `DELETE .../admin/permissions?site_code=&employee_id=&menu_code=&action_code=`
- 연결된 코드(사업장·부서·단위·품목·거래처)가 없으면 409와 함께 무엇을 먼저 등록할지 알려 줍니다.
- 이 경로들은 Ven:Fit 외부 API 허용 목록에 없어서 게이트웨이에서 404입니다.
- 시연 데이터(`seed.sql`)는 `--demo`나 `VDF_SEED=1`, `DODAM_SEED=1`일 때만 들어갑니다. 테스트는 시연 데이터를 켜고 돕니다.
- 시연 데이터는 실제로 몇 달 쓴 ERP처럼 넣었습니다.
  - VDF: 2026-06-02~12-16 여섯 달 치. OLED 패널 공장 자재 60품목(`MAT-` 자재코드: 설비 예비품·클린룸·공정 소모품·유틸리티·전기), 거래처 20(1곳은 거래 중지·구매조직 차단), 단가 106(10/1 재계약으로 바뀐 단가 포함), 구매요청 66(인천·평택·아산, 발주까지 끝난 55건, 견적 뒤 취소·반려·회신 대기 포함), 견적요청서 60, 공급사별 발송 건 106(발주 63·취소 34·회신 대기 6·작성 3), 회신 견적 76, 입고 75, 발송 메일 141, 받은 메일 130
    - VDF 시드 세 파일(`vdf/master`·`purchase`·`mail`의 `seed.sql`)은 생성기로 만듭니다. 직접 고치지 말고 `vdf/make_seed.py`를 고친 뒤 다시 만들고 테스트를 돌립니다. 같은 생성기면 몇 번을 돌려도 결과가 같습니다.

      ```cmd
      cd mock_companies
      python -B -m vdf.make_seed
      python -B -m dodam.make_seed
      python -B -m unittest discover -s tests -t . -v
      ```

  - 도담: 식품 공장 위생·포장·부자재 품목 42, 거래처 20(1곳 사용 안 함), 단가 103, 청구품의 81(작성·상신·승인·반려·종결, 발주까지 끝난 54건), 견적요청서 52, 공급사 응답 112, 단가확정 89, 발주 75(취소 2), 입고 109(입고의뢰·검사·재고 반영)
    - 도담 시드 세 파일(`dodam/master`·`purchase`·`receiving`의 `seed.sql`)은 표시선 위가 손으로 쓴 고정값이고, 아래는 `python -B -m dodam.make_seed`가 새로 씁니다.
  - 인수인계서 시나리오(PR-1042, QP20261201001)는 그대로 들어 있습니다.
  - 가상 고객사 구매요청서 예시(VDF 아산 제1공장 `PR-1043`, TFE 증착기 보전 부품 3품목 중 1개는 미등록 자재)와 RFQ 작성 정책 §9 예시(`RFQ-20261207-001`, 일반 물품 견적)가 들어 있습니다.

## 직원용 화면

직원용 주소를 열어 VDF는 사용자 ID, 도담은 회사코드 `D01`과 사번으로 로그인합니다. 도담은 로그인한 사원에게 권한이 있는 사업장을 고를 수 있습니다. 세션은 30분 동안 요청이 없으면 만료됩니다. 도담의 사용자 표시를 눌러 연동 API 인증키를 발급 또는 재발급할 수 있습니다. 새 키의 평문은 발급 화면에서 한 번만 볼 수 있습니다. 직원용 주소의 `POST`·`PUT`·`DELETE`는 본문이 없어도 `Content-Type: application/json`이어야 하고, 아니면 415입니다(같은 호스트의 다른 앱 페이지가 보내는 단순 요청을 막습니다).

### 시연 계정

직원용 계정의 초기 비밀번호는 모두 `Demo!2026`입니다.

| ERP | 회사 | 사업장 | 역할별 사용자 ID 또는 사번 |
| --- | --- | --- | --- |
| VDF | C01 | HQ | 관리자 `admin` |
| VDF | C01 | IC | 요청자 `kim`, `jang`, `song`, `ryu` · 구매 `park`, `yoo` · 승인 `jung`, `ahn`, `oh`, `bae`, `choi` · 관리자 `admin_ic` |
| VDF | C01 | PT | 요청자 `kwon`, `lim` · 구매 `lee` · 승인 `moon`, `noh`, `seo` · 관리자 `admin_pt` |
| VDF | C01 | AS | 요청자 `M12345`, `M12377` · 구매 `P10031` · 승인 `M10021`, `P10007` · 관리자 `admin_as` |
| VDF | C02 | IC | 요청자 `c02_request` · 구매 `han` · 승인 `c02_approve` · 관리자 `c02_admin` |
| VDF | C01 | IC | 연동조회 `VENFIT_COMM` (Basic 인증 비밀번호 `Comm!2026`, 회사 전체 사업장 조회만, 직원 화면 로그인 불가) |
| 도담 | D01 | HQ | 관리자 `E0001` |
| 도담 | D01 | IC | 요청자 `E1001` · 구매 `E2001` · 승인 `E2002` · 자재 `E3001` · 품질 `E3002` · 관리자 `E0002` |
| 도담 | D01 | AS | 요청자 `E9002` · 구매 `E9001` · 승인 `E9003` · 자재 `E9004` · 관리자 `E0003` |
| 도담 | D01 | HQ, IC, AS | 연동조회 `E0900` (시연 API 인증키 `E0900-DEMO-KEY`, 직원 비밀번호 없음) |

두 화면은 **실제 ERP의 공개 화면을 기준**으로 배치와 기능을 맞췄습니다. 제품 이름·로고·색은 쓰지 않고 배치만 따랐습니다. 기능도 실제 ERP에 있는 것만 넣었고, Ven:Fit만을 위한 개념(ERP 접수번호 같은 것)은 넣지 않았습니다.

| | VDF디스플레이 | 도담푸드 |
| --- | --- | --- |
| 구매요청·견적요청 항목 | Ven:Fit 가상 고객사 구매요청서 양식(문서유형, 제목, 요청 부서, 구매 담당 조직, 품목별 납기·설비, 2단계 승인, 첨부)과 견적요청서(RFQ) 작성 정책(유형 4종, 유형별 필수·선택·조건부 항목, 부분 견적·대체품). 정책 표는 `purchase/policy.py` | 같은 양식과 정책. 결재는 K-ERP처럼 한 번이고 결재이력을 남깁니다. 유형별 항목 수준은 관리자가 **견적요청정책** 화면에서 바꿉니다(기본값은 `policy.py`, 바꿀 때마다 새 버전) |
| 근거 | Odoo 18 구매 앱 공식 문서: [Requests for quotation](https://www.odoo.com/documentation/18.0/applications/inventory_and_mrp/purchase/manage_deals/rfq.html), [Call for tenders](https://www.odoo.com/documentation/18.0/applications/inventory_and_mrp/purchase/manage_deals/calls_for_tenders.html) | 뉴젠 K-ERP 공개 제안서: p.17 구매 흐름, p.19 공통 화면, p.48 그리드, p.51 종결관리 |
| 배치 | SAP Fiori형: 위 셸 바(메뉴·사업장·계정), 이동 경로 + 필터 줄, 건수 줄 + 신규가 붙은 목록(견적요청은 보낼 것·회신 대기 타일), 상세(머리에 제목·주 동작·핵심 값·진행 단계, 본문 탭, 오른쪽 변경 기록). | 왼쪽 트리 메뉴, 열린 화면 탭 + 툴바(조회·신규·저장·인쇄·닫기), 회사·사업장·사원 줄과 화면 기능 버튼, 조회조건, 왼쪽 목록 + 오른쪽 상세 탭, 아래 안내 줄 |
| 업무 | 구매요청 등록 → 1차 승인(요청 부서 팀장) → 2차 승인(구매팀) → 견적요청서 작성(유형별 항목, 여러 PR 품목) → 공급사 추가 → 이메일로 보내기 → 회신 견적 등록(부분·대체품·유형별 응답) → 품목별 비교 → 이 견적으로 발주(미등록 자재는 자재코드 지정). 견적 없이 발주 확정, 발주서 이메일·인쇄, 취소, Ven:Fit 추천 보기 | 청구품의등록·상신 → 청구품의승인(결재 의견, 승인·반려) → 견적요청등록(발송 처리) → 견적접수비교(응답 등록, 이 견적으로 발주) 또는 발주등록(단가 이력에서 선택) → 발주서 출력, 종결처리 → 입고처리(입고의뢰·입고 → 검사 → 재고 반영). 추천견적접수에서 바로 발주 작성 |
| 기준정보 | 사업장, 부서, 사용자(역할), 단위, 품목, 거래처, 거래처 담당자, 단가, 재고 참고 | 사업장, 사원, 권한(부여·회수), 품목, 거래처, 단가, 구매단계설정(새 버전), 견적요청정책(새 버전) |

실제 ERP에 있어서 더한 기능:

- **VDF 발주 확정** (Odoo의 Confirm Order): 회신 견적 없이 견적요청에서 바로 발주합니다. `POST /purchase/purchase-orders/{id}/confirm`
  - 단가는 그 공급사 단가표에서 고릅니다. 오늘 유효하고 최소 주문 수량이 발주 수량 이하인 것 중, 최소 주문 수량이 가장 큰 것(같으면 싼 것)입니다.
  - 납기는 오늘 + 납기 일수입니다. 세율은 10%로 고정입니다(`shortcut:`).
  - 쓸 수 있는 단가가 없는 줄이 있으면 409와 함께 회신 견적을 등록하라고 알려 줍니다.
- **VDF 발주서 이메일** (Odoo의 Send PO by Email): 메일 템플릿 `PO`를 씁니다. `POST /mail/documents {order_id, template: "PO"}`
  - 발주 상태에서만 만들 수 있습니다. Ven:Fit 외부 API로는 만들기·승인·발송 모두 403입니다.
- **도담 발주서 출력과 종결처리 창** (K-ERP 발주서, 종결관리): 결재란이 있는 발주서를 인쇄하고, 종결일자·종결사유 창으로 발주와 청구품의를 종결합니다. 서버 API는 그대로입니다.

화면 규칙과 근거:

- 지금 어느 단계이고 다음에 누가 무엇을 하는지 늘 보여 주고, 오류는 서버가 준 원인과 다음 할 일을 그대로 보여 줍니다. 근거: [Babaian et al. (2014)](https://www.scitepress.org/Papers/2014/50990/50990.pdf)의 진행 안내·오류 설명 원칙.
- 앞 단계에서 정해진 값은 다시 입력받지 않습니다. 근거: [Topi et al. (2005)](https://www.scitepress.org/Papers/2005/25223/25223.pdf)가 지적한 반복 입력 문제.
  - 견적 수량은 RFQ 수량으로 채웁니다.
  - 발주 수량은 잔량이나 Ven:Fit 추천 수량으로, 단가는 고른 거래처의 단가 이력으로 채웁니다.
  - 입고 수량은 미도착 수량으로 채웁니다.
- 다른 서비스가 이벤트로 반영하는 결과(메일 발송 → RFQ 발송됨, 재고 반영 → 발주의 재고반영 수량)는 작업 직후 한 번 더 읽어 보여 줍니다.
- 도담 입고처리는 검사 필수 사업장에서 검사 전인 입고를 "검사 대기"로 보여 주고, 검사 뒤에만 재고 반영 버튼을 냅니다(라인 상태 API의 `inspection_required`).
- 팀원용 실행·사용 설명서(화면 캡처 포함): [docs/manuals/mock-erp-manual.pdf](../docs/manuals/mock-erp-manual.pdf). 원본 HTML은 `docs/manuals/src/mock-erp.html`입니다.

## 구조

```
mock_companies/
├─ run.py              실행기 (전체 / 회사별 / 서비스 하나)
├─ kit/web.py          두 회사가 함께 쓰는 작은 HTTP·SQLite 도구 (표준 라이브러리)
├─ vdf/              VDF디스플레이
│  ├─ gateway/         Ven:Fit 외부 API. 직원 OAuth와 통신 사용자 Basic, OData·메일 허용 경로
│  ├─ web/             직원용 진입점. 모든 업무 경로를 내부 서비스로 넘김
│  ├─ master/          조직·사용자·거래처·품목·단가·예시 재고 + 기준정보 관리(/admin)
│  ├─ purchase/        구매요청 → 공급사별 RFQ → 회신 견적 → 추천 견적 수신 → 발주 전환
│  └─ mail/            견적요청 메일 초안·발송 승인·로컬 발송 큐
├─ dodam/              도담푸드
│  ├─ gateway/         Ven:Fit 외부 API. Bearer 토큰 검사, 대응표 경로만 /erp/{master|purchase|receiving}/... 로 넘김
│  ├─ web/             직원용 진입점. 모든 업무 경로를 내부 서비스로 넘김
│  ├─ master/          사업장·사번 권한·품목·거래처·단가 이력·구매 단계 설정 + 기준정보 관리(/admin)
│  ├─ purchase/        청구품의 → 견적요청·응답 → 발주(단가 출처 5종) + 추천 견적 접수함 + 견적요청정책(버전)
│  └─ receiving/       입고의뢰 → 입고 → 검사 → 재고 반영
├─ tests/              게이트웨이 경유 E2E 테스트
├─ Dockerfile          서비스 하나의 코드만 담는 이미지 (ARG COMPANY, SERVICE)
└─ docker-compose.yml  회사별 네트워크 분리
```

설계 원칙은 다음과 같습니다.

- **서비스마다 DB 하나.** 원본 DDL에서 다른 서비스 테이블을 가리키던 FK는 지우고, 앱이 그 서비스의 내부 API로 확인합니다. 같은 서비스 안의 FK는 그대로 둡니다.
- **내부 API는 밖으로 안 나갑니다.** `/internal/...` 경로는 회사 안 서비스끼리만 부르고, 게이트웨이가 404로 막습니다.
- **재시도에 안전합니다.** 추천 견적 수신·메일 발송 승인은 승인 키로, 재고 반영은 입고 번호로 중복을 막습니다. 같은 키로 다시 보내면 처음 결과를 돌려줍니다.
- **수량은 1/1000 단위 정수, 금액은 원 단위 정수.** 응답에는 사람이 읽는 수량(`requested`, `remaining` 등)과 정수값(`*_milli`)을 같이 줍니다.

## 서비스 사이 통신: API와 Kafka 이벤트

- **조회·검증은 서비스 API(동기)** 로 합니다. 사용자·권한 확인, 품목·거래처·단가 확인, 입고 전 발주 라인 확인처럼 지금 답이 필요한 일입니다. 서비스마다 `/internal/...` 경로가 있고, 게이트웨이와 직원용 진입점은 이 경로를 막습니다.
- **이미 일어난 상태 변화는 Kafka 이벤트(비동기)** 로 알립니다. 회사마다 Kafka가 따로 있고(`vdf-kafka`, `dodam-kafka`), 토픽 이름에도 회사 접두사가 붙습니다. Ven:Fit은 Kafka에 붙지 않습니다.

| 토픽 | 이벤트 | 보내는 서비스 | 받는 서비스 → 하는 일 |
| --- | --- | --- | --- |
| `vdf.mail.events` | `MailDispatched` | 메일 (RFQ 메일 첫 발송 성공) | 구매 → RFQ 문서 `draft → sent` |
| `vdf.purchase.events` | `PurchaseOrderAwarded`, `PurchaseOrderConfirmed`, `PurchaseOrderCancelled` | 구매 (회신 견적으로 발주, 단가표로 발주 확정, 취소) | 메일 → 아직 안 보낸 견적요청 메일을 `closed`로 바꿈(승인·발송·수정 409). 취소면 발주서 메일도 닫음 |
| `dodam.receiving.events` | `StockPosted` | 입고 (재고 반영) | 구매 → 발주 라인의 `posted`(재고 반영 수량) 갱신 |

동작 방식(`kit/events.py`):

- 보내는 쪽은 상태를 바꾸는 트랜잭션 안에서 `outbox_event` 테이블에 이벤트를 씁니다(트랜잭셔널 아웃박스).
- 릴레이가 이 이벤트를 Kafka로 보냅니다. 롤백된 변경은 이벤트도 나가지 않고, Kafka가 잠시 죽어 있어도 이벤트를 잃지 않습니다.
- 받는 쪽은 `processed_event`에 이벤트 ID를 같은 트랜잭션에서 기록합니다. 그래서 같은 이벤트가 다시 와도 한 번만 반영합니다.
- `KAFKA_BOOTSTRAP_SERVERS`가 없으면(로컬 `run.py`, 테스트) 같은 프로세스 안의 큐로 보냅니다. 그래서 pip 설치 없이 돕니다. 컨테이너 이미지는 `kafka-python`(`requirements.txt`)을 씁니다.
- 실패한 이벤트는 성공할 때까지 다시 시도합니다(DLQ 없음, 코드의 `shortcut:` 주석 참고).

## VDF디스플레이 (B형)

직원용 화면은 ERP 계정으로 로그인합니다. Ven:Fit은 직원별 SAP형 OAuth 2.0 자격을 사용합니다. 발급과 CSRF 절차는 [연동 인증](docs/venfit-integration.md#연동-인증)을 참고하세요.

| 계정 | 역할 | 용도 |
| --- | --- | --- |
| `C01/IC/kim` | requester | 인천 설비팀. 본인 요청만 보임 |
| `C01/IC/jung` · `ahn` · `oh` | approver | 인천 설비팀·생산팀·품질팀 팀장. 자기 부서 요청의 1차 승인 |
| `C01/IC/park` | buyer | 인천 구매. 견적요청서, 회신 견적, 추천 견적 수신, 발주 |
| `C01/IC/choi` | approver | 인천 구매팀. 2차 승인 |
| `C01/PT/moon` · `seo` | approver | 평택 설비팀 1차 승인 · 평택 구매팀 2차 승인 |
| `C01/AS/M12345` | requester | 아산 제1공장 설비보전팀 김민준. `PR-1043` 요청자 |
| `C01/AS/M10021` · `P10007` | approver | 아산 설비보전팀 1차 승인(이성민) · 아산 구매팀 `P100` 2차 승인(박지현) |
| `C01/AS/P10031` | buyer | 아산 구매팀 박민수. `RFQ-20261207-001` 담당 |
| `C01/PT/lee` | buyer | 다른 사업장 (평택). 인천 요청이 안 보여야 함 |
| `C02/IC/han` | buyer | 다른 회사 (VDF소재). 인천 요청이 안 보여야 함 |

아래 경로는 직원용(8100)에서 모두 열리고, Ven:Fit 외부 API(8101)에서는 [대응표](docs/venfit-integration.md) 경로만 열립니다.

시드 구매요청 `PR-1042`: 증발원 도가니 `MAT-100101` 10개 + 증발원 플랜지 가스켓 `MAT-100102` 20개, 상태 `10 등록`.

1차 승인은 PR의 요청 부서 승인자만, 2차 승인은 사업장의 구매 담당 조직(기준정보 사업장의 `purchasing_dept`, 기본 `PUR`) 승인자만 할 수 있습니다. 다른 부서 승인자는 403입니다.

| 작업 | 경로 (`/api` 뒤) |
| --- | --- |
| 구매요청 목록·상세 (품목별 요청·발주·잔량) | `GET /purchase/purchase-requests`, `GET /purchase/purchase-requests/PR-1042`. 요청 키로 찾기 `?external_id=` |
| 구매요청 등록 | `POST /purchase/purchase-requests` `{need_by, reason, lines:[{item_code, qty}]}`. 선택: `title`, `doc_type`, `remark`, `attachments`, 품목별 `need_by`·`equipment`·`note`, 미등록 자재는 `item_name`·`specification`·`uom`, 요청 키 `external_id`(같은 키로 다시 보내면 409와 처음 `request_key`) |
| 1차 승인 / 2차 승인 (approver) | `POST /purchase/purchase-requests/{key}/review`, `/approve` `{comment}` |
| 작성 정책 (유형별 항목 표) | `GET /purchase/rfq-policy` |
| 견적요청서 작성·목록·상세 | `POST /purchase/rfqs` `{rfq_type, title, due_at, lines:[{request_key, request_line, qty, ...}], attrs, suppliers}`, `GET /purchase/rfqs`, `GET /purchase/rfqs/{id}` |
| 공급사 추가 (공급사별 발송 건) | `POST /purchase/rfqs/{id}/suppliers` `{suppliers:[{supplier:"V01"}]}` |
| 일반 물품 견적요청 바로 만들기 | `POST /purchase/purchase-requests/{key}/rfqs` `{suppliers:[{supplier:"V01"}, {supplier:"V02"}]}` (예전 경로 그대로, PR 전 품목) |
| 첨부 내려받기 | `GET /purchase/attachments/{id}` |
| 견적요청·발주 목록 | `GET /purchase/purchase-orders?state=draft,sent` (`state`는 `draft`·`sent`·`purchase`·`cancel`을 쉼표로) |
| 메일 초안 → 수정 → 승인 → 발송 | `POST /mail/documents {order_id, template}` (`RFQ` 기본, 발주서는 `PO`), `PUT /mail/documents/{id}`, `POST .../approve {approval_key, revision}`, `POST .../dispatch {outcome}` |
| 메일함 (직원 화면만): 받은 메일 / 보낸 메일 | 받은 메일(공급사 회신) `GET /mail/inbox` (최근 것부터, `?order_id=`로 그 문서의 회신만), `GET /mail/inbox/{id}`, `POST /mail/inbox/{id}/read`. 실제 수신은 없고 시연 데이터만 있음. 보낸 메일 `GET /mail/documents` (`?order_id=` 없으면 사업장 전체, 회신 수 `replies`) |
| 회신 견적 등록 / 비교 | `POST /purchase/purchase-orders/{id}/offers`, `GET /purchase/purchase-requests/{key}/offers` |
| **추천 견적 수신** (발주 안 만듦) | `POST /purchase/quote-handoffs` `{request_key, approval_key, selection_reason, offer_ids:[1순위, 2순위]}` 또는 `offer_ids` 대신 견적 내용 `offers:[{supplier, external_number, valid_till, lines:[{request_line, offered_qty, unit_minor, tax_bp, delivery_on}]}]`(견적요청서·회신 견적을 ERP가 만듦). 응답·목록(`GET /purchase/quote-handoffs?request_key=`)에 ERP 접수번호 `receipt_no`(`QH-YYYYMMDD-NNN`) |
| 회신 견적으로 발주 (ERP 구매 담당자) / 취소 | `POST /purchase/purchase-orders/{id}/award {offer_id, lines:[{order_line, qty, item_code}]}`, `/cancel`. 미등록 자재 줄은 `item_code`가 없으면 409 |
| 견적 없이 발주 확정 (단가표) | `POST /purchase/purchase-orders/{id}/confirm` |
| 기준정보·발주 이력 | `GET /master/items` (포장 `pack_uom_code`·`pack_qty_milli`), `/master/suppliers` (`active`), `/master/prices?item=&on=`, `GET /purchase/purchase-history?item=` (약속 납기 `delivery_on`. 시연 데이터에 지난 확정 발주 3건) |

cmd에서 확인하는 예:

```bat
curl -s -u VENFIT_COMM:Comm!2026 "http://127.0.0.1:8101/sap/opu/odata/sap/API_PRODUCT_SRV/A_Product"
```

## 도담푸드 (K-ERP형)

직원용 화면은 ERP 계정으로 로그인합니다. Ven:Fit은 직원별 API 인증키로 OAPI 세션을 발급합니다. 사업장은 경로에 포함되며 권한은 사번 × 사업장 × 메뉴 × 행위로 판단합니다.

| 사번 | 인천(IC) 권한 |
| --- | --- |
| `E1001` 생산팀 | 청구품의 등록·조회 |
| `E2001` 구매팀 | 청구품의 조회, 견적요청 등록·조회, 발주 등록·조회·종결, 추천 견적 접수, 기준정보 조회 |
| `E2002` 구매 승인 | 청구품의 승인·반려·종결, 견적요청 조회 |
| `E3001` 자재팀 | 입고의뢰·입고·재고 반영 |
| `E3002` 품질팀 | 입고검사 |
| `E9001` 안성 구매 | 인천 권한 없음 (안성 AS 사업장만, 안성 견적요청 등록 포함) |

아래 경로는 직원용(8200)에서 모두 열리고, Ven:Fit 외부 API(8201)에서는 [대응표](docs/venfit-integration.md) 경로만 열립니다.

시드 청구품의 `QP20261201001`(승인 완료): 위생 밸브 SV-50 10개 + 페룰 가스켓 FG-50 20개. 인천은 입고의뢰 없이 입고하고 검사는 필수, 안성은 입고의뢰가 필수이고 검사는 생략입니다.

| 작업 | 경로 (`/erp` 뒤) |
| --- | --- |
| 청구품의 목록·상세 (요청·발주·잔량) | `GET /purchase/sites/IC/approval-requests`, `.../approval-requests/{no}`. 연계 키로 찾기 `?interface_key=` |
| 청구품의 등록·상신·승인·반려·종결 | `POST /purchase/sites/IC/approval-requests` (선택 연계 키 `interface_key`: 같은 키로 다시 보내면 409와 처음 `request_no`), `.../{no}/submit`, `/approve`, `/reject`, `/close {reason}` |
| **추천 견적 접수** (발주 안 만듦) | `POST /purchase/sites/IC/quote-inbox` `{handoff_key, request_no, selection_reason, offers:[...]}` (같은 `handoff_key`로 내용이 다르면 409). 응답·목록(`GET .../quote-inbox?request_no=`)에 ERP 접수번호 `receipt_no`(`QI` + 날짜 + 순번) |
| 작성 정책 · 견적요청서 작성·목록·상세 | `GET /purchase/sites/IC/rfq-policy`, `POST /purchase/sites/IC/rfqs` `{rfq_type, title, due_at, lines:[{source_request, source_line, qty, ...}], attrs, vendors}`, `GET .../rfqs`, `.../rfqs/{no}` |
| 거래처 추가 · 발송 처리 · 응답 등록 | `POST .../rfqs/{no}/vendors`, `.../vendors/{v}/sent`, `.../vendors/{v}/responses` `{quote_no, valid_till, lines:[{line_no, offered_qty, unit_price_minor, delivery_on}]}` (다시 보내면 다음 회차) |
| 발주 (단가 출처 `item`·`vendor`·`last_item`·`last_vendor`·`quote`) | `POST /purchase/sites/IC/purchase-orders`, `GET .../purchase-orders/{no}`, `/cancel`, `/close`. `quote`는 `quote_response`·`quote_line`을 주고 같은 거래처·최신 회차·유효기한 안·같은 품의 품목·응답 수량 이하만 받습니다. 미등록 품목 줄은 `item_code`를 같이 줍니다 |
| 첨부 내려받기 | `GET /purchase/sites/IC/attachments/{id}` |
| 입고의뢰·입고·검사·재고 반영 | `POST /receiving/sites/IC/advices`, `/receipts`, `/receipts/{po}/{line}/{gr}/inspection`, `.../post` |
| 발주 라인 단계별 수량 | `GET /receiving/sites/IC/orders/{po}/lines/{line}/status` |
| 기준정보·발주 이력 | `GET /master/sites/IC/items` (포장단위 `pack_uom_code`·입수량 `pack_qty_milli`), `/vendors` (사용여부 `use_yn` Y/N), `/prices?item=&on=`, `/me`, `GET /purchase/sites/IC/purchase-history` (입고 반영 `received`·`last_received_at`) |

```bat
curl -s "http://127.0.0.1:8201/erp/purchase/sites/IC/approval-requests/QP20261201001?SESSION_ID=발급받은_세션_ID"
```

K-ERP 참고 DDL이 막지 못하던 규칙을 앱에서 강제합니다: 과입고 금지, 입고의뢰 필수 설정, 검사 필수 설정에서 검사 전 재고 반영 금지, 재고 중복 반영 금지, 단가 버전의 품목·거래처·유효기간 일치, 직전단가의 품목·거래처 일치, 종결된 문서의 후속 입력 금지, 입고가 있는 발주의 취소 금지(종결로 끝냄), 재고 반영 뒤 검사 금지. 공백 종결 사유도 거절합니다.

## 원본 모델과 다른 점

- **VDF:** 메일·첨부는 메일 서비스, `code_detail`(구매요청 상태 코드)은 구매 서비스로 옮겼습니다. 사람 이름 칸(`member.name`)과 견적 수신 시각, 발주 확정자 칸, 발주 확정 일시 칸(`purchase_order.confirmed_at`)을 더했습니다.
- **VDF·도담 공통 (2026-12-07):** 가상 고객사 구매요청서 양식과 RFQ 작성 정책을 따르려고 구매요청 칸(문서유형, 제목, 부서, 구매 담당 조직, 비고, 품목별 납기·설비·비고, 미등록 자재)과 `attachment`, 견적요청서(`rfq`, `rfq_line`, `rfq_attr`), 응답 유형별 항목 테이블을 더했습니다. VDF는 공급사별 `purchase_order`를 발송 건으로 그대로 쓰고 `rfq_id`로 견적요청서에 잇습니다. 도담은 `rfq_vendor`(발송 처리), `rfq_response`(회차)와 결재이력 `approval_request_event`를 더했습니다.
- **도담:** K-ERP 참고 모델에는 견적 테이블이 없어서, 벤핏의 15번 단계(추천 견적 전송)가 들어갈 자리로 `quote_inbox`(+`quote_inbox_line`)를 더했습니다. 접수만 하고 발주는 만들지 않습니다. 사번 이름을 보여 주려고 `employee`도 더했습니다. 이 둘은 벤핏 쪽과 합의가 필요한 **임시 설계**입니다.
- 실제 SMTP 발송, 운영 인증(SSO), 운영 배포는 범위 밖입니다.

벤핏 팀이 연결할 때 볼 대응표는 [docs/venfit-integration.md](docs/venfit-integration.md)에 있습니다.
