"""작업 폴더의 섹션·추적·소관 후보를 B 기능 명세 초안 한 벌로 합친다.

출력: B_기능명세_초안.md, 추적.tsv (실행 폴더 바로 아래)
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from 추출 import MAIN, REF  # noqa: E402

RUN = Path(__file__).resolve().parents[1]
WORK = RUN / "작업"
ORDER = [("중앙", "SUP-01"), ("W-SUP", "SUP-02"), ("W-SUP", "SUP-03"), ("W-SUP", "SUP-04"),
         ("W-SUP", "SUP-05"), ("W-SUP", "SUP-06"), ("W-RFQ", "RFQ-01"), ("W-RFQ", "RFQ-02"),
         ("W-RFQ", "RFQ-03"), ("W-RFQ", "RFQ-04"), ("W-RFQ", "RFQ-05"), ("W-RFQ", "RFQ-06"),
         ("W-RFQ", "OPS-02"), ("W-DAT", "DAT-01"), ("W-DAT", "DAT-02"), ("W-DAT", "DAT-03"),
         ("W-DAT", "DAT-04")]
TRACE_DIRS = ["중앙", "W-SUP", "W-RFQ", "W-DAT"]
TRACE_COLS = ["PO ID", "구분", "수용 조건 요소", "PO 셀", "본인 기능", "반영 위치", "검수 사례 ID", "비고", "이관 반영"]
# SUP-01은 중앙이 직접 썼으므로 소관 후보 두 행을 여기 둔다.
CENTRAL_OWNERSHIP = [
    ("SUP-12", "SUP-01 처리와 검증 1~3, 출력·상태, 실패·재개 E1~E3, 미정 분기(부분 충족 재개·계약 조회 미제공 ERP). "
               "선정 자료는 C · HOF-01로 넘기고 ERP 선정 저장은 HOF-02 승인·HOF-03 전송 뒤(접점 2)",
     "계약 전량·일부·없음·조회 장애 분기와 담당자 선택은 품목행 경로를 정하는 SUP-01에 있다. 선정 저장은 C의 별도 승인 "
     "(PO D47·E47·G47, 이관 F47). TC-SUP01-01·02·03·04·05"),
    ("검토-05", "SUP-01 처리와 검증 2·3, 출력·상태. 계약 선정 기록은 C · HOF-01로 인계(접점 2)",
     "실적과 계약 적용 수량·구매 조건을 따로 연결하고, 의사 미응답 동안 추천·RFQ·ERP 쓰기 0건 "
     "(PO E143, 이관 F143). TC-SUP01-02·05"),
]


def section_path(folder, fid):
    return WORK / folder / f"섹션_{fid}.md"


def read(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def common_parts():
    """초안 1~3절. 검증 뒤 고친 작업/중앙/공통.md가 있으면 그것을 쓴다."""
    edited = WORK / "중앙" / "공통.md"
    if edited.exists():
        return read(edited)
    return frozen_common()


def frozen_common():
    """골격 3~5절을 초안 1~3절로 옮긴다."""
    text = read(RUN / "골격.md")
    start = text.index("## 3. 품목행 경로 분기")
    end = text.index("## 6. 결정 대기 사항 표기")
    part = text[start:end].rstrip() + "\n"
    part = (part.replace("## 3. 품목행 경로 분기", "## 1. 품목행 경로 분기")
            .replace("## 4. 상태 이름", "## 2. 상태 이름")
            .replace("### 4.", "### 2.")
            .replace("## 5. 접점", "## 3. 접점")
            .replace(" → 6절.", " → SUP-01 미정 분기.")
            .replace("섹션 작성자는 이 이름을 쓰고, 더 필요하면 세분 상태를 괄호로 붙인다.", "세분 상태는 괄호로 붙인다."))
    return part


def table_rows(lines):
    return [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines
            if ln.startswith("|") and not re.match(r"^\|\s*-", ln)]


def block_after(text, label):
    lines = text.split("\n")
    try:
        i = lines.index(label)
    except ValueError:
        return []
    out = []
    for ln in lines[i + 1:]:
        if ln.startswith("**") or ln.startswith("## "):
            break
        out.append(ln)
    return out


def ownership_rows():
    rows = []
    for folder in ["W-SUP", "W-RFQ", "W-DAT"]:
        rows += table_rows(read(WORK / folder / "소관후보.md").split("\n"))[1:]
    rows += [list(r) for r in CENTRAL_OWNERSHIP]
    order = {k: n for n, k in enumerate(MAIN)}
    return sorted(rows, key=lambda r: order.get(r[0], 999))


def norm_cell(cell):
    cell = cell.strip()
    return f"PO {cell}" if re.fullmatch(r"[A-I]\d+(?:[·,]\s*[A-I]?\d+)*", cell) else cell


def merge_trace():
    rows = []
    for folder in TRACE_DIRS:
        with (WORK / folder / "추적.tsv").open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, delimiter="\t")
            head = next(reader)
            if head != TRACE_COLS:
                sys.exit(f"추적 열이 다르다: {folder} {head}")
            for r in reader:
                if not any(c.strip() for c in r):
                    continue
                r = (r + [""] * 9)[:9]
                r[3] = norm_cell(r[3])
                r[7] = "" if r[7].strip() in ("—", "-") else r[7]
                rows.append(r)
    with (RUN / "추적.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(TRACE_COLS)
        w.writerows(rows)
    return rows


def scope_table(trace):
    by_func = {fid: {"주담당": set(), "참조": set()} for _, fid in ORDER}
    for po, (funcs, _, _) in MAIN.items():
        for fid in [x.strip() for x in funcs.split(",")]:
            by_func[fid]["주담당"].add(po)
    for po, (_, fid) in REF.items():
        by_func[fid]["참조"].add(po)
    tcs = {fid: set() for _, fid in ORDER}
    for r in trace:
        for t in re.findall(r"TC-[A-Z]+\d{2}-\d{2}", r[6]):
            tcs.setdefault(r[4].strip(), set()).add(t)
    out = ["| 기능 | 기능명 | 주담당 PO | 참조 PO |", "|---|---|---|---|"]
    for folder, fid in ORDER:
        name = read(section_path(folder, fid)).split("\n", 1)[0].split("·", 1)[1].strip()
        main = ", ".join(sorted(by_func[fid]["주담당"], key=list(MAIN).index))
        ref = ", ".join(sorted(by_func[fid]["참조"], key=list(REF).index)) or "—"
        out.append(f"| {fid} | {name} | {main} | {ref} |")
    return "\n".join(out)


def trace_table(trace):
    order = {p: i for i, p in enumerate(list(MAIN) + list(REF))}
    rows = sorted(trace, key=lambda r: (r[1] != "주담당", order.get(r[0], 999)))
    cell = lambda s: s.replace("|", "\\|").strip()
    out = ["| PO ID · 필수 조건 | 담당 기능 ID · 본문 위치 | 이관 상세의 반영 위치 또는 처리 근거 | 검수 사례 · 남은 확인 |",
           "|---|---|---|---|"]
    for r in rows:
        po = r[0] + (" (참조)" if r[1] == "참조" else "")
        check = r[6] + (f" · {r[7]}" if r[7].strip() else "")
        out.append(f"| {cell(po)} · {cell(r[2])} ({cell(r[3])}) | {cell(r[4])} · {cell(r[5])} | {cell(r[8])} | {cell(check)} |")
    return "\n".join(out)


def supplement():
    path = WORK / "중앙" / "추적_보충.md"
    return "\n" + read(path).rstrip() + "\n" if path.exists() else ""


def undecided_table():
    out = ["| 기능 | 미정 항목 | 근거 |", "|---|---|---|"]
    for folder, fid in ORDER:
        rows = table_rows(block_after(read(section_path(folder, fid)), "**미정 분기**"))[1:]
        for r in rows:
            out.append(f"| {fid} | {r[0]} | {r[1]} |")
    return "\n".join(out)


def main():
    trace = merge_trace()
    own = ownership_rows()
    sections = []
    for folder, fid in ORDER:
        body = read(section_path(folder, fid)).rstrip()
        if not body.startswith(f"## {fid} · "):
            sys.exit(f"섹션 제목이 다르다: {folder}/{fid}")
        sections.append(re.sub(r"^## ", "### ", body, count=1))
    n_main = sum(1 for r in trace if r[1] == "주담당")
    n_ref = sum(1 for r in trace if r[1] == "참조")

    doc = f"""# B 기능 명세 초안 · 업체 추천·견적요청·회신

