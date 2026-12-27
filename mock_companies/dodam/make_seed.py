"""도담푸드 시연 이력 생성기: master·purchase·receiving seed.sql 의 표시선(MARK) 아래를 새로 쓴다.
실행(mock_companies 에서): python -B -m dodam.make_seed   → 같은 결과가 나온다(난수 씨앗 고정). 고친 뒤에는 테스트를 돌린다.
표시선 위는 손으로 쓴 고정값(QP20261201001, PO20261110001·PO20261117001, V100·V470 등 테스트가 쓰는 행)이라 그대로 둔다.
표시선 아래: 식품 공장 위생·포장·부자재 품목 추가, 2026-06~12 청구품의 → 견적요청 → 공급사 응답 → 단가확정 → 발주 → 입고(입고의뢰·검사)·재고 반영.
반려·취소·진행 중 건이 섞여 있다.
"""
import random
import re
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from dodam.purchase import policy

HERE = Path(__file__).parent
MARK = "-- ===== 아래는 dodam/make_seed.py 생성분이다. 직접 고치지 말고 생성기를 고쳐 다시 만든다 ====="
UNTIL = date(2026, 12, 18)  # 이 날까지 납기가 온 발주만 입고했다
rng = random.Random(20261221)
D = date.fromisoformat
q = lambda s: "'" + str(s).replace("'", "''") + "'"


def insert(table, cols, rows_):
    if not rows_:
        return ""
    body = ",\n".join(" (" + ",".join("NULL" if v is None else str(v) if isinstance(v, int) else q(v) for v in r) + ")" for r in rows_)
    return f"INSERT INTO {table}({','.join(cols)}) VALUES\n{body};\n"


