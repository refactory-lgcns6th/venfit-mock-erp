# mock 회사 ERP (마이크로서비스)

> 처음이라면 [팀원용 실행·사용 설명서 (PDF)](../docs/manuals/mock-erp-manual.pdf)부터 보세요. Ven:Fit 연동 계약(인증, 허용 경로, 문서번호, 멱등, 오류)은 [docs/venfit-integration.md](docs/venfit-integration.md) 한 곳에만 있습니다.

벤핏이 연결될 **고객사 구매 ERP 두 곳**입니다. 빈 상태에서 관리자가 기준정보를 등록하고 직원이 구매 업무를 하는 ERP 자체입니다. 두 회사는 서로 모르는 별개 회사이고, API 주소·권한 모델·문서 번호 체계·DB가 모두 다릅니다. 벤핏 서비스 자체는 이 폴더에 없습니다.

| 회사 (가상) | ERP 모델 | Ven:Fit 연동 gateway | 직원 화면 | 내부 서비스 |
| --- | --- | --- | --- | --- |
| **VDF디스플레이** `vdf/` | SAP S/4HANA형 (Fiori 화면, OData, Keycloak 토큰 + CSRF) | `http://127.0.0.1:8101` | [`http://127.0.0.1:8100`](http://127.0.0.1:8100) | 기준정보 8111 · 구매 8112 · 메일 8113 |
| **도담푸드** `dodam/` | 국산 ERP형 (Keycloak 토큰, 사번×메뉴×행위 권한) | `http://127.0.0.1:8201` | [`http://127.0.0.1:8200`](http://127.0.0.1:8200) | 기준정보 8211 · 구매 8212 · 입고 8213 |

회사·거래처·사업자번호·이메일은 모두 가상 데이터입니다.

## 실행 (Windows cmd 기준)

Python 3.11 이상이 필요합니다. 토큰 검증에 `PyJWT`·`cryptography`를 쓰므로 처음 한 번 의존성을 설치하고 저장소 루트에서 실행합니다.

```bat
pip install -r mock_companies\requirements.txt
python -B mock_companies\run.py --reset
python -B mock_companies\run.py --reset --demo
```

- 첫 줄은 의존성 설치, 둘째 줄은 빈 ERP(회사 + 본사 관리자 계정), 셋째 줄은 시연 데이터를 넣어 시작합니다.
- `--reset`은 DB를 지우고 다시 만듭니다. `--demo`는 DB를 새로 만들 때만 시연 데이터를 넣습니다. 이어서 실행할 때는 `--reset`을 뺍니다. 기존 DB는 기동할 때 새 스키마로 갱신됩니다. 폐지한 견적 접수함(`quote_inbox`·`quote_handoff`)의 기록은 옮기지 않고 지우므로, 필요하면 갱신 전에 DB 파일을 복사해 둡니다.
- 한 회사만 띄우려면 `run.py vdf` 또는 `run.py dodam`, 서비스 하나만 띄우려면 `run.py vdf.purchase`를 씁니다(환경변수 `MOCK_ERP_SERVICE`로도 지정).
- DB는 `mock_companies\data\`에 서비스마다 하나씩 생깁니다.
- 연동 gateway 환경변수:
  - `ERP_TOKEN_ISSUER`: Keycloak 토큰 발급자(`iss`) 주소. 비어 있으면 직원 화면은 되지만 연동 호출은 502입니다.
  - `ERP_TOKEN_JWKS_URL`: 공개키 목록 주소(선택). 비어 있으면 `ERP_TOKEN_ISSUER` 뒤에 `/protocol/openid-connect/certs`를 붙입니다. 컨테이너 안팎의 주소가 다를 때 따로 줍니다.
  - `VDF_CSRF_KEY`: VDF CSRF 서명 키(선택). 비어 있으면 기동마다 새로 만듭니다.
  - 사설 인증서 검증이 필요하면 표준 `SSL_CERT_FILE`을 씁니다.
- VDF 견적요청 메일 발송은 SMTP `127.0.0.1:1025`와 Mailpit API `http://127.0.0.1:8025`를 씁니다(`VDF_SMTP_HOST`·`VDF_SMTP_PORT`·`VDF_MAILPIT_URL`). 메일 서버를 띄우지 않으면 발송 결과가 `failed`입니다.
  - Docker로 띄울 때는 컨테이너에서 닿는 주소를 환경변수로 줍니다. Docker Desktop에서 이 컴퓨터의 Mailpit을 쓰면 `VDF_SMTP_HOST=host.docker.internal`, `VDF_MAILPIT_URL=http://host.docker.internal:8025`입니다. Linux 서버에서는 이 이름이 통하지 않을 수 있으니 컨테이너에서 닿는 Mailpit 주소를 줍니다.
  - k8s는 `deploy/k8s/vdf/kustomization.yaml`의 같은 값을 바꿔 push합니다. Argo CD는 로컬 파일이 아니라 원격 브랜치를 읽습니다.

테스트는 서비스를 빈 포트에 띄워 시나리오를 돌립니다. 벤핏이 하는 단계는 연동 gateway로, ERP 직원이 하는 단계는 직원 화면 진입점으로 부릅니다.

```bat
cd mock_companies
python -B -m unittest discover -s tests -t . -v
```

Docker로 띄우려면 `mock_companies` 폴더에서 `docker compose up --build`를 실행합니다. 시연 데이터를 넣으려면 볼륨이 빈 상태에서 `MOCK_ERP_DEMO=1`을 줍니다(cmd: `set MOCK_ERP_DEMO=1`). 이미지는 서비스마다 하나씩(`mock-erp/{회사}-{서비스}:dev`, 10개) 만들고, 각 이미지에는 그 서비스 코드만 들어갑니다. 회사마다 네트워크가 분리되어 있어 바깥에는 연동 gateway(8101, 8201)와 직원 화면(8100, 8200) 포트만 열립니다.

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
- 주소는 compose·`run.py`와 같습니다(8100/8101/8200/8201).
- Argo CD는 이 저장소의 `main` 브랜치에서 `mock_companies/deploy/k8s/{회사}`를 읽어 맞춥니다(자동 sync, prune, selfHeal). 다른 브랜치를 보게 하려면 `-Revision 브랜치이름`을 줍니다.
- 코드를 고친 뒤에는 `-ImagesOnly`로 이미지만 다시 넣고 파드를 재시작합니다. 이미지는 저장소가 아니라 로컬에서 빌드하기 때문입니다.
- 관리자 초기 비밀번호(`Demo!2026`)는 공개 저장소에 적힌 시연용 값입니다. 이 컴퓨터 밖에서 접속할 수 있게 띄우려면, 주소를 열기 전에 [관리자 비밀번호](#빈-erp의-관리자-비밀번호)와 시연 계정 비밀번호를 바꿉니다.
- 시연 데이터는 서비스 PVC가 비어 있을 때만 들어갑니다. 빈 ERP로 되돌리려면 클러스터를 지우고 다시 띄웁니다.

| 파일 | 내용 |
| --- | --- |
| `deploy/k8s/{회사}/` | 네임스페이스 `mock-vdf`/`mock-dodam`. Kafka StatefulSet, 서비스마다 Deployment(replicas 1, SQLite라 `Recreate`) + PVC + Service, 환경변수 ConfigMap |
| `deploy/k8s/{회사}/networkpolicy.yaml` | 네임스페이스 안끼리만 호출합니다. 바깥에서는 gateway와 web만 들어옵니다 |
| `deploy/argocd/{회사}.yaml` | Argo CD Application |
| `deploy/kind/cluster.yaml` | NodePort 30100/30101/30200/30201을 127.0.0.1의 8100/8101/8200/8201로 엽니다 |

## 계정

직원 화면은 ERP 자체 ID·비밀번호로 로그인합니다. VDF는 사용자 ID, 도담은 회사코드 `D01`과 사번을 넣습니다. 세션은 30분 동안 요청이 없으면 끝납니다.

### 시연 계정 (`--demo`)

직원 계정의 초기 비밀번호는 모두 `Demo!2026`입니다.

직원 로그인 ID는 두 ERP 모두 사번입니다. Ven:Fit은 ERP용 토큰의 `empNo`로 그 직원의 ERP 계정을 찾습니다. 본사 초기 관리자 `admin`과 연동 조회 `VENFIT_COMM`은 사람이 아닌 시스템 계정이라 사번이 없습니다.

| ERP | 회사 | 사업장 | 역할별 사번 |
| --- | --- | --- | --- |
| VDF | C01 | HQ | 관리자 `admin` |
| VDF | C01 | IC | 요청자 `M20101`, `M20201`, `M20301`, `M20401` · 구매 `P20101`, `P20102` · 승인 `M20102`, `M20202`, `M20302`, `M20402`, `P20103`(구매팀 2차) · 관리자 `A20001` |
| VDF | C01 | PT | 요청자 `M30101`, `M30201` · 구매 `P30101` · 승인 `M30102`, `M30202`, `P30102` · 관리자 `A30001` |
| VDF | C01 | AS | 요청자 `M12345`, `M12377` · 구매 `P10031` · 승인 `M10021`, `P10007` · 관리자 `A40001` |
| VDF | C02 | IC | 요청자 `M50101` · 구매 `P50101` · 승인 `M50102` · 관리자 `A50001` |
| VDF | C01 | IC | 연동 조회 `VENFIT_COMM` (조회 전용 토큰 `empNo`, 회사 전체 사업장 조회만, 직원 화면 로그인 불가) |
| 도담 | D01 | HQ | 관리자 `E0001` |
| 도담 | D01 | IC | 요청자 `E1001` · 구매 `E2001` · 승인 `E2002` · 자재 `E3001` · 품질 `E3002` · 관리자 `E0002` |
| 도담 | D01 | AS | 요청자 `E9002` · 구매 `E9001` · 승인 `E9003` · 자재 `E9004` · 관리자 `E0003` |
| 도담 | D01 | HQ, IC, AS | 연동 조회 `E0900` (조회 전용 토큰 `empNo`, 모든 사업장·메뉴 `read`만, 직원 비밀번호 없음) |

- VDF 권한은 역할(requester·buyer·approver·admin·reader) 하나로 정합니다. 요청자는 자기 구매요청만 봅니다. 1차 승인은 요청 부서 승인자, 2차 승인은 사업장 구매팀(`purchasing_dept`, 기본 `PUR`) 승인자만 합니다.
- 도담 권한은 사번 × 사업장 × 메뉴 × 행위로 줍니다. 관리자는 [권한설정] 화면에서 바꿉니다.
- 관리자가 비밀번호를 초기화하거나 계정을 잠그면 그 사용자의 직원 세션은 다음 요청에서 끊깁니다. 계정을 잠그면 연동 gateway 호출도 403으로 막힙니다. 도담 사원의 비밀번호 초기화·잠금은 본사(`HQ`) 관리자만 합니다. 사원 행에 사업장이 없기 때문입니다.
- 연동 인증(Keycloak ERP용 토큰, VDF CSRF)은 [연동 계약 2절](docs/venfit-integration.md#2-인증)에 있습니다.

### 빈 ERP의 관리자 비밀번호

새 DB에는 `bootstrap.sql`의 행만 들어갑니다. 본사 관리자(VDF `admin`, 도담 `E0001`)의 비밀번호는 `Demo!2026`입니다. 로그인한 뒤 바꿉니다.

| | VDF디스플레이 | 도담푸드 |
| --- | --- | --- |
| 처음 있는 것 | 회사 `C01`, 본사 `HQ`, 관리팀, 관리자 `admin`(역할 `admin`), 단위 `EA`, 메일 템플릿 `RFQ`·`PO` | 본사 사업장 `HQ`, 관리자 사번 `E0001`(`HQ`에서 `MST/manage`) |

업그레이드한 기존 DB의 계정에는 비밀번호가 없습니다. `mock_companies`에서 아래 명령으로 본사 관리자 비밀번호를 먼저 정합니다. 관리자로 로그인한 뒤 다른 직원의 비밀번호를 정합니다.

```powershell
python -B -c "import sqlite3; from getpass import getpass; from kit.auth import hash_secret; db=sqlite3.connect('data/vdf-master.sqlite3'); db.execute('UPDATE member SET password_hash=? WHERE login=?', (hash_secret(getpass()), 'admin')); db.commit()"
python -B -c "import sqlite3; from getpass import getpass; from kit.auth import hash_secret; db=sqlite3.connect('data/dodam-master.sqlite3'); db.execute('UPDATE employee SET password_hash=? WHERE company_code=? AND employee_id=?', (hash_secret(getpass()), 'D01', 'E0001')); db.commit()"
```

옛 시연 DB에는 연동에 쓰는 사번 계정(`M20101`, `P20101` 등)과 조회 계정(`VENFIT_COMM`, `E0900`)이 없어 연동 호출이 403입니다. `--reset --demo`로 DB를 다시 만들거나, 관리자로 로그인해 그 계정을 등록합니다. `VENFIT_COMM`의 역할은 `reader`입니다. `E0900`은 사원 등록만으로는 권한이 없으므로 연동할 사업장과 메뉴마다 조회(`read`) 권한도 줍니다.

옛 VDF DB에 사업장만 다른 같은 로그인이 있으면 기준정보 서비스가 DB를 갱신하기 전에 멈추고 그 로그인을 알려 줍니다. 한쪽 로그인을 바꾸거나(구매·메일 DB의 요청자·작성자도 함께) `--reset`으로 DB를 새로 만듭니다.

## 직원 화면

두 화면은 실제 ERP의 공개 화면 배치를 따랐습니다. 제품 이름·로고는 쓰지 않았습니다.

| | VDF디스플레이 (8100) | 도담푸드 (8200) |
| --- | --- | --- |
| 로그인 | Fiori형 로그온 화면 | 회사코드·사번·비밀번호 |
| 배치 | 셸 바, Launchpad 타일 홈, 목록(필터 바·표 툴바), 객체 페이지(머리·진행 단계·탭·변경 기록, 폭 1534px 이상이면 기록이 오른쪽) | 왼쪽 트리 메뉴, 열린 화면 탭 + 툴바, 조회조건(기간·거래처·품번), 위 문서 목록 + 아래 상세·품목 표·합계 줄, 맨 아래 안내 줄. 기준정보는 왼쪽 목록 + 오른쪽 상세 |
| 구매 메뉴 | 구매 요청 관리(F2229), 견적 요청 관리(F2049), 공급사 견적 관리(F1991), 구매 오더 관리(F0842A), 메일함, 연동 메시지 | 청구품의등록, 청구품의승인, 견적요청등록, 견적접수비교(단가확정 포함), 발주등록(확정 건 불러오기), 입고처리 |
| 기준정보 | 사업장, 부서, 사용자(역할), 단위, 품목, 거래처, 거래처 담당자, 단가, 재고 참고 | 사업장등록, 구매단계설정, 사원등록, 권한설정, 품목등록, 거래처등록, 단가등록, 견적요청정책 |
| 사용자 메뉴 | 로그아웃 | 내 정보, 로그아웃 |

- 업무 흐름(VDF): 구매요청 등록 → 1차 승인 → 2차 승인 → 견적요청 메일 승인·발송(RFQ 발행) → 공급사 견적 기록 → 낙찰 → 구매 오더 작성. 견적 없이 단가표로 구매 오더를 확정할 수도 있습니다.
- 업무 흐름(도담): 청구품의등록·상신 → 청구품의승인 → 견적요청등록 → 견적접수비교에서 응답 등록·단가확정 → 발주등록에서 확정 건 불러오기 → 발주서 출력·종결 → 입고처리(입고의뢰·입고 → 검사 → 재고 반영).
- 상태(VDF): SAP 영문 상태 뒤에 작은 한글 설명을 붙입니다(예: `Awaiting Approval` 1차 승인 대기). 상태 이름과 API 값은 그대로입니다.
- 견적 비교: 두 화면 모두 배송비를 더한 금액과 `납기 초과`를 보여 줍니다. VDF는 부가세 포함 총액이고(세액이 없으면 `부가세 별도`로 표시), 도담은 부가세 별도 금액입니다. `최저가`는 VDF에만 있습니다. KRW로 요청 수량 전부를 공급하고 대체품이 아닌 견적이 2개 이상일 때 품목 금액으로 비교하며, 금액이 같으면 모두 표시합니다.
- 견적 비교 요약(VDF): 응답·초대 공급사 수, 최저 총액, 공급사마다 전체 수량을 견적한 품목 수와 최저가 품목 수를 표 위에 보여 줍니다. 최저 총액은 모든 품목을 견적한 공급사가 2곳 이상일 때만 나옵니다.
- 목록(VDF): 견적 요청 관리는 RFQ 번호(견적요청서 × 공급사) 하나가 한 줄이고, 홈과 할 일 건수도 같은 단위입니다. 네 목록 모두 [열 설정]과 [엑셀로 내보내기](지금 필터와 보이는 열만, UTF-8 CSV)가 있습니다. 열 설정은 브라우저에 저장합니다.
- 조회 기간(도담): 처음에는 오늘과 가장 최근 문서일 중 이른 날의 3개월 전부터 보여 줍니다. 제목 옆에 `35 / 전체 61건`처럼 전체 건수가 같이 나옵니다. 승인 대기 목록과 견적접수비교는 가장 오래된 문서부터 모두 나옵니다.
- 여러 건 처리(도담): [일괄승인]은 고른 품의를 한 건씩 차례로 승인하고, 거절된 건은 번호와 이유를 남기고 다음 건으로 갑니다. 입고처리의 [발주적용]은 미도착 라인을 여러 개 골라 입고로 등록하며, 중복 입고를 막으려고 실패하면 그 자리에서 멈춥니다. 발주등록의 [청구적용 조회]는 발주할 품의나 단가확정 건을 불러옵니다.
- 단축키(도담): F12 조회, F2 신규, F8 저장. 쓰던 입력이 있으면 F12·F2와 조회조건 변경은 입력을 버리지 않고 알려만 줍니다.
- 입력 유지: 도담은 쓰던 양식이 있으면 다른 화면 탭에 다녀와도 남습니다. [조회]·[신규]·탭 닫기·사업장 변경 때는 버립니다. [견적요청 작성]·[발주 작성]은 열 탭에 쓰던 양식이 있으면 버리지 않고 알려만 줍니다. 도담 툴바의 [저장]은 지금 보이는 양식만 저장합니다. VDF 창은 저장에 성공해야 닫히고, 실패하면 입력과 오류를 창에 남깁니다.
- 품목 삭제: 직원 화면에서 사유를 적어 구매요청·청구품의 품목을 삭제할 수 있습니다(VDF는 요청자 본인, 도담은 `PUR_REQ create` 권한이 있는 작성자 본인). 승인 뒤라도 발주 전이면 가능하며, 이미 발주된 행·이미 삭제한 행·도담의 종결된 품의는 409입니다.
- 기준정보는 지우지 않습니다. 지난 거래가 참조하기 때문입니다. 거래처는 사용 중지로 막고, 도담 구매단계설정과 견적요청정책은 새 버전을 만듭니다.
- VDF 메일 템플릿의 제목·본문에는 SAP 문서번호(RFQ `70…`, 구매 오더 `45…`)가 들어갑니다.
- 직원 화면 주소의 `POST`·`PUT`·`DELETE`는 `Content-Type: application/json`이어야 합니다. 아니면 415입니다.
- 오류는 서버가 준 원인과 다음 할 일을 그대로 보여 줍니다.

### 시연 데이터

시연 데이터(`seed.sql`)는 `--demo`나 `VDF_SEED=1`, `DODAM_SEED=1`일 때만 들어갑니다. 테스트는 시연 데이터를 켜고 돕니다.

- VDF: 2026-06-02~12-16 여섯 달 치. OLED 패널 공장 자재 60품목, 거래처 20(1곳은 거래 중지·구매조직 차단), 단가 106, 구매요청 66(인천·평택·아산), 공급사별 발송 건 106, 입고 75, 발송 메일 141, 받은 메일 130.
  - 기준 구매요청 `0010001042`(화면 `10001042`): 증발원 도가니 `MAT-100101` 10개 + 증발원 플랜지 가스켓 `MAT-100102` 20개, 등록 상태.
- 도담: 식품 공장 위생·포장·부자재 품목 42, 거래처 20(1곳 사용 안 함), 단가 103, 청구품의 81, 견적요청서 52, 공급사 응답 112, 단가확정 89, 발주 75, 입고 109.
  - 기준 청구품의 `QP20261201001`(승인 완료): 위생 밸브 SV-50 10개 + 페룰 가스켓 FG-50 20개.
- 시드 파일은 생성기로 만듭니다. 직접 고치지 말고 생성기를 고친 뒤 다시 만들고 테스트를 돌립니다. 도담 시드는 표시선 위가 손으로 쓴 고정값입니다.

  ```cmd
  cd mock_companies
  python -B -m vdf.make_seed
  python -B -m dodam.make_seed
  python -B -m unittest discover -s tests -t . -v
  ```

## 구조

```
mock_companies/
├─ run.py              실행기 (전체 / 회사별 / 서비스 하나)
├─ kit/                두 회사가 함께 쓰는 도구
│  ├─ web.py           HTTP·SQLite, gateway 틀
│  ├─ auth.py          직원 세션, 비밀번호 해시
│  ├─ oidc.py          Keycloak ERP용 토큰 검증 (PyJWT·cryptography)
│  ├─ events.py        아웃박스·Kafka 이벤트
│  └─ quote_receipts.py  외부 견적·선정 접수와 접수 조회
├─ vdf/                VDF디스플레이
│  ├─ gateway/         연동 gateway. Keycloak 토큰 검증, CSRF, OData·메일 허용 경로
│  ├─ web/             직원 화면과 세션
│  ├─ master/          조직·사용자·거래처·품목·단가 + 기준정보 관리
│  ├─ purchase/        구매요청 → RFQ → 공급사 견적 → 낙찰 / 구매 오더, OData 응답(sap.py)
│  └─ mail/            견적요청 메일 초안·승인·발송, 받은 메일
├─ dodam/              도담푸드
│  ├─ gateway/         연동 gateway. Keycloak 토큰 검증, 허용 경로
│  ├─ web/             직원 화면과 세션
│  ├─ master/          사업장·사원·권한·품목·거래처·단가 + 기준정보 관리
│  ├─ purchase/        청구품의 → 견적요청·응답 → 단가확정 → 발주, 견적요청정책
│  └─ receiving/       입고의뢰 → 입고 → 검사 → 재고 반영
├─ tests/              gateway·직원 화면 경유 E2E 테스트
├─ requirements.txt    PyJWT[crypto], kafka-python
├─ Dockerfile          서비스 하나의 코드만 담는 이미지 (ARG COMPANY, SERVICE)
└─ docker-compose.yml  회사별 네트워크 분리
```

- **서비스마다 DB 하나.** 다른 서비스 테이블을 가리키는 FK는 두지 않고 그 서비스의 내부 API로 확인합니다.
- **내부 API는 밖으로 안 나갑니다.** `/internal/...` 경로는 회사 안 서비스끼리만 부르고, gateway와 직원 화면 진입점이 404로 막습니다.
- **수량은 1/1000 단위 정수, 금액은 통화 최소 단위 정수**로 저장합니다.

### 서비스 사이 이벤트 (Kafka)

조회·검증은 서비스 API(동기)로 하고, 이미 일어난 상태 변화는 Kafka 이벤트(비동기)로 알립니다. 회사마다 Kafka가 따로 있습니다(`vdf-kafka`, `dodam-kafka`). Ven:Fit은 Kafka에 붙지 않습니다.

| 토픽 | 이벤트 | 보내는 서비스 | 받는 서비스 → 하는 일 |
| --- | --- | --- | --- |
| `vdf.mail.events` | `MailDispatched` | 메일 (RFQ 메일 첫 발송 성공) | 구매 → 발송 건을 `sent`로 |
| `vdf.purchase.events` | `PurchaseOrderAwarded`, `PurchaseOrderConfirmed`, `PurchaseOrderCancelled`, `SupplierQuotationAwarded` | 구매 (구매 오더 작성·확정·취소, 낙찰) | 메일 → 그 발송 건의 아직 안 보낸 견적요청 메일을 닫음. 취소면 발주서 메일도 닫음 |
| `dodam.receiving.events` | `StockPosted` | 입고 (재고 반영) | 구매 → 발주 라인의 재고 반영 수량 갱신 |

- 보내는 쪽은 상태를 바꾸는 트랜잭션 안에서 `outbox_event`에 이벤트를 씁니다(`kit/events.py`). 받는 쪽은 `processed_event`로 같은 이벤트를 한 번만 반영합니다.
- `KAFKA_BOOTSTRAP_SERVERS`가 없으면(로컬 `run.py`, 테스트) 같은 프로세스 안의 큐로 보냅니다. 컨테이너 이미지는 `kafka-python`(`requirements.txt`)을 씁니다.
- 실패한 이벤트는 성공할 때까지 다시 시도합니다(DLQ 없음, 코드의 `shortcut:` 주석 참고).