FS-B-20261214-01 · 2026-12-14 · B 담당 · 상태: 초안 (독립 검증 반영 · 중앙 인수 전)

기준은 중앙 요구사항 시트의 2026-12-14 검토본(16:34:26 KST 수정본)이다. 이 판을 내려받아 동결했다(`입력/시트_조회기록.md`). 이후 수정분은 제출 직전에 다시 확인한다. 기능 명세 v0.4는 구판 위치와 재사용할 동작을 찾는 데만 썼고, 현재 PO와 다르면 PO를 따랐다.

## 0. 범위와 읽는 법

B 담당 기능은 17개다. 주담당 PO 52행과 참조 PO 17행을 아래 기능에 나눠 적었다.

{scope_table(trace)}

- **추적표.** 7절에 {len(trace)}줄(주담당 {n_main}, 참조 {n_ref})을 실었다. 주담당 PO 행의 필수 수용 조건(E열)을 문장 단위로 나눠 본문 위치, 이관 상세의 반영 근거, 검수 사례에 연결했다. 같은 내용을 `추적.tsv`로도 둔다.
- **필수 확인 사례.** `TC-SUP01-01`(10개 요청 중 계약이 6개만 충족 → 보류, 자동 분할·잔량 RFQ 0건), `TC-SUP01-02`(전량 충족 계약 선택 → RFQ 생략, C에 인계), `TC-RFQ04-01`(A사 첨부 차단·B사 정상 → A사 `회신 있음 · 첨부 차단`, B사 견적만 C로).
- **표기.** `(PO E47)`·`(이관 F47)`은 시트 셀, `(v0.4 B52)`는 구판 위치, `[C · SYS-05]`는 다른 담당의 공통 규칙 인용, `〔미정 · 셀〕`은 팀 미정, `〔통합 시 대조: …〕`는 상대 담당과 맞출 항목, `〔검증 전제〕`는 실제 제공 여부를 확인하지 못한 외부 동작이다.
- **ID.** 새 요구사항·기능·OPEN·DEC·TODO ID를 만들지 않았다. 상태 이름은 의미 기준이며 저장 코드는 정하지 않았다.

