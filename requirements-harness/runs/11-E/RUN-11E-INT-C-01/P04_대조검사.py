"""두 원본의 각 임시 후보를 주제별로 양방향 연결한다. 최초 생성 후 같은 경로는 읽기 검사만 한다."""
import csv
import hashlib
import re
from pathlib import Path

here = Path(__file__).resolve().parent
area = here.parent
def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))
def output(path, headers, rows):
    if not path.exists():
        with path.open("x", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(headers)
            w.writerows(rows)
    assert [list(r.values()) for r in read(path)] == rows

# 주제번호 | 시나리오 | 분해 | 공통 의미 | 한쪽의 추가 조건·처리 | 업무 의존성 | 판정 사유
groups = """01|1|12,13|고객사 IdP 직접 OIDC, 사용자 ERP 토큰과 양측의 독립 검증|B2는 가상 Keycloak·최소 권한을 명시. 실제 교환·권한 원천은 미검증|고객사 IdP·ERP·COM|대화 기준 채택, 실행 계약 이관
02|2|1,2|품목코드 확인 및 ERP 등록 결과와 PR·품목행 연결|B2는 가상 PR 결재 제외와 등록 불명 시 계약 조회 진입 금지를 명시. B1은 모호한 품목 보완 경로 구체화|PR·OPS·ERP 품목 마스터|품목 표준화 삭제(탐색은 별개), 신규 마스터는 고객사
03|3,12|3|계약 유효·적용 여부와 구매자 의사를 각각 확인|S12가 과거 근거 재검증을 추가. 유효 계약 일부 수량 적용은 승인 전 범위 결정 대기|SUP·PR·ERP·OPEN-21|미확인과 없음 구분은 채택, 분할은 보류
04|4,9|6,7|MVP RFQ당 1품목행·독립 메일·변경 전후 승인|B2는 자동 통지 MVP 제외, S09는 변경 중 기동된 호출의 결과 확인을 접목. 업체별 발송은 메일 근거로 확인|RFQ·PR·고객사 메일|회의 및 DEC-111·113 범위 채택
05|5,11|23,24,25|발송 결과 불명·부분 성공·중복 실행의 업체별 제어|S05는 업체 도달·열람·회신 추정 금지, B25는 결과를 개별 구분할 수 없는 경우 보류를 명시|메일·ERP·OPS·COM|기존 통제 채택, 제공자 결과 조회 및 키 지원 보류
06|6|8|원본 회신·첨부를 업체·RFQ·PR행에 연결하고 모호하면 보류|S06은 지정 양식 누락·판독 불가, B08은 단순 수신/견적 유효·재수신 구분. 수동 확인 전 견적 확정 금지|메일·QTE·RFQ·DB|원본·수동 확인 의미 보존
07|7|9,10|최초·모든 대상 업체 최종 유효 견적 기본 저장, 유형별 일괄 승인|B09의 제외 사유/중간 견적과 협상 이력 사내 보존과 B10의 버전 불일치 보류를 합침|QTE·ERP·DB|승인 및 대상 정책 채택, 두 ERP 실제 쓰기 보류
08|8|11|담당자 명시 선정 승인과 선정 결과 ERP 저장|S08은 계약 경로에서 RFQ 견적 부재를 차단조건으로 쓰지 않음. B11은 실제 PO·상급자 결재 자동화 범위 제외|ERP·계약·보고|계약/경쟁 경로 공통 승인, 실제 저장 계약 보류
09|9,18|4,5,7,22|ERP에서 확인한 변경·삭제와 후속 중단 및 이력 보존|S09는 외부 호출 진행 중 변경, B04/05는 변경 재개와 삭제 종료를 분리. 삭제 감지와 벤핏의 직접 삭제 권한을 혼동하지 않음|PR·RFQ·세션·ERP|회의 변경 반영, 감지·직접 쓰기 계약 이관
10|10,11|14,24|현재 승인자 권한·버전·상태·계약에 따른 비동기 쓰기와 결과 확인|S10은 사용자 실행의 재인증, B14는 서비스 인증·철회를 명시. 이미 시작한 결과 조회와 새 쓰기를 분리|IdP·COM·ERP·메일|DEC-127~129 채택, 부재 시 보류
11|12,16|20,21|현재 근거의 출처·시점·확인 한계 및 허용 범위|S12는 계약 재확인을 포함, B21은 업체별 원문·노후화/부재를 상세화. 캐시 기간·재사용은 결정 전 보류|SUP·DAT·OPEN-34|확인한 근거만 사용, 수치 미정
12|13|16,18|초기 동기화·매일 변경분과 재배포 가능 원문|B16은 원천 갱신/배포 주기 독립·업체별 중앙 요청 제외. B18은 권리 불명 배포 제외|중앙·사내 미러·DAT|작업 기준 채택, 전송 형식은 계약 확인
13|13,14|17,18|출처·무결성 확인과 마지막 성공분·업무 참조 보존|B18과 S13은 실제 HTML/PDF 및 중복 방지, S14는 불완전한 묶음·재수신의 결과 구별|DAT·DB·OPS|참조 유지 채택, 삭제/보존기간 보류
14|15|19|고객사 전용 자료·업무·로그의 역전송 및 고객사 간 공유 차단|S15는 같은 공개 자료라도 고객사 업무 연결을 따로 취급. 중앙 자체 수집 로그의 고객사 배포 범위는 별개|DAT·DB·보안|격리 채택, OPEN-04 분리
15|17|15|하네스·백엔드의 독립 검증과 허용도구 통제|S17은 정책 밖 수집까지, B15는 외부 실행 대상·승인 독립 검사를 상세화|COM·AI·ERP·메일|허용된 도구·주체·대상의 제한 채택
16|18|22,5|현재 권한 기반 과거 열람과 진행업무 재개·종료 시 읽기 전용|B22는 모든 세션·대화 보존과 AI 활용 MVP 제외, S18은 읽기가 외부 쓰기를 유발하지 않음을 명시|OPEN-22·PR·IdP·ERP·메일|대화 기준 채택, 팀 승인·보존 계약과 OPEN-22 회귀 별도
17|19|23,26|ERP별 조회/쓰기·결과 확인 근거와 미지원/확인 불가 표시|S19의 VDF·도담별 능력 차이, B23은 대상 증빙·B26은 마지막 성공 자료 기준을 명시|두 가상 ERP·OPS·QA|업무 결과만 채택, V-08 현재 근거 보류
18|11|24,25|기존 요청 결과 재조회와 부분 실패 범위만 안전하게 재개|B25의 식별할 수 없는 결과는 그대로 보류, S11의 동시 재시도·철회 경합을 포함|ERP·메일·COM·OPS|채택. 단순 내부 키로 외부 중복 제거를 보장할 수 없음""".splitlines()
b1, b2 = [read(next((area / f"RUN-11E-INT-B{i}-01").glob("*.tsv"))) for i in (1, 2)]
k1, k2 = "임시 후보 ID", "임시후보ID"
b2c = [r for r in b2 if r[k2].startswith("RC-")]
rows, links = [], []
def ids(s, side):
    return [f"RC-11E-INT-B{side}-{int(x):02d}" for x in s.split(",")]
for group in groups:
    n, ss, bb, meaning, diff, dep, why = group.split("|")
    key = "대조"+n
    sids, bids = ids(ss, 1), ids(bb, 2)
    rows.append([key, ",".join(sids), ",".join(bids), meaning, diff, dep, why])
    for side, idlist, other, src, field, desc, view, hold in [
        ("P-02", sids, bids, b1, k1, "후보 문구", "S 관점", "미확정·확인 주체"),
        ("P-03", bids, sids, b2c, k2, "후보문구", "B관점", "미확정_이관")
    ]:
        for k in idlist:
            r = next(v for v in src if v[field] == k)
            links.append([side,k,r[view],r[desc],key,",".join(other),meaning,diff,why,dep,r[hold]])
output(here/"P04_통합.tsv", ["대조키","P02","P03","겹치는 정책","한쪽 고유 세부·차이","의존 영역","채택·보류 근거"],rows)
output(here/"P04_양방향.tsv",["실행","독립후보","관점","원후보","대조키","상대후보","연결 의미","차이·단독 조건","처리","의존","원도출 미확정"],links)
actual = {r[1] for r in links}
assert actual == {r[k1] for r in b1} | {r[k2] for r in b2c}
assert {int(x) for r in b1 for x in re.findall(r"S-(\d+)",r["S 관점"])} == set(range(1,13))
assert {int(x) for r in b2c for x in re.findall(r"B-(\d+)",r["B관점"])} == set(range(1,12))
assert (len(b1),len(b2),len(b2c),len(actual))==(19,34,26,45)
print(f"P04 rows={len(rows)} links={len(links)} unique_inputs={len(actual)} S=12/12 B=11/11 missing=0")
for name in ("P04_통합.tsv","P04_양방향.tsv"):
    print(name, hashlib.sha256((here/name).read_bytes()).hexdigest())
