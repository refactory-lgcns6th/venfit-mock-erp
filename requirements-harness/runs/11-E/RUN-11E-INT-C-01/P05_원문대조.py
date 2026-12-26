"""입력 워크북을 읽기 전용으로 열어 원문/대응 조건의 역색인과 정책 근거를 만든다."""
import csv
import hashlib
import re
import sys
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

here = Path(__file__).resolve().parent
root = here.parents[2]
sys.stdout.reconfigure(encoding="utf-8")
def read(name):
    with (here/name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))
def write(name, heads, data):
    path=here/name
    if not path.exists():
        with path.open("x", encoding="utf-8-sig",newline="") as f:
            out=csv.writer(f, delimiter="\t",lineterminator="\n")
            out.writerow(heads)
            out.writerows(data)
    assert [list(r.values()) for r in read(name)] == data, name
spec={r["대응키"]:r for r in read("P05_대응조건.tsv")}
paths=[next((root/"sources").glob("*요구*.xlsx")),next((root/"sources").glob("*기능*.xlsx")),next((root/"baseline").glob("*.xlsx"))]
req,fun,bas=[load_workbook(p, read_only=True, data_only=True) for p in paths]
# 영역 안의 기존 요구·변경 기준과 직접 연동 상세의 책임을 지정한다.
def keymap(defn):
    mp={}
    for line in defn.splitlines():
        key,ids=line.split(":")
        for item in ids.split():
            pref, num = item.split("-")
            ends=[int(x) for x in num.split("~")]
            for i in range(ends[0],ends[-1]+1):
                label=f"{pref}-{i:02d}"
                mp[label]=list(dict.fromkeys(mp.get(label,[])+key.split(",")))
    return mp
rm=keymap("""01:COM-03
02:PR-01~03 PR-05 OPS-05 DB-02
03:PR-04 PR-06~09 OPS-06 DB-01
04:COM-02 PR-10 BRF-01
05:SUP-01 SUP-12 OPS-08
06:PR-12 RFQ-12
07:PR-11 OPS-07 BRF-02~05 UI-02~03
08:RFQ-01~04 QTE-06~07 QTE-09 UI-05
09:RFQ-06~08 QTE-01~03 QTE-10 DB-07
10:RFQ-09~11
11:ERP-02~04 ERP-09 DB-08
12:ERP-01 ERP-10~11
13:ERP-05~08 OPS-10 RFQ-05 DB-09~10 UI-07 COM-08~09
14:COM-04 COM-09
15:DAT-01~04 DAT-07
16:COM-11 NF-06
17:COM-10 SUP-04~06 SUP-10~11
18:COM-04
19:OPS-01
20:COM-05~07 OPS-02
21:SUP-02 DAT-06 NF-08
22:OPS-03~04
02,05:DAT-05
08,09,10:OPS-09
08,09:OPS-01
19:OPS-05~10
04,05:PR-10
06:PR-06
11,12:OPS-10
09:RFQ-11
13:COM-06~07
12:ERP-03
16:DAT-03""")
fm=keymap("""01:SYS-02
02:INT-01~03
03:INT-04~05
04:SYS-01 BRF-01
05:SUP-01
06:RFQ-01
07:INT-06 BRF-02
08:RFQ-01~02 QTE-03 QTE-05
09:RFQ-04 QTE-01
10:RFQ-05~06
11:HOF-01~03
12:HOF-01
13:SYS-04~05 HOF-03~05 RFQ-03
14:SYS-02 SYS-05
15:DAT-01~02 DAT-04
16:SYS-03 SYS-11~12
17:SYS-06 SUP-03 SUP-05~06
19:OPS-01 OPS-03~04
20:SYS-03 OPS-03
21:SUP-02 DAT-04
22:OPS-04
08,09,10:OPS-02
02,05:DAT-03""")
im=keymap("""19:INT-01 INT-09~10
01,02:INT-02
03:INT-03 INT-13
11,19:INT-04~05
08,09:INT-06
13:INT-07
03,11:INT-12
02:INT-14""")
qm=keymap("""01:QA-03 QA-60 QA-65
02:QA-02 QA-18 QA-25 QA-61
03:QA-26 QA-35~36 QA-45~46 QA-54
04:QA-34 QA-42 QA-59
05:QA-39 QA-66
07:QA-01 QA-20 QA-35 QA-60
08:QA-09~10 QA-27 QA-37 QA-73
09:QA-12~13 QA-28 QA-56 QA-58 QA-68
10:QA-11~12
11:QA-15 QA-38 QA-48 QA-67
12:QA-38 QA-74
13:QA-16~17 QA-21 QA-27 QA-31 QA-48 QA-53 QA-55 QA-67 QA-72
14:QA-03 QA-55 QA-60
15:QA-04 QA-24 QA-49
16:QA-05 QA-80~81
17:QA-08 QA-32 QA-43 QA-47 QA-62 QA-76
19:QA-22~23 QA-40 QA-65~66
20:QA-17 QA-33 QA-53
21:QA-06 QA-83~84
22:QA-19 QA-22~23 QA-40""")
stmap=keymap("""14:ST-01~04
20:ST-05~09
17:ST-10~11
13:ST-12~14
15:ST-15~24
02:ST-25~35
03:ST-36~42
07:ST-43~46
05:ST-47~49
21:ST-50~51
11,12,13:ST-106~117""")
def pack(rows):
    return ",".join(rows)
