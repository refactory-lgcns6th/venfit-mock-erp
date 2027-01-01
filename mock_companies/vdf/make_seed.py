"""VDF디스플레이 시연 데이터 생성기: vdf/master·purchase·mail 의 seed.sql 을 새로 쓴다.
실행(mock_companies 에서): python -B -m vdf.make_seed   → 같은 결과가 나온다(난수 씨앗 고정). 고친 뒤에는 테스트를 돌린다.
고정값(테스트·Ven:Fit 계약): PR-1042(MAT-100101 10 + MAT-100102 20, V01·V02 단가), PR-1043·RFQ-20261207-001(V14·V16·V07 draft),
V12 MAT-100142 6EA 98,000원 납기 2026-11-25 확정 발주, 계정(kim·park·choi·jung·…), 거래처 코드 V01~.
"""
import hashlib
import json
import random
from datetime import date, timedelta
from pathlib import Path

from kit.auth import hash_secret
from vdf.common import doc_no
from vdf.purchase import policy

HERE = Path(__file__).parent

rng = random.Random(20261208)
D = date.fromisoformat
q = lambda s: "'" + str(s).replace("'", "''") + "'"
NULL = "NULL"


def sql_val(v):
    return NULL if v is None else str(v) if isinstance(v, int) else q(v)


def insert(table, cols, rows_):
    if not rows_:
        return ""
    body = ",\n".join(" (" + ",".join(sql_val(v) for v in r) + ")" for r in rows_)
    return f"INSERT INTO {table}({','.join(cols)}) VALUES\n{body};\n"


# ---------------------------------------------------------------- 기준정보
PLANTS = [("IC", "인천 OLED 1공장", "인천 1공장 자재창고", "PUR", "P20101"), ("PT", "평택 모듈공장", "평택 공장 자재창고", "PUR", "P30101"),
          ("AS", "아산 제1공장", "아산 제1공장 자재창고", "P100", "P10031")]
DEPTS = [("IC", "FAC", "설비팀"), ("IC", "PRD", "OLED 생산팀"), ("IC", "QA", "패널 품질팀"), ("IC", "UTL", "유틸리티팀"), ("IC", "PUR", "구매팀"),
         ("PT", "FAC", "설비팀"), ("PT", "PRD", "모듈 생산팀"), ("PT", "PUR", "구매팀"),
         ("AS", "MNT", "설비보전팀"), ("AS", "P100", "구매팀")]
MEMBERS = [  # (plant, login, dept, role, name)
    ("IC", "M20101", "FAC", "requester", "김설비"), ("IC", "M20102", "FAC", "approver", "정설비"),
    ("IC", "M20201", "PRD", "requester", "장생산"), ("IC", "M20202", "PRD", "approver", "안생산"),
    ("IC", "M20301", "QA", "requester", "송품질"), ("IC", "M20302", "QA", "approver", "오품질"),
    ("IC", "M20401", "UTL", "requester", "류유틸"), ("IC", "M20402", "UTL", "approver", "배유틸"),
    ("IC", "P20101", "PUR", "buyer", "박구매"), ("IC", "P20102", "PUR", "buyer", "유구매"), ("IC", "P20103", "PUR", "approver", "최승인"),
    ("PT", "M30101", "FAC", "requester", "권설비"), ("PT", "M30102", "FAC", "approver", "문설비"),
    ("PT", "M30201", "PRD", "requester", "임모듈"), ("PT", "M30202", "PRD", "approver", "노모듈"),
    ("PT", "P30101", "PUR", "buyer", "이평택"), ("PT", "P30102", "PUR", "approver", "서승인"),
    ("AS", "M12345", "MNT", "requester", "김민준"), ("AS", "M12377", "MNT", "requester", "최서연"), ("AS", "M10021", "MNT", "approver", "이성민"),
    ("AS", "P10007", "P100", "approver", "박지현"), ("AS", "P10031", "P100", "buyer", "박민수"),
    ("IC", "A20001", "PUR", "admin", "인천 관리자"), ("PT", "A30001", "PUR", "admin", "평택 관리자"),
    ("AS", "A40001", "P100", "admin", "아산 관리자"), ("IC", "VENFIT_COMM", "PUR", "reader", "연동조회")]
LEAD = {(m[0], m[2]): m[1] for m in MEMBERS if m[3] == "approver" and m[2] not in ("PUR", "P100")}
SECOND = {"IC": "P20103", "PT": "P30102", "AS": "P10007"}
BUYER = {"IC": ["P20101", "P20102"], "PT": ["P30101"], "AS": ["P10031"]}
NAME = {(m[0], m[1]): m[4] for m in MEMBERS}
SHIP = {p[0]: p[2] for p in PLANTS}

UOMS = [("BOX", "박스"), ("RL", "롤"), ("SET", "세트")]
# (코드, 품목명, 규격, 단위, 포장단위, 포장수량)
ITEMS = [
    ("MAT-100101", "증발원 도가니", "알루미나, 10cc, OLED 유기물 증발원용", "EA", None, None),
    ("MAT-100102", "증발원 플랜지 가스켓", "그래파이트, φ63, 증발원 플랜지용", "EA", "BOX", 10),
    ("MAT-100110", "글라스 리프트 핀", "알루미나 세라믹, φ6 x 120mm, CVD 서셉터용", "EA", None, None),
    ("MAT-100111", "진공 흡착 패드", "φ20, 도전성 실리콘, 글라스 이송용", "EA", "BOX", 10),
    ("MAT-100112", "진공 로봇 엔드이펙터", "CFRP 포크, 6세대 하프 글라스용", "EA", None, None),
    ("MAT-100120", "석영 뷰포트 윈도우", "φ100 x t10, 증착 챔버용", "EA", None, None),
    ("MAT-100121", "진공 O링 세트", "FFKM, 증착 챔버 도어용, 12종", "SET", None, None),
    ("MAT-100122", "카트리지 히터", "φ10 x 100mm, 220V 500W, 증발원용", "EA", None, None),
    ("MAT-100123", "K형 열전대", "φ1.6 시스형, 300mm, 증착 챔버용", "EA", None, None),
    ("MAT-100130", "드라이에처 포커스 링", "고순도 알루미나, 6세대 에처용", "EA", None, None),
    ("MAT-100131", "정전척 절연 시트", "폴리이미드, 6세대 하프", "EA", None, None),
    ("MAT-100140", "드라이펌프 오버홀 키트", "베어링·씰·기어 오일 일체", "SET", None, None),
    ("MAT-100141", "크라이오펌프 재생 키트", "차콜 어레이·씰 포함", "SET", None, None),
    ("MAT-100142", "진공펌프 오일", "PFPE, 1kg, 드라이·로터리 펌프용", "EA", None, None),
    ("MAT-100150", "볼베어링", "6205ZZ, 진공 그리스, 반송 로봇용", "EA", "BOX", 10),
    ("MAT-100151", "타이밍 벨트", "HTD 5M, 폭 15mm, 반송 로봇용", "EA", None, None),
    ("MAT-100152", "로봇 케이블", "고굴곡, 0.5sq x 4C, 100m", "RL", None, None),
    ("MAT-100160", "글라스 카세트", "6세대 하프(1500x1850), 20슬롯, 정전기 방지 PEEK", "EA", None, None),
    ("MAT-100161", "세정기 PVA 브러시 롤", "φ60 x 1,600mm, 글라스 세정기용", "EA", None, None),
    ("MAT-100162", "슬릿 코터 립 세정 블레이드", "우레탄, 1,500mm", "EA", None, None),
    ("MAT-100170", "UV 경화 램프", "메탈할라이드 6kW, 실런트 경화용", "EA", None, None),
    ("MAT-100171", "편광판 라미네이션 롤러", "EPDM, 폭 1,200mm, 모듈 라미네이터용", "EA", None, None),
    ("MAT-100172", "본딩 헤드 테플론 시트", "0.05mm x 15mm x 30m, COG 본딩용", "RL", None, None),
    ("MAT-100173", "검사기 LED 조명바", "백색, 600mm, 24V, 외관 검사기용", "EA", None, None),
    ("MAT-200101", "팬 필터 유닛(FFU)", "1175x575, EC 모터, 클린룸 천장 설치형", "EA", None, None),
    ("MAT-200102", "ULPA 필터", "1170x570x69, U15, FFU 교체용", "EA", None, None),
    ("MAT-200103", "케미컬 필터", "활성탄, 610x610x292, 외조기용", "EA", None, None),
    ("MAT-200110", "클린룸 니트릴 장갑", "L, 클래스 100, 100매", "BOX", None, None),
    ("MAT-200111", "클린룸 와이퍼", "9x9인치 극세사, 클래스 10, 150매", "BOX", None, None),
    ("MAT-200112", "클린룸 방진복", "클래스 100, 후드 일체형, L", "EA", None, None),
    ("MAT-200113", "클린룸 방진화", "정전기 방지, 260mm", "EA", None, None),
    ("MAT-200114", "클린룸 마스크", "3겹, 50매", "BOX", None, None),
    ("MAT-200115", "점착 매트", "600x900, 30매", "BOX", None, None),
    ("MAT-200120", "이오나이저 바", "1200mm, AC 방식, 글라스 정전기 제거용", "EA", None, None),
    ("MAT-200121", "손목 접지 스트랩", "1MΩ, 코일 코드", "EA", None, None),
    ("MAT-300101", "IPA", "99.9% 전자급, 18L", "EA", None, None),
    ("MAT-300102", "포토레지스트 필터 카트리지", "0.05μm, PTFE, 10인치", "EA", None, None),
    ("MAT-300103", "캡톤 테이프", "25mm x 33m, 내열 260℃", "RL", None, None),
    ("MAT-300104", "실런트 디스펜서 니들", "25G, 스테인리스, 50개입", "BOX", None, None),
    ("MAT-300105", "ACF 테이프", "폭 2mm, 50m, COG 본딩용", "RL", None, None),
    ("MAT-300106", "QCM 크리스탈 센서", "6MHz, 금 전극, 증착률 모니터용", "EA", "BOX", 10),
    ("MAT-400101", "원심펌프", "20A, 0.4kW, SUS304, PCW 순환용", "EA", None, None),
    ("MAT-400102", "DI수 필터 카트리지", "0.1μm, 30인치, PP", "EA", None, None),
    ("MAT-400103", "열교환기 가스켓 세트", "EPDM, PCW 판형 열교환기용", "SET", None, None),
    ("MAT-500101", "PT100 온도센서", "3선식, 100mm, 증착 챔버 감시용", "EA", None, None),
    ("MAT-500102", "릴레이", "24VDC, 2C, 소켓 포함", "EA", "BOX", 20),
    ("MAT-500103", "퓨즈", "10A, 250V, 6x30, 10개입", "BOX", None, None),
    ("MAT-500111", "표면 저항 측정기", "10³~10¹²Ω, ESD 관리용", "EA", None, None),
    ("MAT-100180", "진공 게이트밸브 시트", "DN63, FKM, 슬릿 이송 챔버용", "EA", "BOX", 5),
    ("MAT-100181", "스퍼터 타깃 실드", "SUS316L, 타깃 300mm용", "EA", None, None),
    ("MAT-100182", "진공 벨로스", "KF40 x 150mm, SUS316L", "EA", None, None),
    ("MAT-100183", "로드록 압력 스위치", "−100~100kPa, PNP, 24VDC", "EA", None, None),
    ("MAT-200130", "청정실 검사용 와이퍼", "폴리에스터, 6인치, 이중 포장", "EA", "BOX", 100),
    ("MAT-200131", "ULPA 필터 차압계", "0~500Pa, 4~20mA, 패널형", "EA", None, None),
    ("MAT-300120", "코터 노즐 가스켓", "PTFE, 40 x 12mm", "EA", "BOX", 20),
    ("MAT-300121", "검사용 편광 필름", "550nm, 폭 300mm, 10m", "RL", None, None),
    ("MAT-400110", "DI 순환 유량계", "5~50L/min, PVDF, 3/4인치", "EA", None, None),
    ("MAT-400111", "냉각수 스트레이너 스크린", "40A, SUS316, 80mesh", "EA", "BOX", 5),
    ("MAT-500120", "엔코더 케이블", "M12 8핀, 차폐, 5m", "EA", None, None),
    ("MAT-500121", "정전기 제거기 송풍 팬", "120mm, 24VDC, ESD형", "EA", None, None),
]
ITEM = {i[0]: i for i in ITEMS}

