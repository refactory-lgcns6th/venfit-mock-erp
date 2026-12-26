"""B 기능 명세 초안의 정형 검사. 결과를 표준 출력에 쓰고, 오류가 있으면 종료 코드 1."""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from 추출 import CONTACT, MAIN, REF  # noqa: E402

RUN = Path(__file__).resolve().parents[1]
ROOT = RUN.parents[2]
IN = RUN / "입력"
FIELDS = ["목적", "시작 주체·사건", "선행 조건과 입력", "처리와 검증", "출력·상태", "권한·승인",
          "실패·재개", "관련 인터페이스", "확인 사례"]
FIXED = {"TC-SUP01-01": ["보류", "잔량"], "TC-SUP01-02": ["RFQ", "C"], "TC-RFQ04-01": ["첨부 차단", "B사"]}
TC = re.compile(r"TC-[A-Z]+\d{2}-\d{2}")
ID = re.compile(r"(?<![A-Za-z0-9-])(?:[A-Z]{2,4}(?:-[A-Z0-9]+)+|검토-\d+)(?![A-Za-z0-9])")

errors, notes = [], []


def err(msg):
    errors.append(msg)


def load_csv(name):
    rows = list(csv.reader((IN / name).open(encoding="utf-8-sig", newline="")))
    return {n: r for n, r in enumerate(rows, 1)}