srcs=[]
sco=[]
tags={"원본":"요구사항 v0.5 공유용","기능":"기능 v0.4 공유용","현행":"기준 XLSX 20261211"}
def atom(value):
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+|\n+(?=\S)",str(value)) if p.strip()]
# 명시적으로 대체한 원문 표현만 우선 분리. 세부 구현 및 시연 이력은 원문 위치에서 확인.
def change(kind,sheet,code,v,base):
    if sheet=="연동 검토":
        return "과거 관찰 이관","과거 시연·계약 기록만 보존. 현행 지원은 " + base["미확정·기능설계·확인 한계"]
    if kind=="현행":return "현행 경계 참조","기준본 해당 조건의 업무 소유를 유지. 외부 연동 책임은 "+base["대응 제목"]+"에서 연결."
    def has(p):return bool(re.search(p,v,re.I))
    if has(r'ERP.{0,3}메일|ERP 신규 회신|ERP 회신|ERP 메시지 ID|ERP 수신 시각|메일함\(SES\)|메일함은 SES'):
        return "경계 변경·잔여 조건 유지","고객사 독립 메일로 바꾸고 발송 승인·회신 기간·식별·원본/첨부·수신 시각·재조회 조건을 해당 원문대로 유지. DEC-108, TODO-36."
    if has(r'Cognito|사번이 담긴|사번으로|모든 도구 호출에 사용자 사번|사번 권한|사번 토큰'):
        return "권한 근거 대체","직접 고객사 IdP OIDC·대상별 토큰, 검증된 주체와 현재 권한으로 대체. 업무 권한 재사용·고객사/사업장 범위는 보존. DEC-054~066·129."
    if has(r'세션.{0,8}만료|재로그인 전') and code not in ('INT-02','OPS-02'):
        return "조건 분리","사용자 실행과 재인증, 인증된 서비스 자동 업무, 대기 쓰기, 시작한 호출 결과 확인을 나누고 초안·버전·대기 지점 보존. DEC-127~129."
    if has(r'다대다|N:M|여러 PR의 품목행|여러 PR 품목행|여러 PR과 여러|여러 품목행을 묶|복수 PR 품목행을 묶'):
        return "관계 대체","MVP RFQ에는 PR 품목행 한 개만 포함. 복수 행은 별도 RFQ로 분리한다. 업체별·원본 행 추적 유지. DEC-111."
    if has(r'등록된 PR의 변경·취소는 다루지|등록 후 PR 수정·취소|등록된 PR의 수정·취소|등록 후 변경·취소는 제외'):
        return "이전 범위 대체","ERP 변경·삭제 확인과 후속 통제 적용. 벤핏에서 ERP 원장을 직접 변경하는 기능은 결정하지 않음. DEC-095·098·113."
    if has(r'PR 등록 완료.{0,65}(업체 추천|평가를 시작)|PR 등록 직후.{0,12}추천|같은 PR 등록 사건은 구매 담당자 알림과 업체 추천'):
        return "후속 분기 변경","등록 사건과 소비별 복구를 보존하고 기존 거래·계약 확인 후 RFQ 필요 시만 신규 추천. DEC-100·103."
    if has(r'최종 추천.{0,12}업체.{0,16}(최신|견적)|최신 견적 묶음|선택 견적 1건|추천 업체만 전송'):
        return "반영 범위 변경","최초·모든 대상 최종 유효 견적 기본 저장과 제외 선택·유형별 승인, 선정 확정 시 별도 승인. 기존 묶음 버전·예외·수신 증빙 유지. DEC-110·120~122."
    if has(r'제재') and code in ("SUP-02","QA-06","QA-84","ST-17","ST-50","DAT-02"):
        return "거래 제한 범위 수정","고객사 ERP의 해당 업무 거래 제한과 국세청 적격성 근거를 구별. 외부 제재 독립 수집·판단 제외. DEC-013~018."
    if has(r'PR 등록.*정규화|요청 해석·ERP 등록|ERP 표준 품목') and code in ("DAT-05","DAT-03","INT-02"):
        return "표준화 범위 변경","PR 공통 표준 개념 변환 삭제, ERP 품목코드 식별·주문 단위 및 탐색 단계 기업 간 용어 대응은 유지. DEC-021·023·024·026."
    if has(r'단가 비교|가격 비교|종합 점수|순위 산식'):
        return "관련 정책 보류","비교 기준 금액·순위 산식은 OPEN-28과 OPEN-31에서 각각 판정. ERP 확정 내용·버전 증거는 보존."
    if kind=="기능" or sheet=="검증 항목":
        return "상세 이관","이 입력·전이·예외·기대값의 상세 증거는 기능/QA에서 유지하고, 변경 정책을 위반하는 전제는 아래 대응 업무 조건으로 재검증."
    if code in ("COM-05","COM-06","COM-07","PR-11","OPS-02","OPS-03","OPS-05","OPS-06","OPS-07","OPS-08","RFQ-04","RFQ-05","ERP-05","ERP-06","ERP-07","ERP-08"):
        return "원본 유지","기존 원문 조건을 보존하고 " +base["대응 제목"]+"의 경계에 연결."
    if has(r'S3|HTTPS|Parquet|API 경로|메서드|qty_milli'):
        return "기능 상세 이관","원문 저장·전송 보호·우발적 값 손실 방지 의무는 보존. 특정 기술과 제공 범위는 기능·외부 계약의 근거로 이관."
    return "관련 조건 대조","원문의 세부 책임은 해당 소유 영역에서 보존/대조. 이 영역에 반영하는 조건은 " +base["대응 제목"]+"의 업무 경계에 한정."