SUPPLIERS = [
    ("V01", "한결세라믹"), ("V02", "가온진공부품"), ("V03", "대성베어링"), ("V04", "미래클린에어"),
    ("V05", "청정필터텍"), ("V06", "한빛펌프"), ("V07", "정밀센서"), ("V08", "동일전기"),
    ("V09", "서해케이블"), ("V10", "클린웨어산업"), ("V11", "신진테이프"), ("V12", "대한진공화학"),
    ("V13", "금강벨트"), ("V14", "유니진공"), ("V16", "진공그립텍"), ("V18", "클린룸솔루션"),
    ("V19", "씰테크"), ("V20", "종합상사"), ("V22", "이온테크"), ("V25", "세정테크"),
]
INACTIVE = {"V20"}
SUP = dict(SUPPLIERS)
EMAIL = {"V01": "sales@hangyeol.example", "V02": "quote@gaon.example"}
# 단가표: 품목 → [(거래처, 단가, 납기일)] 첫째가 주 거래처. 둘째 이후는 취급 범위가 겹치는 거래처.
PRICES = {
    "MAT-100101": [("V01", 120000, 5), ("V02", 115000, 9)], "MAT-100102": [("V01", 3000, 5), ("V02", 2800, 9), ("V19", 3100, 6)],
    "MAT-100110": [("V14", 98000, 10), ("V01", 104000, 14), ("V16", 101000, 12)], "MAT-100111": [("V16", 7200, 6), ("V14", 7850, 8)],
    "MAT-100112": [("V14", 2850000, 30), ("V16", 2990000, 35)], "MAT-100120": [("V02", 420000, 12), ("V01", 445000, 15)],
    "MAT-100121": [("V19", 1450000, 21), ("V12", 1520000, 28), ("V02", 1490000, 25)], "MAT-100122": [("V07", 41500, 10)],
    "MAT-100123": [("V07", 25800, 9)], "MAT-100130": [("V14", 1850000, 28), ("V01", 1920000, 35)],
    "MAT-100131": [("V14", 640000, 21)], "MAT-100140": [("V06", 2600000, 14), ("V02", 2480000, 21)],
    "MAT-100141": [("V02", 1900000, 18)], "MAT-100142": [("V12", 98000, 7), ("V19", 102900, 10)],
    "MAT-100150": [("V03", 8500, 3), ("V13", 8750, 7)], "MAT-100151": [("V13", 11000, 3), ("V03", 11650, 11)],
    "MAT-100152": [("V09", 520000, 4), ("V08", 566800, 7)], "MAT-100160": [("V16", 2400000, 21)],
    "MAT-100161": [("V25", 286000, 10)], "MAT-100162": [("V25", 74000, 7)],
    "MAT-100170": [("V07", 680000, 14)], "MAT-100171": [("V25", 1310000, 25)],
    "MAT-100172": [("V11", 52000, 5)], "MAT-100173": [("V07", 310000, 10)],
    "MAT-200101": [("V04", 310000, 4), ("V18", 322400, 8)], "MAT-200102": [("V05", 185000, 5), ("V04", 194250, 9)],
    "MAT-200103": [("V05", 236000, 10), ("V04", 248000, 12)], "MAT-200110": [("V10", 12000, 5), ("V18", 12360, 8)],
    "MAT-200111": [("V18", 21000, 4), ("V10", 22050, 11)], "MAT-200112": [("V10", 68000, 7), ("V18", 71000, 9)],
    "MAT-200113": [("V10", 32000, 7)], "MAT-200114": [("V10", 9500, 3), ("V18", 9800, 5)],
    "MAT-200115": [("V18", 18000, 4), ("V10", 18900, 6)], "MAT-200120": [("V22", 780000, 10), ("V18", 812000, 14)],
    "MAT-200121": [("V22", 6500, 3), ("V10", 6900, 5)], "MAT-300101": [("V12", 96000, 3), ("V20", 99000, 5)],
    "MAT-300102": [("V05", 186000, 10)], "MAT-300103": [("V11", 15000, 6), ("V10", 15600, 9)],
    "MAT-300104": [("V08", 85000, 5)], "MAT-300105": [("V11", 410000, 14)],
    "MAT-300106": [("V07", 64000, 10), ("V02", 67500, 14)], "MAT-400101": [("V06", 420000, 6), ("V20", 445200, 10)],
    "MAT-400102": [("V05", 48300, 7)], "MAT-400103": [("V19", 380000, 10), ("V05", 395000, 14)],
    "MAT-500101": [("V07", 42000, 7)], "MAT-500102": [("V08", 9800, 3)],
    "MAT-500103": [("V08", 7020, 7)], "MAT-500111": [("V22", 980000, 14)],
    "MAT-100180": [("V19", 27800, 5), ("V14", 29400, 8)], "MAT-100181": [("V14", 860000, 12), ("V01", 899000, 14)],
    "MAT-100182": [("V02", 133000, 5), ("V14", 128000, 8)], "MAT-100183": [("V07", 186000, 6), ("V08", 197000, 9)],
    "MAT-200130": [("V18", 480, 4), ("V10", 510, 6)], "MAT-200131": [("V04", 156000, 6), ("V07", 149000, 10)],
    "MAT-300120": [("V19", 3800, 5), ("V25", 4100, 7)], "MAT-300121": [("V11", 73000, 6), ("V07", 77500, 8)],
    "MAT-400110": [("V06", 273000, 7), ("V07", 285000, 9)], "MAT-400111": [("V05", 21800, 4), ("V06", 22700, 8)],
    "MAT-500120": [("V09", 28500, 3), ("V08", 30900, 6)], "MAT-500121": [("V22", 75000, 5), ("V08", 79500, 7)],
}
REVISED = {"MAT-200110": 11500, "MAT-200102": 178000, "MAT-100142": 98000}  # 10/1 재계약 단가(첫 거래처). 그 전은 표 값
MOQ = {"MAT-100102": 10, "MAT-100180": 5, "MAT-200130": 100, "MAT-300120": 20, "MAT-400111": 5}
STOCK = {"MAT-100101": 0, "MAT-100102": 4000, "MAT-200110": 18000, "MAT-200111": 9000, "MAT-100142": 5000, "MAT-100150": 12000,
         "MAT-200102": 2000, "MAT-100111": 25000, "MAT-500102": 30000, "MAT-300101": 3000}