# 추가 품목: (코드, 품목명, 규격, 단위, 포장 단위, 입수, 보통 청구 수량, [(거래처, 단가, 리드타임 일)]) 첫째가 주 거래처
NEW = [
    ("PK-POUCH-1K", "스탠딩 지퍼 파우치", "PET/AL/PE, 1kg용, 4도 인쇄", "EA", "BX", 500, 5000, [("V300", 185, 14), ("V310", 192, 18)]),
    ("PK-TRAY-PP", "PP 실링 용기", "PP, 180x130x40mm, 1구", "EA", "BX", 1000, 10000, [("V310", 96, 10), ("V300", 99, 12)]),
    ("PK-LID-FILM", "실링 리드 필름", "PET/CPP, 폭 190mm x 500m", "RL", None, None, 10, [("V300", 98000, 10), ("V310", 101500, 12)]),
    ("PK-SHRINK", "수축 필름", "POF 15㎛, 폭 450mm x 1,500m", "RL", None, None, 8, [("V310", 72000, 7), ("V300", 74500, 9)]),
    ("PK-TAPE-OPP", "OPP 박스 테이프", "48mm x 100m, 투명", "RL", "BX", 50, 100, [("V430", 1350, 3), ("V310", 1420, 5)]),
    ("BOX-B5", "골판지 박스 B형", "B골, 350x250x200mm, 1도 인쇄", "EA", None, None, 3000, [("V310", 620, 7), ("V300", 645, 9)]),
    ("LBL-THERM", "감열 라벨", "60x40mm, 1,000매, 지관 40mm", "RL", "BX", 20, 40, [("V320", 4800, 4), ("V430", 5050, 6)]),
    ("RBN-WAX", "열전사 리본", "왁스, 110mm x 300m", "RL", "BX", 10, 20, [("V320", 9800, 5)]),
    ("SAN-CL200", "차아염소산나트륨", "12%, 20kg, 식품첨가물용", "EA", None, None, 10, [("V350", 28500, 4), ("V360", 29800, 5)]),
    ("SAN-QUAT", "4급 암모늄 소독제", "식품 접촉면용, 4L", "EA", "BX", 4, 16, [("V350", 32000, 5), ("V340", 33500, 6)]),
    ("DET-ACID", "CIP 산세척제", "질산계, 20kg", "EA", None, None, 8, [("V360", 81000, 6), ("V350", 83500, 8)]),
    ("GLV-NIT-L", "니트릴 장갑", "L, 100매, 파우더프리, 청색", "BX", None, None, 40, [("V330", 10925, 3), ("V340", 11300, 4)]),
    ("APR-PE", "일회용 위생 앞치마", "PE, 흰색, 100매", "BX", None, None, 20, [("V340", 7800, 3), ("V330", 8100, 4)]),
    ("MSK-3PLY", "위생 마스크", "3겹, 50매", "BX", None, None, 40, [("V340", 4200, 3), ("V330", 4350, 4)]),
    ("BOOT-WH", "위생 장화", "PVC, 흰색, 270mm, 미끄럼 방지", "EA", None, None, 10, [("V330", 18500, 5)]),
    ("BRUSH-HC", "HACCP 색상 브러시", "PP모, 청색, 손잡이 일체형", "EA", None, None, 20, [("V340", 6400, 5), ("V330", 6700, 6)]),
    ("FLT-CART-1", "카트리지 필터", "1㎛, 10인치, PP 멜트블로운", "EA", "BX", 25, 50, [("V370", 5200, 5), ("V390", 5450, 7)]),
    ("GSK-TR-50", "트라이클램프 가스켓", "50A, EPDM", "EA", "BX", 100, 100, [("V390", 2100, 4), ("V400", 2200, 6)]),
    ("PMP-IMP", "위생 펌프 임펠러", "SUS316L, 2HP 원심 펌프용", "EA", None, None, 1, [("V400", 385000, 21), ("V200", 398000, 25)]),
    ("CHN-CONV", "컨베이어 체인", "SUS304, 피치 38.1mm, 3m", "EA", None, None, 2, [("V460", 248000, 14), ("V200", 256000, 18)]),
    ("TP-METAL", "금속검출기 테스트피스", "Fe 1.5mm·SUS 2.5mm, 세트", "SET", None, None, 2, [("V410", 68000, 7)]),
    ("PH-BUF", "pH 표준 완충액", "pH 4·7·10, 500mL, 세트", "SET", None, None, 4, [("V410", 42000, 5), ("V350", 43800, 7)]),
]
# 표시선 위에 이미 있는 품목: 보통 청구 수량과 견적 받는 거래처(단가·리드타임). 단가표에 없는 거래처는 견적으로만 거래한다.
OFFER = {
    "SV-50": (6, [("V100", 95000, 10), ("V200", 99000, 14)]), "FG-50": (50, [("V100", 1400, 5), ("V390", 1480, 7)]),
    "CL-50": (20, [("V390", 4200, 5), ("V100", 4400, 7)]), "PK-FILM-500": (10, [("V300", 81700, 7), ("V310", 84000, 10)]),
    "BOX-A4": (2000, [("V310", 855, 5), ("V300", 880, 7)]), "LBL-100": (20, [("V320", 13300, 4), ("V430", 13900, 6)]),
    "GLV-NIT-M": (40, [("V330", 10925, 3), ("V340", 11300, 4)]), "CAP-HAIR": (30, [("V340", 5700, 3), ("V330", 5900, 4)]),
    "SAN-ALC70": (10, [("V350", 49400, 5), ("V360", 51000, 6)]), "DET-CIP": (12, [("V360", 70300, 6), ("V350", 72500, 8)]),
    "FLT-BAG-5": (40, [("V370", 9025, 7), ("V390", 9400, 9)]), "HOSE-FD-25": (4, [("V380", 128250, 10), ("V390", 133000, 12)]),
    "GSK-TR-25": (100, [("V390", 1710, 4), ("V400", 1790, 6)]), "PMP-SEAL": (2, [("V400", 156750, 14), ("V200", 162000, 18)]),
    "THM-DGT": (4, [("V410", 36100, 5), ("V450", 37500, 7)]), "BRG-6204": (20, [("V420", 6460, 3), ("V200", 6800, 5)]),
    "OIL-H1": (12, [("V440", 21850, 5), ("V420", 22800, 7)]), "SCALE-30": (2, [("V450", 199500, 10), ("V410", 205000, 14)]),
    "TRAY-SUS": (20, [("V460", 44650, 12), ("V200", 46800, 15)]),
    **{n[0]: (n[6], n[7]) for n in NEW},
}
# 청구 사유: (제목, 구매 목적, 문서유형, 후보 품목)
SCEN = [
    ("포장실 월간 포장재", "포장실 월간 소요량 보충", "ZCON", ["PK-FILM-500", "BOX-A4", "PK-TAPE-OPP"]),
    ("작업장 출입 위생용품", "작업장 출입 위생용품 월간 보충", "ZCON", ["GLV-NIT-M", "CAP-HAIR", "MSK-3PLY"]),
    ("CIP 세척제 정기 구매", "CIP 세정 주기 소요량", "ZCON", ["DET-CIP", "DET-ACID"]),
    ("소독제 보충", "작업장·설비 표면 소독 소요량", "ZCON", ["SAN-ALC70", "SAN-CL200", "SAN-QUAT"]),
    ("충전기 가스켓 교체", "충전 라인 정기 PM, 가스켓 경화", "ZMNT", ["GSK-TR-25", "GSK-TR-50", "FG-50"]),
    ("표시 라벨·리본 보충", "제품 표시 라벨 인쇄 소모품", "ZCON", ["LBL-THERM", "RBN-WAX", "LBL-100"]),
    ("원료 이송 펌프 정비", "원료 이송 펌프 누액, 씰·임펠러 교체", "ZMNT", ["PMP-SEAL", "PMP-IMP"]),
    ("시럽 라인 필터 교체", "정제수·시럽 라인 필터 차압 상승", "ZMNT", ["FLT-BAG-5", "FLT-CART-1"]),
    ("포장 컨베이어 정비", "포장 컨베이어 체인 늘어짐, 베어링 소음", "ZMNT", ["CHN-CONV", "BRG-6204", "OIL-H1"]),
    ("HACCP 검증 소모품", "CCP 모니터링 기기 정기 검증", "ZCON", ["TP-METAL", "PH-BUF", "THM-DGT"]),
    ("트레이 실링 포장재", "트레이 실링 라인 소요량", "ZCON", ["PK-TRAY-PP", "PK-LID-FILM"]),
    ("분말 제품 파우치", "분말 제품 파우치·외박스 소요량", "ZCON", ["PK-POUCH-1K", "BOX-B5"]),
    ("번들 수축 포장재", "번들 수축 포장 소요량", "ZCON", ["PK-SHRINK", "PK-TAPE-OPP"]),
    ("신규 작업자 위생복", "신규 작업자 입사, 위생 장화·앞치마", "ZCON", ["BOOT-WH", "APR-PE", "GLV-NIT-L"]),
    ("CIP 라인 위생 밸브", "CIP 라인 밸브 누액", "ZMNT", ["SV-50", "CL-50", "FG-50"]),
    ("원료 투입 호스 교체", "원료 투입 호스 노후·균열", "ZMNT", ["HOSE-FD-25", "GSK-TR-25"]),
    ("구역별 청소 도구", "HACCP 구역별 색상 도구 교체 주기", "ZCON", ["BRUSH-HC", "TRAY-SUS"]),
    ("배합실 저울 예비품", "배합실 저울 고장 대비 예비 1대", "ZCAP", ["SCALE-30"]),
]
SITE = {"IC": dict(req="E1001", dept="생산팀", appr="E2002", buyer="E2001", contact="구매팀 윤구매", org="구매팀", rcv="E3001", qc="E3002", ship="인천 1공장 자재창고"),
        "AS": dict(req="E9002", dept="안성 생산팀", appr="E9003", buyer="E9001", contact="안성 구매팀 안구매", org="안성 구매팀", rcv="E9004", qc=None, ship="안성 2공장 자재창고")}