{common_parts()}
## 4. 기능 명세

{chr(10).join(s + chr(10) + chr(10) + "---" + chr(10) for s in sections).rstrip().removesuffix("---").rstrip()}

## 5. 소관 후보 행의 반영 위치

지시서가 `소관 후보`로 표시한 주담당 14행은 모두 기존 기능을 넓혀 반영했다. 별도 기능 제안(`제안-B-NN`)은 없다.

| PO 행 | 기존 기능 확장 위치 | 근거와 검수 |
|---|---|---|
{chr(10).join("| " + " | ".join(r[:3]) + " |" for r in own)}

## 6. 미정 분기 모음

각 기능의 미정 분기 표를 모았다. 선택지별 결과와 이미 확정된 앞뒤 동작은 해당 기능 절에 있다.

{undecided_table()}

## 7. 추적표

공통 기능명세 작성 지시문 4절의 양식이다. 세 번째 열의 구분은 다음 네 가지다. `재사용`은 이관 E열(v0.4 내용) 중 현재 조건과 양립하는 동작을 이어받은 곳, `정정`은 이관 F열(추가·정정할 내용)을 반영한 곳, `결정 대기`는 이관·PO G열의 미정 사항을 미정 분기로 둔 곳, `설계 재량`은 이관 상세에 해당 처리가 없어 PO 조건을 채우려고 작성 측이 정한 곳이다. 주담당 행을 지시서 순서로 먼저 싣고 참조 행을 뒤에 실었다.

{trace_table(trace)}
{supplement()}"""
    (RUN / "B_기능명세_초안.md").write_text(doc, encoding="utf-8", newline="\n")
    print(f"초안 작성: 기능 {len(sections)} · 추적 {len(trace)}줄(주담당 {n_main}, 참조 {n_ref}) · 소관 후보 {len(own)}행")


if __name__ == "__main__":
    main()