def price(item, vendor, on):
    for v, p, lead in PRICES[item]:
        if v == vendor:
            if item in REVISED and vendor == PRICES[item][0][0] and on >= D("2026-10-01"):
                return REVISED[item], lead
            return p, lead
    raise KeyError((item, vendor))


def demo_hash(login):
    # 생성한 시연 SQL을 재현할 수 있도록 공개 시연 계정별 salt를 고정한다.
    salt = hashlib.sha256(f"vdf-demo:{login}".encode()).digest()[:16]
    return hash_secret("Comm!2026" if login == "VENFIT_COMM" else "Demo!2026", salt)


def tax_number(n):
    """9자리 일련번호에 사업자등록번호의 검증 숫자를 붙인다. 틀리면 벤핏이 그 업체를 추천에서 뺀다."""
    digits = f"{n:09d}"
    total = sum(int(d) * w for d, w in zip(digits, (1, 3, 7, 1, 3, 7, 1, 3, 5))) + int(digits[8]) * 5 // 10
    return f"{digits}{-total % 10}"


def master_sql():
    members = [("C01", *m) for m in MEMBERS] + [
        ("C02", "IC", "P50101", "PUR", "buyer", "한소재"),
        ("C02", "IC", "M50101", "PUR", "requester", "소재 요청자"),
        ("C02", "IC", "M50102", "PUR", "approver", "소재 승인자"),
        ("C02", "IC", "A50001", "PUR", "admin", "소재 관리자"),
    ]
    out = ["-- 가상 데이터. 실제 회사·거래처와 관계없음. C01 회사·본사·관리자·EA 단위는 bootstrap.sql 에 있다.",
           "-- 이 파일은 vdf/make_seed.py 로 만든 것이다. 직접 고치지 말고 생성기를 고쳐 다시 만든다. 품목은 OLED 패널 공장 설비 예비품·클린룸·공정 소모품·유틸리티 자재.",
           "INSERT INTO company VALUES ('C02','VDF소재','KRW');",
           insert("plant", ["company_id", "code", "name", "ship_to", "purchasing_dept", "buyer"], [("C01", *p) for p in PLANTS] + [("C02", "IC", "인천", "VDF소재 인천 창고", "PUR", None)]),
           insert("department", ["company_id", "plant_code", "code", "name"], [("C01", *d) for d in DEPTS] + [("C02", "IC", "PUR", "구매팀")]),
           insert("member", ["company_id", "plant_code", "login", "dept_code", "role", "name", "password_hash"],
                  [(*m, demo_hash(m[2])) for m in members]),
           insert("uom", ["code", "label_ko"], UOMS),
           # 가상 사업자등록번호: 실제 번호와 겹치지 않게 000-00 으로 시작한다. 도담 거래처(3000번대)와도 다르다
           insert("supplier", ["company_id", "code", "name", "active", "tax_number"], [("C01", c, n, 0 if c in INACTIVE else 1, tax_number(1000 + int(c[1:]))) for c, n in SUPPLIERS]
                  + [("C02", "V01", "소재상사", 1, tax_number(2001))]),
           "INSERT INTO supplier_purchasing_org VALUES ('C01','V20','PUR',1),('C01','V20','P100',1);",
           insert("contact", ["company_id", "vendor", "code", "name", "email"],
                  [("C01", c, "S1", f"{n} 영업", EMAIL.get(c, f"sales@{c.lower()}.example")) for c, n in SUPPLIERS]
                  + [("C02", "V01", "S1", "소재 영업", "sales@sojae.example")]),
           insert("item", ["company_id", "code", "name", "specification", "uom_code", "pack_uom_code", "pack_qty_milli"],
                  [("C01", c, n, s, u, pu, pq * 1000 if pq else None) for c, n, s, u, pu, pq in ITEMS]
                  + [("C02", "MAT-100101", "증발원 도가니", "알루미나, 10cc", "EA", None, None)])]
    rows_ = []
    for item, offers in PRICES.items():
        for i, (v, p, lead) in enumerate(offers):
            if item in REVISED and i == 0:
                rows_ += [("C01", v, item, "2026-01-01", "2026-09-30", "KRW", p, 1000, lead), ("C01", v, item, "2026-10-01", None, "KRW", REVISED[item], 1000, lead)]
            else:
                rows_.append(("C01", v, item, "2026-01-01", None, "KRW", p, MOQ.get(item, 1) * 1000, lead))
    out.append("-- 1순위는 그 품목 전문 업체. 2026-10-01 재계약으로 단가가 바뀐 품목은 이전 단가에 적용 종료일이 있다.")
    out.append(insert("supplier_price", ["company_id", "vendor", "item_code", "valid_from", "valid_to", "currency", "unit_minor", "minimum_qty_milli", "lead_days"], rows_))
    out.append(insert("stock_hint", ["company_id", "plant_code", "item_code", "qty_milli"], [("C01", "IC", k, v) for k, v in STOCK.items()]))
    return "\n".join(out)