def main():
    doc = (RUN / "B_기능명세_초안.md").read_text(encoding="utf-8")
    po = load_csv("PO_요구사항명세서_20261214.csv")
    mp = load_csv("기능명세_이관_20261214.csv")
    po_row = {r[1].strip(): n for n, r in po.items() if n > 2 and len(r) > 1 and r[1].strip()}

    # 1. 기능 섹션과 필드
    parts = re.split(r"(?m)^### ", doc)
    sections = {}
    for p in parts[1:]:
        head = p.split("\n", 1)[0]
        m = re.match(r"([A-Z]{3}-\d{2}) · ", head)
        if m:
            sections[m.group(1)] = p.split("\n## ", 1)[0]
    funcs = sorted({f.strip() for v in MAIN.values() for f in v[0].split(",")})
    for f in funcs:
        if f not in sections:
            err(f"섹션 없음: {f}")
            continue
        for fld in FIELDS:
            if not re.search(rf"(?m)^\*\*{re.escape(fld)}\*\*", sections[f]):
                err(f"필드 없음: {f} · {fld}")
    print(f"[1] 기능 섹션 {len(sections)}/{len(funcs)} · 필드 {len(FIELDS)}개씩 확인")

    # 2~4. 추적표
    trace = list(csv.DictReader((RUN / "추적.tsv").open(encoding="utf-8", newline=""), delimiter="\t"))
    pairs = {(r["PO ID"], r["구분"], r["본인 기능"]) for r in trace}
    tc_pairs = {(r["PO ID"], r["본인 기능"]) for r in trace if r["구분"] == "주담당" and TC.search(r["검수 사례 ID"])}
    main_pairs = [(p, f.strip()) for p, v in MAIN.items() for f in v[0].split(",")]
    for p, f in main_pairs:
        if (p, "주담당", f) not in pairs:
            err(f"주담당 배정 추적 없음: {p} → {f}")
        elif (p, f) not in tc_pairs:
            err(f"주담당 배정에 검수 사례 없음: {p} → {f}")
    for p, (_, f) in REF.items():
        if (p, "참조", f) not in pairs:
            err(f"참조 추적 없음: {p} → {f}")
    contact_rows = 0
    for r in trace:
        p, kind = r["PO ID"], r["구분"]
        if kind == "주담당" and p not in MAIN:
            err(f"주담당 아닌 PO가 주담당으로 표시됨: {p}")
        if kind == "참조" and p in CONTACT:
            contact_rows += 1
        elif kind == "참조" and p not in REF and p not in MAIN:
            err(f"배정에 없는 참조 PO: {p}")
        if kind not in ("주담당", "참조"):
            err(f"구분 값 오류: {p} {kind}")
        if not r["수용 조건 요소"].strip() or not r["반영 위치"].strip():
            err(f"추적 빈 칸: {p} · {r['본인 기능']}")
    dup = [k for k, c in Counter((r["PO ID"], r["본인 기능"], r["수용 조건 요소"].strip()) for r in trace).items() if c > 1]
    for k in dup:
        err(f"추적 중복: {k[0]} · {k[1]} · {k[2][:40]}")
    notes.append(f"지시서 접점 표의 근거 행을 참조로 적은 추적 {contact_rows}줄 (오류 아님)")
    print(f"[2] 주담당 배정 {len(main_pairs)}쌍(PO {len(MAIN)}) · 참조 {len(REF)}행 · 추적 {len(trace)}줄 · 중복 {len(dup)}")

    # 5. PO 셀 인용
    bad_cells, other_row = 0, 0
    for r in trace:
        cell = r["PO 셀"]
        for src, refs in re.findall(r"(PO|이관)\s+([A-I]\d+(?:[·,]\s*[A-I]?\d+)*)", cell):
            table = po if src == "PO" else mp
            letter = None
            for ref in re.split(r"[·,]\s*", refs):
                m = re.match(r"([A-I])?(\d+)", ref)
                letter = m.group(1) or letter
                n = int(m.group(2))
                row = table.get(n)
                if not row or len(row) <= "ABCDEFGHI".index(letter) or not row["ABCDEFGHI".index(letter)].strip():
                    bad_cells += 1
                    err(f"빈 셀이나 없는 셀 인용: {r['PO ID']} · {src} {letter}{n}")
                elif src == "PO" and row[1].strip() != r["PO ID"]:
                    other_row += 1
        if not re.search(r"(PO|이관)\s+[A-I]\d+", cell):
            err(f"PO 셀 형식 오류: {r['PO ID']} · {cell}")
    notes.append(f"다른 PO 행의 셀을 근거로 함께 인용한 추적 {other_row}건 (오류 아님)")
    print(f"[3] 셀 인용 확인 · 없는 셀 {bad_cells}")

    # 6. 검수 사례 ID
    defined = Counter()
    tc_owner = {}
    for f, body in sections.items():
        block = body.split("**확인 사례**", 1)[1].split("\n**", 1)[0] if "**확인 사례**" in body else ""
        for ln in block.split("\n"):
            m = re.match(r"\|\s*(TC-[A-Z]+\d{2}-\d{2})\s*\|", ln)
            if m:
                defined[m.group(1)] += 1
                tc_owner[m.group(1)] = (f, ln)
    for t, c in defined.items():
        if c > 1:
            err(f"사례 ID 중복 정의: {t}")
        f = tc_owner[t][0]
        if t[3:].split("-")[0] != f.replace("-", ""):
            err(f"사례 ID가 기능과 다름: {t} in {f}")
    used = {t for r in trace for t in TC.findall(r["검수 사례 ID"])}
    used |= {t for t in TC.findall(doc)}
    expanded = set()
    for r in trace:
        for a, b in re.findall(r"(TC-[A-Z]+\d{2}-)(\d{2}(?:[·~]\d{2})*)", r["검수 사례 ID"]):
            nums = re.split(r"[·]", b)
            for n in nums:
                if "~" in n:
                    s, e = n.split("~")
                    expanded |= {f"{a}{i:02d}" for i in range(int(s), int(e) + 1)}
                else:
                    expanded.add(a + n)
    for t in sorted(expanded):
        if t not in defined:
            err(f"추적이 가리키는 사례가 없음: {t}")
    unused = sorted(set(defined) - expanded)
    if unused:
        notes.append(f"추적에 연결되지 않은 사례 {len(unused)}건: {', '.join(unused)}")
    print(f"[4] 사례 정의 {len(defined)} · 추적이 가리키는 사례 {len(expanded)}")

    # 7. 필수 사례
    for t, words in FIXED.items():
        if t not in tc_owner:
            err(f"필수 사례 없음: {t}")
            continue
        line = tc_owner[t][1]
        for w in words:
            if w not in line:
                err(f"필수 사례 내용 확인 필요: {t} · '{w}' 없음")
    print(f"[5] 필수 사례 {sum(1 for t in FIXED if t in tc_owner)}/3")

    # 8. 새 ID
    corpus = ""
    for p in [IN / "PO_요구사항명세서_20261214.csv", IN / "기능명세_이관_20261214.csv", IN / "v04_기능_발췌.md",
              IN / "B_지시서.md", RUN / "골격.md", ROOT / "state" / "POLICY_FOLLOWUP_20261211.md",
              ROOT / "runs/관리/POLICY-20261211-QA-02/QA_기대값.tsv",
              ROOT / "runs/11-E/RUN-11E-INT-F-04/ERP_QA_기대값.tsv",
              ROOT / "runs/기능명세/FS-PRE-20261211-01/견적_승인과_결과확인.md",
              ROOT / "runs/11-E/RUN-11E-INT-E-01/관련원문셀_대조.tsv",
              ROOT / "runs/11-B/RUN-11B-OPS-E-01/기능_QA_대조.tsv"]:
        corpus += p.read_text(encoding="utf-8-sig") + "\n"
    known = set(ID.findall(corpus))
    unknown = Counter()
    for tok in ID.findall(doc):
        base = re.sub(r"-E\d+$", "", tok)
        if tok.startswith("TC-") or base in known or tok in known:
            continue
        if re.fullmatch(r"[A-Z]{3}-\d{2}-E\d+", tok):
            continue
        unknown[tok] += 1
    for tok, c in unknown.items():
        err(f"기준 자료에 없는 ID: {tok} ({c}회)")
    print(f"[6] ID 확인 · 기준 자료에 없는 ID {len(unknown)}")

    # 9. 소관 후보
    own = doc.split("## 5. 소관 후보 행의 반영 위치", 1)[1].split("\n## ", 1)[0]
    want = [p for p, v in MAIN.items() if v[2] == "소관 후보"]
    for p in want:
        if not re.search(rf"(?m)^\| {re.escape(p)} \|", own):
            err(f"소관 후보 반영 위치 없음: {p}")
    if re.search(r"제안-B-\d", doc):
        notes.append("제안-B 표기가 있다")
    print(f"[7] 소관 후보 {len(want)}행 확인")

    # 10. 이관 반영 열
    undecided = doc.split("## 6. 미정 분기 모음", 1)[1].split("\n## ", 1)[0]
    pending = {}
    for ln in undecided.split("\n"):
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) >= 3 and re.fullmatch(r"[A-Z]{3}-\d{2}", c[0]):
            pending.setdefault(c[1], set()).add(c[0])
    cell_rule = {"재사용": ("이관", "E"), "정정": ("이관", "F"), "결정 대기": (("이관", "PO"), "G"),
                 "설계 재량": ("PO", "DE")}
    kinds = Counter()
    cited = {"F": set(), "G": set()}
    for r in trace:
        value = (r.get("이관 반영") or "").strip()
        tag = f"{r['PO ID']} · {r['본인 기능']} · {r['수용 조건 요소'][:30]}"
        if not value:
            err(f"이관 반영 빈 칸: {tag}")
            continue
        for entry in value.split(" ; "):
            parts = [x.strip() for x in entry.split(" · ")]
            if len(parts) < 3 or parts[0] not in cell_rule:
                err(f"이관 반영 형식 오류: {tag} · {entry[:60]}")
                continue
            kind, cell, place = parts[0], parts[1], " · ".join(parts[2:])
            kinds[kind] += 1
            srcs, letters = cell_rule[kind]
            m = re.fullmatch(r"(PO|이관) ([A-I])(\d+)((?:·[A-I]?\d+)*)", cell)
            if not m or m.group(1) not in srcs or m.group(2) not in letters:
                err(f"이관 반영 근거 셀 오류: {tag} · {kind} · {cell}")
                continue
            table = po if m.group(1) == "PO" else mp
            letter = m.group(2)
            for ref in [m.group(2) + m.group(3)] + [x for x in m.group(4).split("·") if x]:
                mm = re.match(r"([A-I])?(\d+)", ref)
                letter = mm.group(1) or letter
                n = int(mm.group(2))
                row = table.get(n)
                i = "ABCDEFGHI".index(letter)
                if not row or len(row) <= i or not row[i].strip():
                    err(f"이관 반영 빈 셀 인용: {tag} · {m.group(1)} {letter}{n}")
                elif letter in cited and m.group(1) == "이관":
                    cited[letter].add(n)
            if kind == "결정 대기":
                name = place.removeprefix("미정 분기 · ").strip()
                if not place.startswith("미정 분기 · ") or name not in pending:
                    err(f"이관 반영 미정 분기 없음: {tag} · {place[:50]}")
                elif r["본인 기능"] not in pending[name]:
                    notes.append(f"다른 기능의 미정 분기를 가리킴: {tag} → {name}")
            elif not re.match(r"([A-Z]{3}-\d{2}|\d(\.\d)?절)", place):
                err(f"이관 반영 위치 형식 오류: {tag} · {place[:50]}")
    mp_row = {r[1].strip(): n for n, r in mp.items() if n > 2 and len(r) > 1 and r[1].strip()}
    miss_f = [p for p in MAIN if p in mp_row and len(mp[mp_row[p]]) > 5
              and mp[mp_row[p]][5].strip() and mp_row[p] not in cited["F"]]
    miss_g = [p for p in MAIN if p in mp_row and len(mp[mp_row[p]]) > 6
              and mp[mp_row[p]][6].strip() and mp_row[p] not in cited["G"]]
    if miss_f:
        notes.append(f"이관 F가 있으나 정정으로 인용하지 않은 주담당 행 {len(miss_f)}: {', '.join(miss_f)}")
    if miss_g:
        notes.append(f"이관 G가 있으나 결정 대기로 인용하지 않은 주담당 행 {len(miss_g)}: {', '.join(miss_g)}")
    print("[8] 이관 반영 " + " · ".join(f"{k} {kinds[k]}" for k in cell_rule))

    print()
    for n in notes:
        print("참고:", n)
    if errors:
        print(f"\n오류 {len(errors)}건")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("\n정형 검사 통과")


if __name__ == "__main__":
    main()