def record(kind,sheet,code,i,j,logical,cell,keys):
    for ix,piece in enumerate(atom(cell),1):
        base=spec[keys[0]]
        typ,why=change(kind,sheet,code,piece,base)
        k=f"{kind}/{sheet}/{get_column_letter(j+1)}{i}.{ix}"
        srcs.append([k,tags[kind],sheet,code,f"{get_column_letter(j+1)}{i}",logical,piece,typ,pack(keys),why,
                     " / ".join(spec[x]["적용 근거"] for x in keys)," / ".join(spec[x]["영향"] for x in keys),"작성자 대조·독립 V-07 전"])
def each(kind,book,sheet,mp,idcol,cols):
    active=""
    for i,row in enumerate(book[sheet].values,1):
        v=row[idcol] if len(row)>idcol else None
        if v and re.fullmatch(r"[A-Z]+-\d+",str(v)):
            active=v
            keys=stmap.get(v,mp.get(v,[])) if kind=="기능" else mp.get(v,[])
            sco.append([tags[kind],sheet,str(i),str(v),pack(keys) or "—","직접 조건/기능·QA 이관" if keys else "해당 주관 영역 원문 유지·별도 검토"])
        elif kind=="기능" and i<111 and not v and active:
            pass
        else:
            active=""
        if active not in mp: continue
        for j,n in cols:
            if j<len(row) and row[j] is not None:
                record(kind,sheet,active,i,j,n,row[j],mp[active])