# ---------------------------------------------------------------- 구매요청
# (번호, 요청일, 사업장, 요청자, 문서유형, 제목, 구매 목적, [(자재, 수량, 대상 설비)], 흐름)
# 흐름: direct=단가표로 바로 발주, bid=견적 경쟁 후 발주, open=견적 회신 대기, cancel=견적 뒤 구매 취소, wait=견적요청 전, 20/10=승인 대기
PRS = [
    (1000, "2026-09-01", "IC", "M20101", "ZMNT", "증착기 1호기 정기 PM 소모품", "증착기 1호기 분기 PM, 챔버 도어 O링·펌프 오일 교체", [("MAT-100121", 2, "증착기 1호기"), ("MAT-100142", 4, "증착기 1호기")], "bid"),
    (1001, "2026-09-02", "IC", "M20201", "ZCON", "9월 클린룸 소모품", "OLED 생산팀 월간 클린룸 소모품", [("MAT-200110", 20, ""), ("MAT-200111", 15, ""), ("MAT-200114", 30, "")], "direct"),
    (1002, "2026-09-04", "IC", "M20401", "ZMNT", "외조기 케미컬 필터 정기 교체", "외조기 1·2호기 케미컬 필터 교체 주기 도래(6개월)", [("MAT-200103", 12, "외조기 1·2호기")], "bid"),
    (1003, "2026-09-07", "PT", "M30201", "ZCON", "모듈 3라인 ACF·테플론 시트 보충", "COG 본딩 소모품 안전재고 미달", [("MAT-300105", 20, "COG 본딩기 3라인"), ("MAT-100172", 10, "COG 본딩기 3라인")], "direct"),
    (1004, "2026-09-08", "IC", "M20301", "ZCON", "검사실 방진복·방진화 교체", "검사실 방진복 세탁 한도 초과분 교체", [("MAT-200112", 30, ""), ("MAT-200113", 30, "")], "direct"),
    (1005, "2026-09-10", "AS", "M12345", "ZMNT", "TFE 증착기 A 히터·열전대 교체", "TFE 증착기 A 증발원 온도 헌팅, 히터·열전대 노후", [("MAT-100122", 8, "TFE 증착기 A"), ("MAT-100123", 12, "TFE 증착기 A")], "bid"),
    (1006, "2026-09-11", "IC", "M20101", "ZMNT", "반송 로봇 2호기 벨트·베어링 교체", "반송 로봇 2호기 Z축 소음, 벨트 마모", [("MAT-100151", 4, "반송 로봇 2호기"), ("MAT-100150", 10, "반송 로봇 2호기")], "direct"),
    (1007, "2026-09-14", "IC", "M20201", "ZMNT", "글라스 세정기 PVA 브러시 교체", "세정 후 파티클 불량 증가, 브러시 마모", [("MAT-100161", 6, "글라스 세정기 1호기")], "bid"),
    (1008, "2026-09-15", "PT", "M30101", "ZMNT", "라미네이터 롤러 표면 손상", "편광판 기포 불량, 라미네이션 롤러 표면 손상", [("MAT-100171", 2, "편광판 라미네이터 2호기")], "bid"),
    (1009, "2026-09-17", "IC", "M20401", "ZMNT", "PCW 순환펌프 2호기 씰 누수", "PCW 순환펌프 2호기 메커니컬 씰 누수, 열교환기 가스켓 동시 교체", [("MAT-400101", 1, "PCW 순환펌프 2호기"), ("MAT-400103", 2, "PCW 열교환기")], "bid"),
    (1010, "2026-09-21", "IC", "M20301", "ZCAP", "ESD 관리용 표면 저항 측정기 추가", "ESD 관리 구역 확대에 따른 측정기 추가", [("MAT-500111", 2, "")], "bid"),
    (1011, "2026-09-22", "IC", "M20101", "ZMNT", "드라이펌프 3대 정기 오버홀", "드라이펌프 운전 2만 시간 도래 3대 오버홀", [("MAT-100140", 3, "증착기 1·2호기 드라이펌프")], "bid"),
    (1012, "2026-09-24", "AS", "M12377", "ZCON", "증착 마스크 교체 작업 소모품", "TFE 라인 마스크 교체 작업용 내열 테이프·세정액", [("MAT-300103", 10, ""), ("MAT-300101", 6, "")], "direct"),
    (1013, "2026-09-28", "IC", "M20201", "ZMNT", "글라스 로더 흡착 패드 교체", "로더 흡착 패드 마모로 이송 에러 증가", [("MAT-100111", 60, "글라스 로더")], "direct"),
    (1014, "2026-09-29", "IC", "M20101", "ZMNT", "증착 챔버 뷰포트 윈도우 교체", "뷰포트 증착물 오염, 세정 불가분 교체", [("MAT-100120", 4, "증착기 2호기")], "bid"),
    (1015, "2026-10-05", "PT", "M30201", "ZCON", "실런트 디스펜서 니들 보충", "모듈 실링 공정 니들 막힘 교체분", [("MAT-300104", 10, "실런트 디스펜서")], "direct"),
    (1016, "2026-10-06", "IC", "M20401", "ZMNT", "DI수 필터 카트리지 정기 교체", "DI수 비저항 저하, 필터 교체 주기 도래", [("MAT-400102", 24, "초순수 공급 설비")], "direct"),
    (1017, "2026-10-08", "IC", "M20201", "ZMNT", "UV 경화 램프 교체", "실런트 경화 UV 램프 수명 도래(3,000시간)", [("MAT-100170", 4, "UV 경화기")], "bid"),
    (1018, "2026-10-12", "IC", "M20301", "ZCON", "10월 클린룸 소모품", "패널 품질팀 월간 클린룸 소모품", [("MAT-200110", 20, ""), ("MAT-200111", 15, ""), ("MAT-200115", 10, "")], "direct"),
    (1019, "2026-10-13", "IC", "M20101", "ZMNT", "크라이오펌프 재생 키트", "크라이오펌프 재생 주기 도래, 진공 도달 시간 지연", [("MAT-100141", 2, "스퍼터 1호기")], "bid"),
    (1020, "2026-10-15", "AS", "M12345", "ZMNT", "TFE 라인 로봇 케이블 단선", "TFE 라인 반송 로봇 케이블 단선, 예비 소진", [("MAT-100152", 1, "TFE 반송 로봇")], "direct"),
    (1021, "2026-10-19", "IC", "M20201", "ZCON", "글라스 카세트 보충", "6세대 글라스 카세트 슬롯 변형, 투입 수량 부족", [("MAT-100160", 6, "")], "bid"),
    (1022, "2026-10-20", "PT", "M30101", "ZMNT", "모듈 제어반 릴레이·퓨즈 예비품", "모듈 공장 제어반 예비품 보충", [("MAT-500102", 40, ""), ("MAT-500103", 5, "")], "direct"),
    (1023, "2026-10-22", "IC", "M20101", "ZMNT", "드라이에처 포커스 링 교체", "포커스 링 마모로 식각 균일도 저하", [("MAT-100130", 4, "드라이에처 2호기")], "bid"),
    (1024, "2026-10-26", "IC", "M20101", "ZMNT", "증착기 2호기 PM 소모품", "증착기 2호기 분기 PM 소모품", [("MAT-200110", 4, ""), ("MAT-200111", 5, ""), ("MAT-100142", 6, "증착기 2호기")], "rfq2"),
    (1025, "2026-10-27", "IC", "M20301", "ZMNT", "외관 검사기 LED 조명바 교체", "외관 검사기 조도 저하, 조명바 교체", [("MAT-100173", 6, "외관 검사기 2호기")], "bid"),
    (1026, "2026-10-29", "IC", "M20401", "ZMNT", "클린룸 3베이 FFU·ULPA 교체", "3베이 FFU 풍량 저하, 파티클 기준 초과", [("MAT-200101", 4, "클린룸 3베이"), ("MAT-200102", 4, "클린룸 3베이")], "bid"),
    (1027, "2026-11-02", "IC", "M20101", "ZMNT", "반송 로봇 3호기 정기 오버홀", "반송 로봇 3호기 연간 오버홀", [("MAT-100152", 1, "반송 로봇 3호기"), ("MAT-100151", 6, "반송 로봇 3호기"), ("MAT-100150", 9, "반송 로봇 3호기")], "rfq2"),
    (1028, "2026-11-03", "PT", "M30201", "ZCON", "모듈 라인 손목 접지 스트랩 교체", "ESD 점검에서 저항값 불량 스트랩 교체", [("MAT-200121", 40, "")], "direct"),
    (1029, "2026-11-05", "IC", "M20201", "ZMNT", "로더부 이오나이저 교체", "글라스 반송 중 정전기 파손 증가", [("MAT-200120", 3, "글라스 로더")], "bid"),
    (1030, "2026-11-06", "AS", "M12377", "ZCON", "레지스트 필터 카트리지 교체", "포토 공정 레지스트 필터 차압 상승", [("MAT-300102", 12, "포토 코터")], "bid"),
    (1031, "2026-11-09", "IC", "M20101", "ZMNT", "증착 챔버 온도센서 교체", "온도센서 드리프트, 교정 불가분 교체", [("MAT-500101", 8, "증착기 1호기")], "direct"),
    (1032, "2026-11-10", "IC", "M20301", "ZCON", "11월 클린룸 소모품", "패널 품질팀 월간 클린룸 소모품", [("MAT-200110", 25, ""), ("MAT-200114", 30, "")], "direct"),
    (1033, "2026-11-12", "IC", "M20401", "ZMNT", "PCW 열교환기 가스켓 교체", "PCW 열교환기 정기 분해 점검", [("MAT-400103", 4, "PCW 열교환기")], "bid"),
    (1034, "2026-11-16", "PT", "M30101", "ZMNT", "본딩 헤드 테플론 시트 보충", "모듈 3라인 본딩 헤드 테플론 시트 소진", [("MAT-100172", 15, "COG 본딩기 3라인")], "direct"),
    (1035, "2026-11-17", "IC", "M20101", "ZMNT", "증착기 1호기 QCM 센서 교체", "증착률 모니터 수명 경보", [("MAT-300106", 20, "증착기 1호기")], "bid"),
    (1036, "2026-11-19", "IC", "M20201", "ZMNT", "슬릿 코터 립 세정 블레이드 교체", "코팅 줄무늬 불량, 블레이드 마모", [("MAT-100162", 8, "슬릿 코터")], "open"),
    (1037, "2026-11-23", "AS", "M12345", "ZMNT", "TFE 증착기 B 엔드이펙터 교체", "엔드이펙터 포크 크랙 발견", [("MAT-100112", 2, "TFE 증착기 B")], "open"),
    (1038, "2026-11-24", "IC", "M20401", "ZMNT", "클린룸 5베이 ULPA 교체", "5베이 ULPA 차압 상승", [("MAT-200102", 10, "클린룸 5베이")], "open"),
    (1039, "2026-11-26", "IC", "M20301", "ZCON", "검사실 와이퍼·점착 매트", "검사실 소모품 보충", [("MAT-200111", 10, ""), ("MAT-200115", 6, "")], "wait"),
    (1040, "2026-11-27", "IC", "M20101", "ZMNT", "드라이에처 정전척 절연 시트 교체", "정전척 흡착력 저하", [("MAT-100131", 2, "드라이에처 1호기")], "20"),
    (1041, "2026-11-30", "PT", "M30201", "ZCON", "모듈 라인 IPA 보충", "모듈 라인 세정용 IPA 보충", [("MAT-300101", 10, "")], "10"),
]
DEPT_OF = {(m[0], m[1]): m[2] for m in MEMBERS}


def at(d, hm):
    return f"{d} {hm}:00"


class Book:
    def __init__(self):
        self.pr, self.prl, self.audit, self.rfq, self.rfql, self.po, self.pol, self.off, self.offl, self.award = ([] for _ in range(10))
        self.mail, self.deliv, self.att = [], [], []
        self.rfq_id = self.po_id = self.off_id = self.mail_id = 0
        self.rfq_day = {}
        self.events = []  # (시각, 행) audit 정렬용
        self.outbox, self.mail_outbox, self.processed = [], [], []  # 발행 끝난 이벤트(앱이 같은 변경에서 emit 하는 것)

    def ev(self, when, plant, actor, entity, record, before, after, reason):
        self.events.append((when, ("C01", plant, actor, entity, record, before, after, reason, when)))


B = Book()


def event(box, when, topic, type_, key, data):
    eid = hashlib.md5(f"{topic}:{type_}:{key}:{when}".encode()).hexdigest()  # 재현 가능한 id
    body = json.dumps({"id": eid, "type": type_, "key": str(key), "occurred_at": when.replace(" ", "T"), "data": data}, ensure_ascii=False)
    box.append((eid, topic, str(key), body, when, when))
    return eid
B.po_id = 3  # 1~3 은 RFQ-20261207-001 의 발송 건(테스트·매뉴얼이 order_id 1 을 쓴다)