# 61건 중 끝까지 가지 않은 건. 나머지는 단가확정·발주까지 가고, 납기가 지난 발주는 입고·재고 반영까지 끝났다.
STATE = {7: "rejected", 19: "cancelled", 26: "rejected", 33: "rejected", 41: "cancelled", 48: "rejected",
         54: "draft", 55: "submitted", 56: "submitted", 57: "approved", 58: "approved", 59: "rfq", 60: "rfq"}
REJECT = ["현 재고로 충분, 수량 재검토 바랍니다.", "전년 동기 대비 과다 수량, 사용 계획 첨부 후 재상신", "사양 확인 후 재상신 바랍니다.", "다른 품의와 통합해 올려 주세요."]

files = {k: HERE / k / "seed.sql" for k in ("master", "purchase", "receiving")}
head = {k: p.read_text(encoding="utf-8").split(MARK)[0].rstrip() + "\n" for k, p in files.items()}
master = sqlite3.connect(":memory:")
master.executescript((HERE / "master" / "schema.sql").read_text(encoding="utf-8") + (HERE / "master" / "bootstrap.sql").read_text(encoding="utf-8") + head["master"])
ITEM = {r[0]: r[1:] for r in master.execute("SELECT item_code, name, spec, uom_code FROM item")} | {n[0]: n[1:4] for n in NEW}