each("원본",req,"요구사항 정의서",rm,1,[(4,"기능설명"),(6,"비고·통과 기준")])
each("원본",req,"연동 검토",im,1,[(4,"과거 확인 내용"),(6,"참조·한계")])
each("원본",req,"검증 항목",qm,1,[(4,"시험 입력·실행"),(6,"관련 원문·기대 결과")])
each("현행",bas,"요구사항 정의서",rm,0,[(3,"현행 요구"),(5,"근거·기준")])
each("기능",fun,"기능 명세서",fm,1,[(6,"기능설명"),(7,"사전조건"),(8,"입력"),(9,"입력 조건"),(10,"처리 결과"),(11,"예외")])
# 상태 전이는 조건·다음 상태·비고를 함께 보존한다. 주요 전이만 대상이며 기능 전체 검증은 12단계다.
for i,r in enumerate(fun["기능 명세서"].values,1):
    if r[1] in stmap:
        val=f"{r[3]} → {r[8]} / {r[5]} / {r[10]}"
        record("기능","기능 명세서",r[1],i,5,"상태·조건·다음상태·비고 D/F/I/K",val,stmap[r[1]])
for i,keys in {19:["19","08"],20:["19"],38:["19"],39:["15"],42:["09"],43:["08"],46:["11"],47:["13"],49:["06"],50:["21"],54:["13","14"],55:["02"],65:["06"]}.items():
    row=list(req["결정 기록"].values)[i-1]
    record("원본","결정 기록",str(row[1]),i,2,"이전 결정",row[2],keys)
for i in (294,298):
    r=list(req["변경 내역"].values)[i-1]
    record("원본","변경 내역",str(r[3]),i,5,"삭제된 이력·복원 제외",r[5],["19" if i==294 else "06"])
for s in srcs:
    if s[2]=="변경 내역":s[7:8]=["삭제 이력만 보존"];s[9]="이전 기간의 삭제 이력을 참조. 구 경로 복원 또는 변경·삭제 감지 미지원이라는 결론으로 사용하지 않음."
    if s[2]=="결정 기록" and s[3]=="P3 등록된 PR의 수정·취소":
        s[7]="범위 대체";s[9]="12/10 회의와 DEC-095·098에 따라 ERP 등록 후 변경·삭제 감지 및 후속 중단·재개/종료로 대체. ERP 직접 수정·삭제 쓰기와 구별."
heads=["원문조건키","원본버전","시트","기존ID·제목","셀","열 의미","기존 개별 조건·증거","처리","대응키","대응 이유·남긴 조건","결정 근거","영향 영역","상태"]
assert len(srcs)==len(set(r[0] for r in srcs))
write("P05_원문조건.tsv",heads,srcs)
write("P05_대조범위.tsv",["문서","시트","행","기존ID","대응키","범위"],sco)
rev=[]
for key,p in spec.items():
    linked=[r[0] for r in srcs if key in r[8].split(",")]
    assert linked or p["P04 대조번호"]
    rev.append([key,p["대응 제목"],p["P04 대조번호"],p["적용 근거"],p["대응 업무 조건"],str(len(linked)),",".join(linked) or "독립후보·회의·결정 원문 (세션)",p["미확정·기능설계·확인 한계"]])
write("P05_역추적.tsv",["대응키","대응 제목","P04 대조번호","채택 근거","대응 문구","원문조건수","원문조건키 목록","추가·보류 한계"],rev)
evidence=[]
for sheet in ("설계 결정 사항","미확정 사항","추후 반영 사항"):
    for i,r in enumerate(bas[sheet].values,1):
        if i<=1:continue
        nums={"설계 결정 사항":set(range(13,31))|set(range(40,67))|set(range(95,140)),
              "미확정 사항":{2,3,4,7,10,11,12,13,15,19,20,21,22,26,28,31,32,33,34},
              "추후 반영 사항":{2,5,7,8,25,31,33,34,36,43,45,49,50,51,52,53,54}}[sheet]
        if int(str(r[0]).split("-")[-1]) not in nums: continue
        evidence.append([sheet,str(i),str(r[0]),str(r[1]),str(r[2]),str(r[3]),str(r[4] or "—") if len(r)>4 else "—"])
write("P05_정책원문.tsv",["기준 시트","행","정책ID","영역·검토항목","결정·방향·반영대상","원본상태","비고"],evidence)
print(f"조건 {len(srcs)} · 역추적 {len(rev)} · 범위 {len(sco)} · 정책 원문 {len(evidence)}. 중복키 0, 원문→대응키 오류 0.")
for p in paths:print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