def add_pr(pid, on, plant, who, dtype, title, reason, lines, state, need_days=None, extra=None):
    dept = DEPT_OF[(plant, who)]
    need = (D(on) + timedelta(days=need_days or rng.choice([14, 17, 21, 24]))).isoformat()
    pdept = "P100" if plant == "AS" else "PUR"
    B.pr.append((pid, "C01", plant, who, on, need, reason, title, dept, pdept, (extra or {}).get("remark", ""), state, dtype))
    for n, (code, qty_, equip) in enumerate(lines, 1):
        B.prl.append(("C01", pid, n, code, "", "", ITEM[code][3], qty_ * 1000, None, equip, ""))
    t = D(on)
    B.ev(at(on, f"09:{10 + pid % 40:02d}"), plant, who, "purchase_request", f"PR-{pid}", None, "10", "구매요청 등록")
    if state in ("20", "30"):
        B.ev(at(t + timedelta(days=1), "10:20"), plant, LEAD[(plant, dept)], "purchase_request", f"PR-{pid}", "10", "20", "요청 내용 확인, 승인합니다.")
    if state == "30":
        B.ev(at(t + timedelta(days=2), "15:10"), plant, SECOND[plant], "purchase_request", f"PR-{pid}", "20", "30", "구매 진행 가능")
    return need


def new_rfq(plant, on, buyer, title, lines):
    """lines = [(pr_id, pr_line, code, qty, need)] → rfq id"""
    B.rfq_id += 1
    k = B.rfq_day[on] = B.rfq_day.get(on, 0) + 1
    name = f"RFQ-{on.replace('-', '')}-{k:03d}"
    due = (D(on) + timedelta(days=3)).isoformat()
    B.rfq.append((B.rfq_id, "C01", plant, name, "STANDARD", title, 0, on, buyer, f"구매팀 {NAME[(plant, buyer)]}", f"{due} 18:00", "KRW",
                  "납품 및 검수 완료 후 30일", 30, "", 1, ""))
    for n, (pid, pl, code, qty_, need) in enumerate(lines, 1):
        it = ITEM[code]
        B.rfql.append(("C01", B.rfq_id, n * 10, pid, pl, code, it[1], it[2], qty_ * 1000, it[3], need, SHIP[plant], 1))
    B.ev(at(on, "11:00"), plant, buyer, "rfq", str(B.rfq_id), None, "created", "견적요청서 작성 (일반 물품 견적)")
    return B.rfq_id, name, due, lines


def new_doc(rid, name, plant, vendor, lines, on, buyer):
    B.po_id += 1
    B.po.append([B.po_id, "C01", f"{name}-{vendor}", rid, name, vendor, "S1", plant, "KRW", SHIP[plant], "draft", None])
    for n, (pid, pl, code, qty_, need) in enumerate(lines, 1):
        B.pol.append(["C01", B.po_id, n * 10, pid, pl, code, ITEM[code][3], qty_ * 1000, None, None, None])
    B.ev(at(on, "11:05"), plant, buyer, "purchase_order", str(B.po_id), None, "draft", f"{doc_no('RFQ', B.po_id)} 발송 건 생성 ({vendor})")
    return B.po_id


def rfq_body(rid, oid):
    r = next(x for x in B.rfq if x[0] == rid)
    out = [f"견적요청서 {doc_no('RFQ', oid)} (일반 물품 견적)", f"제목: {r[5]}", f"구매기업: VDF디스플레이 / 구매 담당자: {r[9]}",
           f"요청일: {r[7]} / 견적 제출 기한: {r[10]}", f"통화: KRW / 지급 조건: {r[12]}", "요구 견적 유효기간: 견적 제출일로부터 30일 이상",
           "부분 견적: 허용", "", "[구매 요청 품목]"]
    for ln in (x for x in B.rfql if x[1] == rid):
        out.append(" / ".join([f"{ln[2]}. {ln[6]}", ln[7], f"{ln[8] // 1000} {ln[9]}", f"요구 납기 {ln[10]}", f"납품 장소 {ln[11]}", "대체품 허용"]))
    out += ["", "[회신 항목] 품목마다 적어 주세요. 공급하지 않는 품목은 비워 두시면 됩니다.", ", ".join(policy.COMMON_RESPONSE), "", "본 견적요청은 발주를 보장하지 않습니다."]
    return "\n".join(out)


def mail(oid, plant, buyer, template, when, state):
    o = next(x for x in B.po if x[0] == oid)
    B.mail_id += 1
    vendor = o[5]
    if template == "RFQ":
        subject, body = f"[VDF디스플레이] 견적 요청 {doc_no('RFQ', oid)}", f"{SUP[vendor]} 담당자님께,\n\n아래와 같이 견적을 요청드립니다.\n\n{rfq_body(o[3], oid)}\n\nVDF디스플레이 구매팀 드림"
    else:
        lines = "\n".join(f"- {l[5]} {l[7] // 1000}{l[6]} × {l[8]:,}원, 납기 {l[10]}" for l in B.pol if l[1] == oid and l[7] > 0)
        subject = f"[VDF디스플레이] 발주서 {doc_no('PO', oid)}"
        body = f"{SUP[vendor]} 담당자님께,\n\n아래와 같이 발주합니다. 납기 안에 납품해 주시고, 일정이 바뀌면 회신 부탁드립니다.\n\n{lines}\n\n납품 장소: {SHIP[plant]}\nVDF디스플레이 구매팀 드림"
    to = EMAIL.get(vendor, f"sales@{vendor.lower()}.example")
    B.mail.append(("C01", B.mail_id, oid, buyer, plant, template, subject, body, None, to, 1, state))
    B.deliv.append(("C01", B.mail_id, to, f"seed-{template.lower()}-{B.mail_id}", 1, "accepted", when))
    B.processed.append((event(B.mail_outbox, when, "vdf.mail.events", "MailDispatched", oid,
                              {"company": "C01", "plant": plant, "login": buyer, "order_id": oid, "message_id": B.mail_id}), when))
    if template == "RFQ":
        o[10] = "sent"
        B.ev(when, plant, buyer, "purchase_order", str(oid), "draft", "sent", f"견적요청 메일 {B.mail_id} 발송")


def place(oid, prices, when, plant, buyer, reason, award_offer=None):
    o = next(x for x in B.po if x[0] == oid)
    for l in (x for x in B.pol if x[1] == oid):
        if l[2] in prices:
            qty_, unit, due = prices[l[2]]
            l[7], l[8], l[9], l[10] = qty_, unit, 1000, due
        else:
            l[7] = 0
    before = o[10]
    o[10], o[11] = "purchase", when
    if award_offer:
        B.award.append(("C01", oid, award_offer, buyer, when))
        event(B.outbox, when, "vdf.purchase.events", "PurchaseOrderAwarded", oid, {"company": "C01", "order_id": oid, "offer_id": award_offer})
    else:
        event(B.outbox, when, "vdf.purchase.events", "PurchaseOrderConfirmed", oid, {"company": "C01", "order_id": oid})
    B.ev(when, plant, buyer, "purchase_order", str(oid), before, "purchase", reason)


def cancel(oid, when, plant, buyer, reason):
    o = next(x for x in B.po if x[0] == oid)
    B.ev(when, plant, buyer, "purchase_order", str(oid), o[10], "cancel", reason)
    o[10] = "cancel"
    event(B.outbox, when, "vdf.purchase.events", "PurchaseOrderCancelled", oid, {"company": "C01", "order_id": oid})
    for i, message in enumerate(B.mail):
        if message[2] == oid:
            B.mail[i] = message[:-1] + ("closed",)


def offer(oid, plant, buyer, received, lines, valid=30, partial=False):
    """lines = rfq 줄 → 견적. 단가표 단가 ±6% (공급사 단가표가 없으면 1순위 단가 기준)."""
    o = next(x for x in B.po if x[0] == oid)
    vendor = o[5]
    B.off_id += 1
    num = f"{vendor}-Q{received[2:4]}{received[5:7]}{B.off_id:03d}"
    B.off.append(("C01", B.off_id, oid, 1, num, (D(received[:10]) + timedelta(days=valid)).isoformat(), "KRW",
                  rng.choice(["월말 마감 익월 30일", "납품 후 30일 현금", "검수 후 45일"]), rng.choice([0, 0, 0, 30000, 50000]), received))
    got = {}
    for n, (pid, pl, code, qty_, need) in enumerate(lines, 1):
        if partial and n == len(lines) and len(lines) > 1:
            continue
        base = next((p for v, p, _ in PRICES[code] if v == vendor), PRICES[code][0][1])
        lead = next((l for v, _, l in PRICES[code] if v == vendor), PRICES[code][0][2] + 5)
        unit = int(round(base * rng.uniform(0.94, 1.06), -2 if base >= 10000 else -1))
        due = (D(received[:10]) + timedelta(days=lead)).isoformat()
        B.offl.append(("C01", B.off_id, oid, n * 10, qty_ * 1000, unit, 1000, due))
        got[n * 10] = (qty_ * 1000, unit, due)
    B.ev(received, plant, buyer, "vendor_offer", str(B.off_id), None, "rev1", f"{doc_no('RFQ', oid)} 회신 견적 등록")
    return B.off_id, got


def vendors_for(lines, k=3):
    vs = []
    for _, _, code, _, _ in lines:
        for v, _, _ in PRICES[code]:
            if v not in INACTIVE and v not in vs:
                vs.append(v)
    return vs[:k]