seq = defaultdict(int)  # (사업장, 접두어, 날짜) → 마지막 번호. 손으로 쓴 번호와 겹치지 않게 그 뒤부터 매긴다
for prefix, day, n in re.findall(r"'(QP|PO|GR|RA|PF)(\d{8})(\d{3})'", head["purchase"] + head["receiving"]):
    for s in SITE:
        seq[s, prefix, day] = max(seq[s, prefix, day], int(n))


def number(site, prefix, day, sep=""):
    key = (site, prefix, day.isoformat().replace("-", ""))
    seq[key] += 1
    return f"{prefix}{sep}{key[2]}{sep}{seq[key]:03d}"


def at(day, hm):
    return f"{day.isoformat()} {hm}:00"


R, RL, EV, RFQ, RFQL, RV, RS, RSL, SEL, PO, POL, OLR, RA, GR, INS, STK = ([] for _ in range(16))
for i in range(61):
    on = D("2026-06-01") + timedelta(days=round(i * 3.25))
    site = "AS" if i % 3 == 2 else "IC"
    s, state = SITE[site], STATE.get(i, "done")
    title, reason, dtype, codes = SCEN[i % len(SCEN)]
    picked = codes[:rng.randint(1, len(codes))]
    qty = {n: OFFER[c][0] * rng.choice([1, 1, 2, 3]) * 1000 for n, c in enumerate(picked, 1)}
    need = on + timedelta(days=max(14, 9 + max(lead for c in picked for _, _, lead in OFFER[c][1])))
    no = number(site, "QP", on)
    approved = state not in ("draft", "submitted", "rejected")
    closed = (at(on + timedelta(days=12), "16:00"), s["appr"], "생산 계획 변경으로 구매 취소") if state == "cancelled" else (None, None, None)
    R.append(("D01", site, no, s["req"], on.isoformat(), need.isoformat(), reason, {"draft": "draft", "submitted": "submitted", "rejected": "rejected"}.get(state, "approved"),
              s["appr"] if approved else None, at(on + timedelta(days=1), f"10:{rng.randint(10, 50)}") if approved else None, *closed,
              title, dtype, s["dept"], s["org"]))
    RL += [("D01", site, no, n, c, qty[n]) for n, c in enumerate(picked, 1)]
    EV.append(("D01", site, no, 1, "create", s["req"], at(on, "09:00"), ""))
    if state != "draft":
        EV.append(("D01", site, no, 2, "submit", s["req"], at(on, "09:10"), ""))
    if state == "rejected":
        EV.append(("D01", site, no, 3, "reject", s["appr"], at(on + timedelta(days=1), "11:00"), REJECT[i % len(REJECT)]))
    if approved:
        EV.append(("D01", site, no, 3, "approve", s["appr"], R[-1][9], ""))
    if closed[0]:
        EV.append(("D01", site, no, 4, "close", s["appr"], closed[0], closed[2]))
    if state not in ("rfq", "done", "cancelled"):
        continue

    rday = on + timedelta(days=2)
    due = rday + timedelta(days=3)
    rfq = number(site, "RFQ", rday, "-")
    RFQ.append(("D01", site, rfq, "STANDARD", title + " 견적 요청", 0, rday.isoformat(), s["buyer"], s["contact"], at(due, "18:00")[:16],
                "KRW", "납품 후 익월 말 현금", 30, s["ship"] + " 도착도", 1, "", 1))
    RFQL += [("D01", site, rfq, n * 10, no, n, c, *ITEM[c][:2], qty[n], ITEM[c][2], need.isoformat(), s["ship"], 1) for n, c in enumerate(picked, 1)]
    vendors = list(dict.fromkeys(v for c in picked for v, _, _ in OFFER[c][1]))[:3]
    RV += [("D01", site, rfq, v, at(rday, "14:00"), s["buyer"]) for v in vendors]
    quotes = defaultdict(list)  # 품의 행 → [(단가, 납기, 응답 번호, 거래처)]
    for k, v in enumerate(vendors):
        if state == "rfq" and k == len(vendors) - 1 and k:
            continue  # 마지막 거래처는 아직 회신 없음
        got = on + timedelta(days=3 + k % 2)
        rid = len(RS) + 1
        RS.append((rid, "D01", site, rfq, v, 1, f"Q{v[1:]}-{got:%y%m%d}{k + 1}", (got + timedelta(days=30)).isoformat(), "KRW",
                   rng.choice(["월말 마감 익월 말 현금", "납품 후 30일 현금", "세금계산서 발행 후 45일"]), rng.choice([0, 0, 0, 30000]), s["buyer"], at(got, f"{10 + k}:{rng.choice([5, 20, 40]):02d}")))
        for n, c in enumerate(picked, 1):
            for vv, base, lead in OFFER[c][1]:
                if vv == v:
                    unit = int(round(base * rng.uniform(0.95, 1.05), -2 if base >= 10000 else -1 if base >= 1000 else 0))
                    RSL.append((rid, n * 10, qty[n], unit, (got + timedelta(days=lead)).isoformat(), lead))
                    quotes[n].append((unit, got + timedelta(days=lead), rid, v))
    if state == "rfq":
        continue

    sday = due + timedelta(days=1)
    won = defaultdict(list)
    for n, offers in quotes.items():
        won[min(offers)[3]].append((n, *min(offers), len(offers)))
    for v, lines in won.items():
        sel, order = number(site, "PF", sday), number(site, "PO", sday)
        PO.append(("D01", site, order, v, 1, sday.isoformat(), s["buyer"], "cancelled" if state == "cancelled" else "issued"))
        for j, (n, unit, deliv, rid, _, bids) in enumerate(lines, 1):
            SEL.append((len(SEL) + 1, "D01", site, sel, no, n, v, rid, n * 10, "최저가, 희망 납기 충족" if bids > 1 else "단독 견적, 직전 단가와 비교 확인",
                        s["buyer"], at(sday, f"10:{10 + j:02d}")))
            POL.append(("D01", site, order, j, no, n, qty[n], "quote", "KRW", unit, rid, n * 10, len(SEL)))
            if state == "cancelled" or deliv > UNTIL:
                continue
            whole = qty[n] // 1000
            parts = [(deliv, (whole // 2) * 1000), (deliv + timedelta(days=4), qty[n] - (whole // 2) * 1000)] if whole >= 4 and rng.random() < 0.15 else [(deliv, qty[n])]
            for gday, got in parts:
                if gday > UNTIL:
                    continue  # 나머지는 아직 납품 전(잔량)
                advice = number(site, "RA", gday - timedelta(days=1)) if site == "AS" else None  # 안성은 입고의뢰 필수
                if advice:
                    RA.append(("D01", site, order, j, advice, got, (gday - timedelta(days=1)).isoformat(), s["rcv"]))
                gr, posted = number(site, "GR", gday), at(gday + timedelta(days=1), "09:00")
                ok = got - (1000 if s["qc"] and got >= 2000 and rng.random() < 0.08 else 0)
                GR.append(("D01", site, order, j, gr, advice, got, at(gday, f"10:{rng.randint(0, 59):02d}"), s["rcv"], 1, posted))
                if s["qc"]:  # 인천은 검사 필수
                    INS.append(("D01", site, order, j, gr, ok, got - ok, "" if ok == got else rng.choice(["포장 파손", "인쇄 불량", "이물 혼입 의심"]), s["qc"], at(gday, "15:00")))
                STK.append(("D01", site, order, j, gr, picked[n - 1], ok, posted, s["rcv"]))
                OLR.append(("D01", site, order, j, gr, ok, posted))


def write(name, *parts):
    files[name].write_text(head[name] + "\n" + MARK + "\n" + "\n".join(p for p in parts if p), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write("master",
          insert("item", ["company_code", "item_code", "name", "spec", "uom_code", "pack_uom_code", "pack_qty_milli"],
                 [("D01", c, n, sp, u, pu, pq * 1000 if pq else None) for c, n, sp, u, pu, pq, *_ in NEW]),
          "-- 공통 단가는 주 거래처 단가의 5% 위. 리드타임은 견적 응답(rfq_response_line.lead_days)에 있다.",
          insert("item_price_version", ["company_code", "price_id", "item_code", "vendor_code", "currency", "unit_price_minor", "valid_from"],
                 [row for c, *_, offers in NEW for row in [("D01", f"P-{c}-STD", c, None, "KRW", round(offers[0][1] * 1.05), "2026-01-01")]
                  + [("D01", f"P-{c}-{v}", c, v, "KRW", p, "2026-01-01") for v, p, _ in offers]]))
    write("purchase",
          insert("approval_request", ["company_code", "site_code", "request_no", "requested_by", "requested_on", "need_by", "reason", "approval_state", "approved_by",
                                      "approved_at", "closed_at", "closed_by", "closure_reason", "title", "doc_type", "dept", "purchasing_org"], R),
          insert("approval_request_line", ["company_code", "site_code", "request_no", "line_no", "item_code", "requested_qty_milli"], RL),
          insert("approval_request_event", ["company_code", "site_code", "request_no", "seq", "action", "emp", "happened_at", "comment"], EV),
          "-- 작성 정책 버전 1(앱이 기동할 때 넣는 것과 같다). 아래 견적요청서가 가리킨다.",
          insert("rfq_policy", ["company_code", "version", "created_by", "created_at", "note"], [("D01", 1, "SYSTEM", "2026-01-02 09:00:00", "정책 문서 기본값")]),
          insert("rfq_policy_level", ["company_code", "version", "side", "field_key", "levels"],
                 [("D01", 1, side, f[0], f[4]) for side, fields in (("require", policy.REQUIRE), ("respond", policy.RESPOND)) for f in fields]),
          insert("rfq", ["company_code", "site_code", "rfq_no", "rfq_type", "title", "urgent", "requested_on", "buyer_emp", "contact", "due_at", "currency",
                         "payment_terms", "valid_days", "delivery_terms", "partial_ok", "remark", "policy_version"], RFQ),
          insert("rfq_line", ["company_code", "site_code", "rfq_no", "line_no", "source_request", "source_line", "item_code", "item_name", "spec", "qty_milli",
                              "uom_code", "need_by", "ship_to", "substitute_ok"], RFQL),
          insert("rfq_vendor", ["company_code", "site_code", "rfq_no", "vendor_code", "sent_at", "sent_by"], RV),
          insert("rfq_response", ["response_id", "company_code", "site_code", "rfq_no", "vendor_code", "revision", "quote_no", "valid_till", "currency",
                                  "payment_terms", "shipping_minor", "received_by", "received_at"], RS),
          insert("rfq_response_line", ["response_id", "line_no", "offered_qty_milli", "unit_price_minor", "delivery_on", "lead_days"], RSL),
          insert("supplier_selection", ["selection_id", "company_code", "site_code", "selection_no", "request_no", "request_line", "vendor_code", "response_id",
                                        "response_line", "reason", "selected_by", "selected_at"], SEL),
          insert("purchase_order", ["company_code", "site_code", "order_no", "vendor_code", "policy_version", "ordered_on", "ordered_by", "order_state"], PO),
          insert("purchase_order_line", ["company_code", "site_code", "order_no", "line_no", "source_request", "source_request_line", "ordered_qty_milli", "price_basis",
                                         "currency", "unit_price_minor", "quote_response", "quote_line", "selection_id"], POL),
          insert("order_line_receipt", ["company_code", "site_code", "order_no", "order_line", "receipt_no", "qty_milli", "posted_at"], OLR),
          "-- 입고 서비스가 보낸 재고 반영 이벤트(StockPosted)를 처리한 기록. 입고 서비스 outbox_event 와 id 가 같다.",
          "INSERT INTO processed_event(id, processed_at) SELECT 'seed-' || site_code || '-' || receipt_no || '-' || order_line, posted_at FROM order_line_receipt;\n")
    write("receiving",
          insert("receipt_advice", ["company_code", "site_code", "order_no", "order_line", "advice_no", "advised_qty_milli", "advised_on", "advised_by"], RA),
          insert("receipt", ["company_code", "site_code", "order_no", "order_line", "receipt_no", "advice_no", "received_qty_milli", "recorded_at", "recorded_by",
                             "policy_version", "posted_at"], GR),
          insert("receipt_inspection", ["company_code", "site_code", "order_no", "order_line", "receipt_no", "accepted_qty_milli", "rejected_qty_milli", "reject_reason",
                                        "inspected_by", "inspected_at"], INS),
          insert("stock_in_event", ["company_code", "site_code", "order_no", "order_line", "receipt_no", "item_code", "qty_milli", "posted_at", "posted_by"], STK),
          "-- 재고 반영 때 앱이 내는 StockPosted(발행 끝남). 손으로 쓴 위쪽 반영분까지 모두.",
          "INSERT INTO outbox_event(id, topic, key, body, created_at, published_at)\n"
          "SELECT 'seed-' || site_code || '-' || receipt_no || '-' || order_line, 'dodam.receiving.events', site_code || '/' || order_no,\n"
          "       json_object('id', 'seed-' || site_code || '-' || receipt_no || '-' || order_line, 'type', 'StockPosted', 'key', site_code || '/' || order_no,\n"
          "                   'occurred_at', posted_at, 'data', json_object('site', site_code, 'order_no', order_no, 'order_line', order_line, 'receipt_no', receipt_no,\n"
          "                   'item_code', item_code, 'qty_milli', qty_milli, 'posted_at', posted_at)), posted_at, posted_at\n"
          "FROM stock_in_event ORDER BY posted_at, order_no, order_line;\n")
    done = {r[2] for r in R if r[7] == "approved" and not r[10]} & {l[4] for l in POL}
    print(f"품의 {len(R)}(발주까지 {len(done)}), 견적요청 {len(RFQ)}, 응답 {len(RS)}, 단가확정 {len(SEL)}, 발주 {len(PO)}, 입고 {len(GR)}")