def seed_request(pid, on, plant, who, dtype, title, reason, items, flow, need_days=None):
    state = flow if flow in ("10", "20") else "30"
    need = add_pr(pid, on, plant, who, dtype, title, reason, items, state, need_days)
    if flow in ("10", "20", "wait", "rfq2"):
        return
    buyer = rng.choice(BUYER[plant])
    day = (D(on) + timedelta(days=rng.choice([3, 4]))).isoformat()
    lines = [(pid, n, code, qty_, need) for n, (code, qty_, _) in enumerate(items, 1)]
    if flow == "direct":  # 단가표 1순위 거래처로 바로 발주
        rid, name, due, _ = new_rfq(plant, day, buyer, title, lines)
        by = {}
        for ln in lines:
            by.setdefault(PRICES[ln[2]][0][0], []).append(ln)
        for vendor, mine in by.items():
            oid = new_doc(rid, name, plant, vendor, lines, day, buyer)
            when = at(day, "16:" + f"{10 + len(B.po) % 40:02d}")
            pr_ = {}
            for n, ln in enumerate(lines, 1):
                if ln in mine:
                    unit, lead = price(ln[2], vendor, D(day))
                    pr_[n * 10] = (ln[3] * 1000, unit, (D(day) + timedelta(days=lead)).isoformat())
            place(oid, pr_, when, plant, buyer, "단가표 단가로 바로 발주 확정")
            mail(oid, plant, buyer, "PO", at(day, "16:50"), "queued")
        return
    rid, name, due, _ = new_rfq(plant, day, buyer, title, lines)
    docs = [new_doc(rid, name, plant, v, lines, day, buyer) for v in vendors_for(lines)]
    for oid in docs:
        mail(oid, plant, buyer, "RFQ", at(day, "14:00"), "queued")
    got = {}
    for i, oid in enumerate(docs):
        if flow == "open" and i == len(docs) - 1 and len(docs) > 1:
            continue  # 마지막 공급사는 아직 회신 없음
        recv = at((D(day) + timedelta(days=1 + i % 3)).isoformat(), f"{10 + i}:{rng.randint(0, 5)}0")
        got[oid] = offer(oid, plant, buyer, recv, lines, partial=(i == 1))
    if flow == "open":
        return
    if flow == "cancel":  # 견적은 받았으나 요청 부서가 구매를 취소
        for oid in docs:
            cancel(oid, at((D(due) + timedelta(days=1)).isoformat(), "09:40"), plant, buyer, "요청 부서 구매 취소: 설비 개조 일정 연기")
        return
    total = lambda g: sum(q_ * u // 1000 for q_, u, _ in g[1].values()) / max(1, len(g[1])) - 10 ** 9 * len(g[1])
    win = min(got, key=lambda o: total(got[o]))
    when = at((D(due) + timedelta(days=1)).isoformat(), "10:30")
    place(win, got[win][1], when, plant, buyer, f"견적 {got[win][0]}로 발주 확정", award_offer=got[win][0])
    for m in B.mail:
        if m[2] == win and m[5] == "RFQ":
            B.mail[B.mail.index(m)] = m[:-1] + ("closed",)
    for oid in docs:
        if oid != win:
            cancel(oid, at((D(due) + timedelta(days=1)).isoformat(), "10:40"), plant, buyer, "다른 공급사 견적으로 발주 확정, 낙찰 제외")
    mail(win, plant, buyer, "PO", at((D(due) + timedelta(days=1)).isoformat(), "11:20"), "queued")

# 6~8월 이력. PR-1000 앞 번호(980~)로 먼저 만들어 견적요청·발송 건 번호도 날짜 순서를 따른다.
HISTORY = [
    ("IC", "M20101", "MAT-100180", 10, "로드록 밸브 기밀 저하"),
    ("AS", "M12345", "MAT-100181", 2, "스퍼터 타깃 교체에 맞춘 실드 갱신"),
    ("PT", "M30101", "MAT-100182", 4, "모듈 진공 매니폴드 벨로스 균열"),
    ("IC", "M20201", "MAT-100183", 5, "로드록 압력 스위치 영점 편차"),
    ("IC", "M20301", "MAT-200130", 500, "검사실 표면 이물 대응"),
    ("AS", "M12377", "MAT-200131", 4, "TFE 라인 클린룸 차압 측정점 추가"),
    ("PT", "M30201", "MAT-300120", 40, "코터 노즐 교체 작업용 예비 가스켓 확보"),
    ("PT", "M30101", "MAT-300121", 8, "모듈 검사기 편광 교정", "cancel"),
    ("IC", "M20401", "MAT-400110", 3, "DI 순환 라인 유량계 응답 지연"),
    ("AS", "M12345", "MAT-400111", 10, "냉각수 스트레이너 정기 세척분 교체"),
    ("IC", "M20201", "MAT-500120", 6, "글라스 로더 엔코더 케이블 피복 손상"),
    ("PT", "M30201", "MAT-500121", 8, "편광 부착 공정 이오나이저 팬 마모"),
    ("AS", "M12377", "MAT-100110", 24, "TFE 챔버 글라스 이송 핀 예비 수량 보충"),
    ("IC", "M20101", "MAT-100121", 2, "증착기 챔버 도어 헬륨 누설 점검"),
    ("IC", "M20401", "MAT-200103", 8, "외조기 필터 정기 교체"),
    ("PT", "M30101", "MAT-100151", 12, "모듈 이송 장치 벨트 늘어짐"),
    ("IC", "M20301", "MAT-200115", 20, "품질동 클린룸 출입구 점착 매트 보충"),
    ("AS", "M12345", "MAT-300106", 20, "증착률 정기 교정용 센서 교체"),
    ("IC", "M20201", "MAT-100161", 4, "세정기 브러시 수명 도래"),
    ("PT", "M30201", "MAT-500101", 8, "본딩 열판용 온도센서 온도 편차"),
]
for i, (plant, who, code, amount, reason, *flow) in enumerate(HISTORY):
    on = (D("2026-06-02") + timedelta(days=4 * i)).isoformat()
    seed_request(980 + i, on, plant, who, "ZMNT", ITEM[code][1] + " 구매", reason,
                 [(code, amount, "")], flow[0] if flow else "bid", max(21, 9 + max(lead for _, _, lead in PRICES[code])))

for request in PRS:
    seed_request(*request)


# PR-1024·1027 을 묶은 견적요청서: 공급사마다 자기 품목만 단가표 단가로 확정 (V12 진공펌프 오일 6EA 98,000원, 납기 11-25)
lines2 = [(1024, 1, "MAT-200110", 4, "2026-11-23"), (1024, 2, "MAT-200111", 5, "2026-11-23"), (1024, 3, "MAT-100142", 6, "2026-11-23"),
          (1027, 1, "MAT-100152", 1, "2026-11-26"), (1027, 2, "MAT-100151", 6, "2026-11-26"), (1027, 3, "MAT-100150", 9, "2026-11-26")]
for r in B.pr:
    if r[0] in (1024, 1027):
        B.pr[B.pr.index(r)] = r[:5] + (("2026-11-23" if r[0] == 1024 else "2026-11-26"),) + r[6:]
rid, name, due, _ = new_rfq("IC", "2026-11-16", "P20101", "증착기 2호기 PM·반송 로봇 3호기 오버홀 자재", lines2)
for vendor, rows_n in (("V10", [1]), ("V18", [2]), ("V12", [3]), ("V09", [4]), ("V13", [5]), ("V03", [6])):
    oid = new_doc(rid, name, "IC", vendor, lines2, "2026-11-16", "P20101")
    when = "2026-11-18 10:05:00" if vendor == "V12" else at("2026-11-18", f"10:{10 + rows_n[0]:02d}")
    pr_ = {}
    for n in rows_n:
        ln = lines2[n - 1]
        unit, lead = price(ln[2], vendor, D("2026-11-18"))
        pr_[n * 10] = (ln[3] * 1000, unit, (D("2026-11-18") + timedelta(days=lead)).isoformat())
    place(oid, pr_, when, "IC", "P20101", "단가표 단가로 바로 발주 확정")
    mail(oid, "IC", "P20101", "PO", at("2026-11-18", "11:00"), "queued")

# PR-1042 (Ven:Fit E2E 기준): 증착기 2호기 도가니, 등록 상태
B.pr.append((1042, "C01", "IC", "M20101", "2026-12-01", "2026-12-18", "증착기 2호기 증발원 도가니 균열, PM 교체", "", "FAC", "PUR", "", "10", "ZMNT"))
B.prl += [("C01", 1042, 1, "MAT-100101", "", "", "EA", 10000, None, "증착기 2호기", ""), ("C01", 1042, 2, "MAT-100102", "", "", "EA", 20000, None, "증착기 2호기", "")]
B.ev("2026-12-01 09:00:00", "IC", "M20101", "purchase_request", "PR-1042", None, "10", "구매요청 등록")

# PR-1043 (Ven:Fit 가상 고객사 PR 양식 예시): 아산 TFE 증착기 A 정기 보전, 30번은 미등록 자재
B.pr.append((1043, "C01", "AS", "M12345", "2026-12-07", "2026-12-28", "TFE 증착기 A 정기 PM 및 노후 부품 교체", "TFE 증착기 정기 보전 부품 구매", "MNT", "P100",
             "모든 품목은 당사 표준 사양에 적합해야 함\n납품 장소: 아산 제1공장 자재창고 (창고코드: WH01)\n기타 문의: 설비보전팀 김민준 (내선 4231)", "30", "ZMNT"))
B.prl += [("C01", 1043, 10, "MAT-100110", "", "", "EA", 20000, "2026-12-24", "TFE 증착기 A", "정기 교체 (기존 사양 동일)"),
          ("C01", 1043, 20, "MAT-300106", "", "", "EA", 10000, "2026-12-24", "TFE 증착기 A", "증착률 모니터 수명 경보"),
          ("C01", 1043, 30, None, "피라니 진공 게이지", "측정범위 5×10⁻⁴~1,000 Torr, DC 24V, 아날로그 출력 0~10V", "EA", 5000, "2026-12-28", "TFE 증착기 B",
           "신규 적용 (제조사 무관, 동등 사양 허용)")]
B.ev("2026-12-07 09:12:00", "AS", "M12345", "purchase_request", "PR-1043", None, "10", "구매요청 등록")
B.ev("2026-12-07 10:24:00", "AS", "M10021", "purchase_request", "PR-1043", "10", "20", "요청 내용 확인, 승인합니다.")
B.ev("2026-12-07 14:03:00", "AS", "P10007", "purchase_request", "PR-1043", "20", "30", "구매 진행 가능")
B.rfq_id += 1
B.rfq.append((B.rfq_id, "C01", "AS", "RFQ-20261207-001", "STANDARD", "TFE 증착기 정기 보전 부품 견적 요청", 0, "2026-12-07", "P10031", "구매팀 박민수",
              "2026-12-10 18:00", "KRW", "납품 및 검수 완료 후 30일", 30, "", 1,
              "배송비 및 부가가치세 포함 여부 명시\n기존 설비와의 호환 여부 확인\n대체품 제안 시 제품 사양서 첨부\n요청 수량 전체를 공급하기 어려운 경우 공급 가능 수량 명시\n견적 유효기간 및 지급 조건 명시"))
r1 = [(10, "MAT-100110", "글라스 리프트 핀", "알루미나 세라믹, φ6 x 120mm", "LP-A6120", 20000, "2026-12-24"),
      (20, "MAT-300106", "QCM 크리스탈 센서", "6MHz, 금 전극", "QC-6G", 10000, "2026-12-24"),
      (30, None, "피라니 진공 게이지", "5×10⁻⁴~1,000 Torr, DC 24V", "", 5000, "2026-12-28")]
B.rfql_r1 = [("C01", B.rfq_id, n, 1043, n, code, nm, spec, model, qm, "EA", need, "아산 제1공장 자재창고", 1) for n, code, nm, spec, model, qm, need in r1]
for oid, vendor in ((1, "V14"), (2, "V16"), (3, "V07")):
    B.po.append([oid, "C01", f"RFQ-20261207-001-{vendor}", B.rfq_id, "RFQ-20261207-001", vendor, "S1", "AS", "KRW", "아산 제1공장 자재창고", "draft", None])
    for n, code, *_rest in r1:
        B.pol.append(["C01", oid, n, 1043, n, code, "EA", _rest[3], None, None, None])
B.ev("2026-12-07 15:20:00", "AS", "P10031", "rfq", str(B.rfq_id), None, "created", "견적요청서 작성 (일반 물품 견적)")

seed_request(1044, "2026-12-15", "IC", "M20401", "ZMNT", "DI 순환 여과기 연말 점검", "DI수 순환 필터 차압 상승",
             [("MAT-400102", 6, "DI 순환 라인")], "open")
add_pr(1045, "2026-12-16", "PT", "M30201", "ZMNT", "모듈 본딩기 제어 릴레이 교체", "릴레이 투입 접점 불량",
       [("MAT-500102", 20, "모듈 본딩기")], "10")
B.ev("2026-12-17 10:20:00", "PT", "M30202", "purchase_request", "PR-1045", "10", "10", "반려: 설비별 교체 대상과 예비 수량 확인 후 재상신")


# PR-1043 첨부: 작은 견본 PDF·PNG
ATTACHMENTS = """INSERT INTO attachment(company_id,plant_code,owner,owner_id,line_no,filename,mime_type,content,uploaded_by,uploaded_at) VALUES
 ('C01','AS','purchase_request',1043,0,'TFE증착기_PM부품사양서.pdf','application/pdf',X'255044462D312E340A312030206F626A0A3C3C202F54797065202F436174616C6F67202F5061676573203220302052203E3E0A656E646F626A0A322030206F626A0A3C3C202F54797065202F5061676573202F4B696473205B33203020525D202F436F756E742031203E3E0A656E646F626A0A332030206F626A0A3C3C202F54797065202F50616765202F506172656E74203220302052202F4D65646961426F78205B30203020353935203834325D202F436F6E74656E7473203420302052202F5265736F7572636573203C3C202F466F6E74203C3C202F4631203520302052203E3E203E3E203E3E0A656E646F626A0A342030206F626A0A3C3C202F4C656E677468203831203E3E0A73747265616D0A4254202F4631203134205466203732203736302054642028506E65756D617469632073797374656D2070617274732073706563696669636174696F6E202864656D6F2073616D706C65292920546A2045540A656E6473747265616D0A656E646F626A0A352030206F626A0A3C3C202F54797065202F466F6E74202F53756274797065202F5479706531202F42617365466F6E74202F48656C766574696361203E3E0A656E646F626A0A787265660A3020360A303030303030303030302036353533352066200A30303030303030303039203030303030206E200A30303030303030303538203030303030206E200A30303030303030313135203030303030206E200A30303030303030323431203030303030206E200A30303030303030333732203030303030206E200A747261696C65720A3C3C202F53697A652036202F526F6F74203120302052203E3E0A7374617274787265660A3434320A2525454F460A','M12345','2026-12-07 09:10:00'),
 ('C01','AS','purchase_request',1043,0,'TFE라인A_설비배치도.png','image/png',X'89504E470D0A1A0A0000000D49484452000000080000000808020000004B6D29DC0000001149444154789C63D0ABDD8615310C2D090059C65841C6D0C0800000000049454E44AE426082','M12345','2026-12-07 09:11:00');
"""


def receipt_seed():
    """시연 입고 이력: 납기가 11-30 까지인 발주 품목은 납기일에 입고하고, 그 뒤는 미입고로 남긴다. 최초 라인은 부분 입고와 역분개를 함께 보여 준다."""
    placed = {order[0] for order in B.po if order[10] == "purchase"}
    lines = [line for line in B.pol if line[1] in placed and line[7] > 0 and line[10]]
    receipts = []
    for i, line in enumerate(x for x in lines if x[10] <= "2026-11-30"):
        company, order_id, line_no = line[:3]
        qty, due = line[7], date.fromisoformat(line[10])
        moves = [(qty, due, "101", 0)]
        if i == 0 and qty > 1:
            part = qty // 2
            moves = [(part, due, "101", 0), (part, due + timedelta(days=1), "102", 1),
                     (qty, due + timedelta(days=2), "101", 0)]
        for n, (amount, posting_date, movement, reversal) in enumerate(moves, 1):
            receipts.append((company, order_id, line_no, f"GR-{order_id}-{line_no}-{n}", posting_date.isoformat(), amount, movement, reversal))
    return receipts


def purchase_sql():
    att = ATTACHMENTS
    audit = [r for _, r in sorted(B.events, key=lambda e: e[0])]
    out = ["-- 가상 데이터. vdf/make_seed.py 로 만든 것이다. 직접 고치지 말고 생성기를 고쳐 다시 만든다: 2026년 6~12월 구매요청·견적요청·회신 견적·발주 이력.",
           "-- 고정값: 구매요청 id 1042(SAP 번호 10001042, Ven:Fit E2E 기준 요청, 등록 상태), id 1043·RFQ-20261207-001(가상 고객사 양식 예시, 발송 건 1~3 draft).",
           insert("purchase_request", ["id", "company_id", "plant_code", "requested_by", "requested_on", "need_by", "reason", "title", "dept_code", "purchasing_dept", "remark", "pa_001", "doc_type"], B.pr),
           insert("purchase_request_line", ["company_id", "request_id", "line_no", "product_code", "item_name", "specification", "uom_code", "qty_milli", "need_by", "equipment", "note"], B.prl),
           "-- 첨부는 작은 견본 파일이다.", att,
           insert("rfq", ["id", "company_id", "plant_code", "name", "rfq_type", "title", "urgent", "requested_on", "buyer", "contact", "due_at", "currency", "payment_terms", "valid_days", "delivery_terms", "partial_ok", "remark"], B.rfq),
           insert("rfq_line", ["company_id", "rfq_id", "line_no", "request_id", "request_idx", "item_code", "item_name", "specification", "qty_milli", "uom_code", "need_by", "ship_to", "substitute_ok"], B.rfql),
           insert("rfq_line", ["company_id", "rfq_id", "line_no", "request_id", "request_idx", "item_code", "item_name", "specification", "model_no", "qty_milli", "uom_code", "need_by", "ship_to", "substitute_ok"], B.rfql_r1),
           insert("purchase_order", ["id", "company_id", "name", "rfq_id", "alternative_group", "partner_id", "contact_code", "plant_code", "currency", "ship_to", "state", "confirmed_at"], sorted(B.po)),
           insert("purchase_order_line", ["company_id", "order_id", "line_no", "request_id", "request_idx", "product_code", "uom_code", "qty_milli", "unit_minor", "tax_bp", "delivery_on"], sorted(B.pol, key=lambda l: (l[1], l[2]))),
           insert("vendor_offer", ["company_id", "id", "order_id", "revision", "external_number", "valid_till", "currency", "payment_terms", "shipping_minor", "received_at"], B.off),
           insert("vendor_offer_line", ["company_id", "offer_id", "order_id", "order_line", "offered_milli", "unit_minor", "tax_bp", "delivery_on"], B.offl),
           insert("award", ["company_id", "order_id", "offer_id", "actor", "awarded_at"], B.award),
           "-- 시연용 입고·역분개 자료. 과거 DB에 합성 입고를 이관하지 않는다.",
           insert("goods_receipt", ["company_id", "order_id", "line_no", "reference_document", "posting_date", "qty_milli", "movement_type", "is_reversal"], receipt_seed()),
           insert("audit_event", ["company_id", "plant_code", "actor", "entity", "record_id", "before_state", "after_state", "reason", "happened_at"], audit),
           "-- 발주 확정·낙찰·취소 때 앱이 내는 이벤트(발행 끝남)와 메일 서비스의 발송 이벤트 처리 기록.",
           insert("outbox_event", ["id", "topic", "key", "body", "created_at", "published_at"], sorted(B.outbox, key=lambda e: e[4])),
           insert("processed_event", ["id", "processed_at"], B.processed)]
    return "\n".join(out)


# ---------------------------------------------------------------- 받은 메일(공급사 회신)
# 견적 회신(첨부 견적서), 일부 품목 제외, 회신 대기 공급사의 기한 연장·규격 문의, 발주서 수령 확인, 납기 변경 요청.
# 난수는 따로 써서 위에서 만든 구매·기준정보 데이터는 그대로 둔다.
irng = random.Random(20261209)
REPLIERS = [("김도윤", "과장"), ("이서준", "대리"), ("박하은", "차장"), ("최지우", "대리"), ("정민재", "부장"), ("강수아", "과장"), ("윤태현", "대리"), ("장예린", "과장")]
UNREAD_FROM = "2026-12-01"  # 이 뒤에 받은 메일은 아직 안 읽음. 견적 회신은 견적으로 등록했으니 읽음


def shifted(when, days=0, hm=None):
    d = (D(when[:10]) + timedelta(days=days)).isoformat()
    return at(d, hm) if hm else f"{d} {when[11:]}"


def inbound():
    out = []
    def reply(m, received, body, attachment=None, read=True):
        v = next(x for x in B.po if x[0] == m[2])[5]
        n, t = REPLIERS[int(v[1:]) % len(REPLIERS)]
        text = (f"VDF디스플레이 {NAME[(m[4], m[3])]} 님께,\n\n{SUP[v]} {n} {t}입니다.\n{body}\n\n"
                f"{SUP[v]} 영업팀 {n} {t}\n02-{3000 + int(v[1:]) * 37}-{1000 + int(v[1:]) * 211 % 9000}")
        out.append([m[4], m[1], m[2], m[9], f"{SUP[v]} {n}", f"RE: {m[6]}", text, attachment, received, received[:11] + "17:30:00" if read else None])
    rfq_lines = lambda rid: [x for x in B.rfql if x[1] == rid]
    sent = {d[1]: d[6] for d in B.deliv}
    for m in B.mail:
        o = next(x for x in B.po if x[0] == m[2])
        if m[5] == "RFQ":
            off = next((f for f in B.off if f[2] == m[2]), None)
            lines = rfq_lines(o[3])
            if off:
                got = {l[3]: l for l in B.offl if l[1] == off[1]}
                rows_ = []
                for ln in lines:
                    if ln[2] in got:
                        g = got[ln[2]]
                        rows_.append(f"- {ln[5]} {ln[6]} {g[4] // 1000}{ln[9]} × {g[5]:,}원, 납기 {g[7]}")
                    else:
                        rows_.append(f"- {ln[5]} {ln[6]}: 당사 취급 품목이 아니어서 이번 견적에서 제외했습니다.")
                body = (f"요청하신 견적요청 {doc_no('RFQ', o[0])} 건 견적서를 첨부와 같이 보내드립니다.\n\n[견적 요약] 견적번호 {off[4]}\n" + "\n".join(rows_)
                        + f"\n배송비: {off[8]:,}원 / 부가세 별도 / 지급 조건: {off[7]} / 견적 유효기한: {off[5]}\n\n검토 후 회신 부탁드립니다. 감사합니다.")
                reply(m, off[9], body, f"견적서_{off[4]}.pdf")
            elif o[10] == "sent":  # 회신 대기: 기한 연장 요청 또는 규격 문의
                r = next(x for x in B.rfq if x[0] == o[3])
                ln = lines[0]
                if irng.random() < 0.5:
                    body = (f"견적요청 {doc_no('RFQ', o[0])} 건 관련하여 제조사 재고를 확인하고 있습니다.\n견적 제출 기한({r[10][:10]})을 "
                            f"{(D(r[10][:10]) + timedelta(days=2)).isoformat()}까지 연장해 주실 수 있을지 문의드립니다.\n가능하시면 회신 부탁드립니다.")
                else:
                    body = (f"견적요청 {doc_no('RFQ', o[0])} 건 견적 준비 중 확인할 사항이 있어 연락드립니다.\n{ln[5]} {ln[6]}({ln[7]}) 건은 기존 설비 장착 제품과 같은 사양으로 보면 될까요?\n"
                            "도면이나 기존 제품 사진을 보내 주시면 호환 여부를 확인해 견적드리겠습니다.")
                received = shifted(sent[m[1]], 1, f"{irng.choice([9, 10, 13, 15]):02d}:{irng.choice([5, 25, 40]):02d}")
                reply(m, received, body, read=received < UNREAD_FROM)
        else:  # 발주서 메일
            lines = [l for l in B.pol if l[1] == m[2] and l[7] > 0]
            received = shifted(sent[m[1]], 1, f"{irng.choice([9, 10, 11, 14]):02d}:{irng.choice([0, 15, 35, 50]):02d}")
            k = irng.random()
            if k < 0.12 and lines:
                l = lines[0]
                body = (f"발주서 {doc_no('PO', o[0])} 잘 받았습니다.\n다만 {l[5]} {ITEM[l[5]][1]} 건은 제조사 입고가 늦어져 납기를 {l[10]}에서 "
                        f"{(D(l[10]) + timedelta(days=5)).isoformat()}로 조정 요청드립니다.\n나머지 품목은 예정대로 납품하겠습니다. 양해 부탁드립니다.")
                reply(m, received, body, read=received < UNREAD_FROM)
            elif k < 0.75:
                body = f"발주서 {doc_no('PO', o[0])} 잘 받았습니다.\n요청하신 납기에 맞춰 {SHIP[m[4]]}로 납품하겠습니다. 주문 확인서를 첨부합니다.\n감사합니다."
                reply(m, received, body, f"주문확인서_{doc_no('PO', o[0])}.pdf", read=received < UNREAD_FROM)
            due = min((l[10] for l in lines), default="")
            if "2026-11-30" <= due <= "2026-12-08":  # 납품일 아침: 출고 안내와 거래명세서
                body = (f"발주서 {doc_no('PO', o[0])} 건 오늘 출고하여 {SHIP[m[4]]}에 오후 중 도착 예정입니다.\n"
                        "거래명세서를 첨부하니 입고 검수 후 이상이 있으면 알려 주십시오.")
                reply(m, at(due, "08:" + f"{irng.choice([10, 20, 40])}"), body, f"거래명세서_{doc_no('PO', o[0])}.pdf", read=due < UNREAD_FROM)
    out.sort(key=lambda r: (r[8], r[1]))
    return [("C01", i, *r) for i, r in enumerate(out, 1)]


def mail_sql():
    att = [("C01", d[1], d[2], 1, "accepted", d[6]) for d in B.deliv]
    return "\n".join(["-- 가상 데이터. vdf/make_seed.py 로 만든 것이다. 직접 고치지 말고 생성기를 고쳐 다시 만든다: 발송된 견적요청·발주서 메일과 공급사 회신.",
                      insert("mail_document", ["company_id", "id", "res_id", "author", "plant_code", "template", "subject", "body", "attachment_id", "recipient", "revision", "state"], B.mail),
                      insert("mail_delivery", ["company_id", "message_id", "recipient", "approval_key", "revision", "status"], [d[:6] for d in B.deliv]),
                      insert("mail_attempt", ["company_id", "message_id", "recipient", "attempt", "outcome", "happened_at"], att),
                      "-- 첫 발송 성공 때 내는 MailDispatched(발행 끝남). 구매 서비스 processed_event 와 짝이다.",
                      insert("outbox_event", ["id", "topic", "key", "body", "created_at", "published_at"], sorted(B.mail_outbox, key=lambda e: e[4])),
                      "-- 받은 메일: 공급사 회신. 첨부는 파일 이름만 있다.",
                      insert("mail_inbound", ["company_id", "id", "plant_code", "reply_to", "res_id", "sender", "sender_name", "subject", "body", "attachment_name", "received_at", "read_at"], inbound())])


if __name__ == "__main__":
    for name, text in (("master", master_sql()), ("purchase", purchase_sql()), ("mail", mail_sql())):
        (HERE / name / "seed.sql").write_text(text, encoding="utf-8", newline="\n")  # Windows 에서도 UTF-8·LF
    print(f"PR {len(B.pr)}, RFQ {len(B.rfq)}, 발송 건 {len(B.po)} (발주 {sum(o[10] == 'purchase' for o in B.po)}), 견적 {len(B.off)}, 메일 {len(B.mail)}")
